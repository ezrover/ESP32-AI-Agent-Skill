# ESP-FAQ: Networking (lwIP, TLS, HTTP, MQTT, Ethernet)

Symptom-to-fix notes on sockets, multi-netif routing, SNTP, mbedTLS/ESP-TLS errors, HTTP client/server, MQTT and Ethernet, distilled from ESP-FAQ (2026-12-28) for ESP-IDF v5.5/v6.0.

## Contents
- [Sockets and TCP/UDP errors](#sockets-and-tcpudp-errors)
- [Throughput and latency](#throughput-and-latency)
- [IP, DHCP and DNS](#ip-dhcp-and-dns)
- [Multiple network interfaces](#multiple-network-interfaces)
- [SNTP and time zones](#sntp-and-time-zones)
- [TLS memory and configuration](#tls-memory-and-configuration)
- [TLS error codes and certificates](#tls-error-codes-and-certificates)
- [HTTP client](#http-client)
- [HTTP server and WebSocket](#http-server-and-websocket)
- [MQTT](#mqtt)
- [Ethernet](#ethernet)
- [Other protocols](#other-protocols)

## Sockets and TCP/UDP errors
Source: https://docs.espressif.com/projects/esp-faq/en/latest/software-framework/protocols/lwip.html

- `Unable to create TCP socket: errno 23` (too many open files) -> closed sockets linger for 2MSL (default 120 s) and pile up to `CONFIG_LWIP_MAX_SOCKETS` (default 10, range 1-253; heap-limited, above 61 FD_SETSIZE must grow) -> set `SO_LINGER` `{l_onoff=1, l_linger=0}` (needs `CONFIG_LWIP_SO_LINGER=y`, default n; it aborts with RST) or raise the limit.
- `bind()` fails after restarting a server -> TIME_WAIT -> set `SO_REUSEADDR` before `bind()`.
- Socket fds do not start at 0: `LWIP_SOCKET_OFFSET = FD_SETSIZE(64) - CONFIG_LWIP_MAX_SOCKETS`, so 54 by default.
- errno 12 (ENOMEM) on send -> check free internal RAM; if fine, the Wi-Fi TX buffers are full -> pace the sender or add Wi-Fi TX buffers.
- errno 11 on send (sending too fast) -> not fatal; retry a bounded number of times, do not tear down the connection.
- errno 113 on repeated send timeout -> link dropped or TCP retransmit limit hit -> capture packets.
- `transport_base: Poll timeout or error, errno=Connection already in progress` -> no ACK/response or full send buffer -> capture; check poll/select timeouts and retry logic.
- `recv()`/`read()` returns fewer bytes than asked (for example 4 KB) -> TCP is a stream -> loop until complete. Same for WebSocket callbacks that split or merge data: reassemble in the app.
- Connect timeout: non-blocking socket, `connect()`, then `select()` with a timeout.
- `SO_SNDBUF` errors -> lwIP does not support it; use `CONFIG_LWIP_TCP_SND_BUF_DEFAULT`. `SO_RCVBUF` needs `CONFIG_LWIP_SO_RCVBUF=y`.
- Sharing one socket between tasks is risky; if unavoidable, guard it with a mutex.
- Several ephemeral UDP ports open is normal (DHCP, DNS, SNTP).
- Out-of-order TCP segments are dropped and retransmitted unless `CONFIG_LWIP_TCP_QUEUE_OOSEQ` (costs RAM).
- UDP loss over Ethernet: lwIP or MAC/PHY? Lower `CONFIG_LWIP_TCPIP_RECVMBOX_SIZE` and `CONFIG_LWIP_UDP_RECVMBOX_SIZE` (e.g. 48 -> 16); if received count drops with them, lwIP is the bottleneck, otherwise look at Ethernet.
- Loopback to 127.0.0.1: `CONFIG_LWIP_NETIF_LOOPBACK`.

## Throughput and latency
Source: https://docs.espressif.com/projects/esp-faq/en/latest/software-framework/protocols/lwip.html
Source: https://docs.espressif.com/projects/esp-faq/en/latest/software-framework/protocols/other-protocols.html

- High or erratic ping/latency on STA -> modem sleep is on by default -> `esp_wifi_set_ps(WIFI_PS_NONE)` after `esp_wifi_start()`. Disabling AMPDU also lowers latency.
- Small TCP writes delayed -> Nagle -> `TCP_NODELAY`. On lossy links shorten `CONFIG_LWIP_TCP_RTO_TIME` / `CONFIG_LWIP_TCP_TMR_INTERVAL`.
- TCP TX throughput starting values (RAM-hungry): `CONFIG_ESP_WIFI_STATIC_RX_BUFFER_NUM=16`, `CONFIG_ESP_WIFI_DYNAMIC_RX_BUFFER_NUM=64`, `CONFIG_ESP_WIFI_DYNAMIC_TX_BUFFER_NUM=64`, AMPDU TX/RX on with `TX_BA_WIN=32`/`RX_BA_WIN=32` (range depends on chip), `CONFIG_LWIP_TCP_SND_BUF_DEFAULT=28800`, `CONFIG_LWIP_TCP_WND_DEFAULT=28800`, `CONFIG_LWIP_TCP_RECVMBOX_SIZE=32`, `CONFIG_LWIP_TCPIP_RECVMBOX_SIZE=32`.
- lwIP debug logs: `Component config > LWIP > Enable LWIP Debug` plus the IP/DHCP sub-options. Modules without a Kconfig option (UDP, DNS) need `UDP_DEBUG`/`DNS_DEBUG` defined to `LWIP_DBG_ON` in the lwIP port/opt headers.
- MTU is 1500; leave it.

## IP, DHCP and DNS
Source: https://docs.espressif.com/projects/esp-faq/en/latest/software-framework/protocols/lwip.html

- `getaddrinfo() returns 202` / "couldn't get hostname" -> DNS failed or timed out (link down, reply lost, `pbuf_alloc` failure, or DNS server overwritten by another netif) -> capture packets, check DNS server per netif.
- DNS retry count is hardcoded: `DNS_MAX_RETRIES` (4) in lwIP `opt.h`.
- Static IP: `esp_netif_dhcpc_stop()` then `esp_netif_set_ip_info()`, plus `esp_netif_set_dns_info()`; for Ethernet do it from the `ETHERNET_EVENT_CONNECTED` handler. No conflict detection is guaranteed, so a clashing address can mean no `GOT_IP`.
- Faster reconnect with the previous lease: `CONFIG_LWIP_DHCP_RESTORE_LAST_IP` (safer than hardcoding a static IP).
- IPv6: link-local is automatic; global prefix comes via SLAAC only; DNS via SLAAC or stateless DHCPv6. No global address on P4 Ethernet -> check `ip6_autoconfig_enabled` in `esp_netif_lwip.c`.
- iPhone on your SoftAP loses cellular internet -> the DHCP server offers a router (option 3) -> stop DHCPS and set `ESP_NETIF_ROUTER_SOLICITATION_ADDRESS` to 0 with `esp_netif_dhcps_option()`, then restart it.
- SoftAP DHCP lease: `DHCPS_LEASE_TIME_DEF`=120 units of `CONFIG_LWIP_DHCPS_LEASE_UNIT` (default 60 s), so 2 h by default (the FAQ's "120 s" is wrong).

## Multiple network interfaces
Source: https://docs.espressif.com/projects/esp-faq/en/latest/software-framework/protocols/lwip.html

- Which netif carries traffic? Destination in a netif's subnet goes out that netif (if two share a subnet, the last one up). Everything else uses the default netif: highest `route_prio` among up netifs (defaults: STA 100, ETH 50, PPP 20, AP 10). Change with `esp_netif_set_route_prio()` or `esp_netif_set_default_netif()`.
- No automatic failover: a high-priority netif that stays "connected" but has no internet keeps the traffic -> detect reachability yourself and switch the default netif.
- AP+STA on the same subnet (ping fails) -> route conflict -> use different subnets.
- DNS breaks when Wi-Fi and Ethernet coexist (later netif overwrites the DNS server; lwIP has one global set) -> `CONFIG_ESP_NETIF_SET_DNS_PER_DEFAULT_NETIF=y` (IDF >= 5.2) applies the default netif's DNS; also check `CONFIG_LWIP_DNS_SETSERVER_WITH_NETIF`.
- Bind MQTT to one netif: `esp_mqtt_client_config_t.network.if_name`, filled with `esp_netif_get_netif_impl_name()`.
- Which netif did an HTTP request arrive on: `httpd_req_to_sockfd()` then `getsockname()`.
- mDNS: services are global; you can only enable or disable mDNS per netif (`mdns_netif_action`), not publish different services per interface.
- `esp_netif_destroy()` on a default Wi-Fi netif leaks -> use `esp_netif_destroy_default_wifi()`.

## SNTP and time zones
Source: https://docs.espressif.com/projects/esp-faq/en/latest/software-framework/protocols/other-protocols.html

- POSIX `TZ` sign is inverted: UTC+8 is written `CST-8`, India `IST-5:30`.
- `assert failed: sntp_setoperatingmode ... Operating mode must not be set while SNTP client is running` -> SNTP started twice -> initialise once, or `if (esp_sntp_enabled()) esp_sntp_stop();` first.
- Random delay before first sync (RFC-mandated) -> set `CONFIG_LWIP_SNTP_STARTUP_DELAY=n` (no source edit needed, unlike the FAQ's advice).
- Server failover backoff grows from 15 s to about 150 s and is not configurable.

## TLS memory and configuration
Source: https://docs.espressif.com/projects/esp-faq/en/latest/software-framework/protocols/esp-tls.html
Source: https://docs.espressif.com/projects/esp-faq/en/latest/software-framework/protocols/mbedtls.html

- A handshake needs about 40-50 KB of free heap; fragmentation also fails it. `esp_get_free_heap_size()` includes PSRAM: check `esp_get_free_internal_heap_size()`.
- Save RAM: `CONFIG_MBEDTLS_DYNAMIC_BUFFER=y` (+ `CONFIG_MBEDTLS_DYNAMIC_FREE_CONFIG_DATA`), `CONFIG_MBEDTLS_SSL_KEEP_PEER_CERTIFICATE=n`; with PSRAM use `CONFIG_MBEDTLS_EXTERNAL_MEM_ALLOC`.
- `esp_https_server: Could not allocate memory` with plenty of total heap -> internal RAM exhausted.
- IDF >= 5.0 supports only TLS 1.2 and 1.3 (1.3 needs IDF >= 5.2).
- Skip server verification (test only): `CONFIG_ESP_TLS_INSECURE` + `CONFIG_ESP_TLS_SKIP_SERVER_CERT_VERIFY`, and leave `cert_pem` unset (if set, it is still verified). Plain-HTTP OTA also needs `CONFIG_ESP_HTTPS_OTA_ALLOW_HTTP`.
- Non-blocking: `esp_tls_cfg_t.non_block = true`, or `esp_transport_connect_async()`.
- HTTPS/TLS server does **not** verify client certificates unless you set `cacert_pem`; without it a bad client cert still connects.
- Restrict cipher suites: `esp_tls_cfg_t.ciphersuites_list` or `mbedtls_ssl_conf_ciphersuites()`. For EN 18031 drop SHA1/MD5/DES/RC4 and prefer ECDHE + AES-GCM.
- Certificates expire in the field: embed CA certs in the app and refresh by OTA before expiry; prefer long-lived roots.
- wolfSSL needs your own commercial licence.

## TLS error codes and certificates
Source: https://docs.espressif.com/projects/esp-faq/en/latest/software-framework/protocols/esp-tls.html
Source: https://docs.espressif.com/projects/esp-faq/en/latest/software-framework/protocols/mbedtls.html

Turn on mbedTLS debug logging first; it shows the chain the server actually sent and the alert. Compare with another client and a packet capture.

| `mbedtls_ssl_handshake` code | Likely cause / fix |
|---|---|
| `-0x7200` invalid record | `CONFIG_MBEDTLS_SSL_IN_CONTENT_LEN` below 16384, low memory, or server refusing/truncating |
| `-0x7100` bad input data | Incomplete record received; set IN_CONTENT_LEN 16384 |
| `-0x4290` | RSA public op failed (-0x4280) with MPI alloc failure (0x10): out of RAM |
| `-0x2800` | X.509 bad input data: check the certificate/key buffer (the length of a PEM buffer includes its terminating NUL); the FAQ also reports it with low memory |
| `-0x6900` WANT_READ | Not an error; no data yet, call again |
| `-0x7600` | Mutual TLS without client private key / PSK |
| `-0x7780` fatal alert | Peer aborted: read the alert (CA chain, dates, hostname, version, cipher) |
| `-0x7A00` | FAQ: certificate validation failure; log in `esp_mbedtls_verify_certificate` |
| `-0x6c00` | Internal error; seen with a TLS 1.3 server on IDF 5.1 -> upgrade to >= 5.2 |

- `X509_CERT_VERIFY_FAILED` when connecting by IP though MQTTX works -> CN/SAN mismatch. IP SANs must be raw 4 bytes (IPv4) / 16 bytes (IPv6), not a string. Last resort: `skip_cert_common_name_check` (disables the identity check).

## HTTP client
Source: https://docs.espressif.com/projects/esp-faq/en/latest/software-framework/protocols/http.html

- Chunked upload: `esp_http_client_open(client, -1)` sets `Transfer-Encoding: chunked` (forces POST); you write the framing yourself (hex length, CRLF, data, CRLF, then `0\r\n\r\n`) with `esp_http_client_write()`.
- `esp_http_client_read_response()` returns 0 after `perform()` -> `perform()` already consumed the body -> take data in `HTTP_EVENT_ON_DATA`. For manual reads: `open` -> `write` -> `fetch_headers` -> `read`.
- Status 200 with `content_length` 0 -> likely chunked; check `esp_http_client_is_chunked_response()` / `esp_http_client_get_chunk_length()` or use the event callback.
- `HTTP_HEADER: Buffer length is small to fit all the headers` -> raise `buffer_size_tx` in `esp_http_client_config_t` (>= 1024) in your config, not in the IDF header.
- URLs are not fully RFC 3986 encoded for you: percent-encode first.
- Cookies: add them with `esp_http_client_set_header()`.
- Keep-alive: reuse the same handle and do not call `esp_http_client_close()` between requests.
- Download stalls after about one TCP window (5760 bytes default) on cellular, longer timeouts do not help -> carrier dropping traffic -> try another network, raise `CONFIG_LWIP_TCP_WND_DEFAULT`.
- Heap minimum drops but free heap stays stable over HTTPS runs -> peak usage/TIME_WAIT, not a leak.
- HTTP/2: `espressif/sh2lib`; no WebSocket-over-HTTP/2 example and no gRPC client example.

## HTTP server and WebSocket
Source: https://docs.espressif.com/projects/esp-faq/en/latest/software-framework/protocols/http.html

- `Header fields are too long for server to interpret` -> raise `CONFIG_HTTPD_MAX_REQ_HDR_LEN` / `CONFIG_HTTPD_MAX_URI_LEN` (1024).
- httpd task stack overflow -> raise `stack_size` in the `HTTPD_DEFAULT_CONFIG()` struct.
- Client limit: `httpd_config_t.max_open_sockets`; set `lru_purge_enable = true` to evict the least recently used instead of refusing.
- Captive portal: IDF example `protocols/http_server/captive_portal`. Joining a public captive-portal hotspot from the ESP has no ready solution.
- `esp_websocket_client`: refresh auth tokens before auto-reconnect with `esp_websocket_client_set_headers()` (newer component versions).

## MQTT
Source: https://docs.espressif.com/projects/esp-faq/en/latest/software-framework/protocols/mqtt.html

- Versions: 3.1, 3.1.1, 5.0. Default keepalive 120 s (`session.keepalive`); with Wi-Fi + BLE coexistence do not go very short (30-60 s or longer).
- Auto-reconnect is on by default (`network.disable_auto_reconnect=false`, delay `network.reconnect_timeout_ms`); do not destroy and recreate the client on Wi-Fi drops.
- `Connection refused, not authorized` / `MQTT_CONNECTION_REFUSE_NOT_AUTHORIZED` -> wrong username/password.
- Diagnose failures from `esp_mqtt_error_codes_t` in `MQTT_EVENT_ERROR`.
- `No PING_RESP, disconnected` -> broker or Wi-Fi did not deliver the reply in time -> capture.
- `MQTT_EVENT_PUBLISHED` (QoS 1/2) means the broker acknowledged.
- Heap drops sharply -> QoS > 0 messages sit in the outbox until ACKed; trace with `CONFIG_HEAP_USE_HOOKS`.
- Write timeout on a good network -> lwIP send buffer full because ACKs are not arriving -> capture.
- TCP receive window shrinking by 2 bytes per heartbeat -> PINGRESP bytes never read (custom client loop).
- Empty client id: `credentials.set_null_client_id = true`.
- Messages while offline: fixed client id + `session.disable_clean_session = true` + QoS 1/2 subscriptions. `retain` only keeps the last message per topic; it is not a queue.
- Last Will fires when the client drops without DISCONNECT (detected within keepalive); a clean `esp_mqtt_client_disconnect()` suppresses it. Shorter keepalive = faster will.
- MQTT5 `publish check fail` flood after network switching -> broker flow control (Receive Maximum): wait for PUBACKs before publishing more.
- MQTT5 session expiry: `session_expiry_interval` (connect/disconnect property structs).
- Free resources with `esp_mqtt_client_destroy()`.

## Ethernet
Source: https://docs.espressif.com/projects/esp-faq/en/latest/software-framework/ethernet.html
Source: https://docs.espressif.com/projects/esp-faq/en/latest/hardware-related/hardware-design.html

- `emac: Reset EMAC Timeout` -> RMII 50 MHz clock missing (check PHY oscillator, cold joints).
- `Timed out waiting for PHY register 0x2/0x3 ... Current value 0xffff` -> PHY not answering -> check MDIO/MDC wiring, 50 MHz clock, PHY address (strap pins need real external pull resistors; scan addresses 0-31 reading the ID register). A 0 ohm series resistor position on the lines helps debugging.
- ESP32 RMII clock: prefer an external 50 MHz oscillator into GPIO0 (`EMAC_CLK_EXT_IN`); GPIO0 must not be low at reset, so hold the oscillator disabled by a GPIO until boot finishes. Clock output on GPIO0 can be unstable (seen with IP101); if used, no capacitor on GPIO0. Configure via `eth_esp32_emac_config_t.clock_config.rmii`.
- PHY initialises but no IP -> extra load on GPIO0 disturbing the clock; remove it.
- Internal EMAC plus one or two SPI Ethernet modules can run together. Chips without EMAC (e.g. ESP32-S2, S3) use SPI Ethernet such as DM9051.
- VLAN netifs: IDF example `network/vlan_support`.
- Ethernet cannot wake the chip: with it enabled, automatic light sleep is effectively unavailable (ESP32).

## Other protocols
Source: https://docs.espressif.com/projects/esp-faq/en/latest/software-framework/protocols/other-protocols.html
Source: https://docs.espressif.com/projects/esp-faq/en/latest/software-framework/protocols/lwip.html

- PPP / LTE modems: `esp_modem` (`espressif/esp-protocols`, `pppos_client` example).
- SNMP: lwIP has SNMPv3 but IDF does not expose it or ship an example.
- SSH: any chip, third-party components only. TR-069, IPP: no built-in support.
- ICMP flood: no IDF protection; disable or rate-limit ICMP.
