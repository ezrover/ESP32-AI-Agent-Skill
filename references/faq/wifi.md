# ESP-FAQ: Wi-Fi, coexistence, provisioning

Symptom-to-fix notes on Wi-Fi connect/scan/power/throughput, lwIP, Wi-Fi/Bluetooth coexistence and provisioning (distilled from espressif/esp-faq, 2026-12-28).

## Contents

- [Disconnect reasons and connect failures](#disconnect-reasons-and-connect-failures)
- [Scanning and AP selection](#scanning-and-ap-selection)
- [Security modes](#security-modes)
- [SoftAP](#softap)
- [IP, DHCP, DNS, sockets](#ip-dhcp-dns-sockets)
- [Power save and current draw](#power-save-and-current-draw)
- [Throughput, latency, memory](#throughput-latency-memory)
- [RF power, country, channels](#rf-power-country-channels)
- [ESP32-C5, C6, C2 specifics](#esp32-c5-c6-c2-specifics)
- [Sniffing, raw frames, CSI, FTM, unsupported features](#sniffing-raw-frames-csi-ftm-unsupported-features)
- [Coexistence with Bluetooth](#coexistence-with-bluetooth)
- [Provisioning](#provisioning)

## Disconnect reasons and connect failures
Source: https://docs.espressif.com/projects/esp-faq/en/latest/software-framework/wifi.html

- Get the cause from `((wifi_event_sta_disconnected_t *)event_data)->reason` on `WIFI_EVENT_STA_DISCONNECTED`, then call `esp_wifi_connect()` to retry (no automatic reconnect).
  - `WIFI_REASON_AUTH_EXPIRE`: no auth reply from AP in time.
  - `WIFI_REASON_AUTH_LEAVE`: AP dropped the station.
  - `WIFI_REASON_4WAY_HANDSHAKE_TIMEOUT` / `WIFI_REASON_HANDSHAKE_TIMEOUT`: usually wrong password (first is reported by the AP side, second is the device's own timer). The protocol has no definite "wrong password" signal; a lost handshake frame looks the same.
  - `WIFI_REASON_CONNECTION_FAIL`: matched AP is blacklisted, typically after it kicked the STA or a failed attempt.
- Log `wifi:state, auth -> init (200)`: hex number = reason (high part) + frame type (low byte): `00` timeout, `a0` disassoc, `b0` auth, `c0` deauth. Example `run -> init (fc0)`: deauth with reason 0x0f (4-way handshake timeout).
- `bcn_timeout, ap_probe_send_start`: no beacon for 6 s (default). STA sends 5 probe requests; no reply means disconnect. Causes: weak RSSI (`esp_wifi_sta_get_ap_info`), AP stopped beaconing, too little heap (`esf_buf: t=8, ...` lines), hardware RF. Current rises while probing.
- Timeouts are set with `esp_wifi_set_inactive_time()`: STA beacon loss default 6 s; SoftAP drops a silent station after 5 min.
- Router connect fails: compare with a phone; try the router in open mode; run the `station` example; try `esp_wifi_set_ps(WIFI_PS_NONE)` before connecting; set `bssid_set = 0` unless pinning a BSSID; capture air packets.
- Non-ASCII SSIDs work but the encoding must match the router byte for byte (UTF-8 vs GB2312); limit is 32 bytes.
- Connected but no IP (STA): enable `CONFIG_LWIP_DEBUG` and `CONFIG_LWIP_DHCP_DEBUG`.
- Repeating `wifi:<ba-add>` / `<ba-del>`: normal A-MPDU block-ack sessions; hide with `esp_log_level_set("wifi", ESP_LOG_ERROR)`. A 5-minute period usually means the router's group-key update interval.
- `wifi:new:<7,0>, old:<7,2>, ap:<255,255>, sta:<7,0>, prof:1`: primary,secondary channel (255 = SoftAP off; prof = SoftAP channel stored in NVS). Flipping secondary means the router toggles HT20/HT40.
- `esp-aes: Failed to allocate memory`: DMA-capable RAM exhausted; check `MALLOC_CAP_DMA` free size.
- Reboot reconnects to the old AP after BluFi/provisioning: Wi-Fi config persists in NVS by default.
- Faster connect: max CPU clock, QIO 80 MHz flash, fixed scan channel, `CONFIG_LWIP_DHCP_RESTORE_LAST_IP=y`, `CONFIG_LWIP_DHCP_DOES_ARP_CHECK=n` (loses IP-conflict detection).
- Slow DHCP in weak/noisy RF: `WIFI_PS_NONE` until `IP_EVENT_STA_GOT_IP`, then restore (not applicable with Bluetooth coexistence).

## Scanning and AP selection
Source: https://docs.espressif.com/projects/esp-faq/en/latest/software-framework/wifi.html

- Default dwell: active 120 ms/channel, passive 360 ms. Channels 12-13 are passive by default. Full scan ≈ 2040 ms unconnected; ≈ 2430 ms while connected or in AP+STA (30 ms return to home channel between channels).
- 5 GHz DFS channels are scan-passive only; which channels are DFS depends on country.
- Lengthen or shorten dwell with `wifi_scan_config_t.scan_time`. Keep active ≥ 120 ms (beacon interval 102.4 ms).
- Default `WIFI_FAST_SCAN` joins the first match, not the strongest AP. For best AP set `sta.scan_method = WIFI_ALL_CHANNEL_SCAN` plus `sort_method` (keeps the best 4 candidates); filter with `threshold.rssi` / `threshold.authmode`, or pin `bssid`.
- Duplicate SSIDs in results are distinct BSSIDs; dedupe in the app.
- Hidden SSID on channel 12/13 not found: default country policy only scans those passively. Use `WIFI_COUNTRY_POLICY_MANUAL` with a range that legally includes them.

## Security modes
Source: https://docs.espressif.com/projects/esp-faq/en/latest/software-framework/wifi.html

- `sta.threshold.authmode` is a minimum. Order: `OPEN < WEP < WPA_PSK < OWE < WPA2_PSK = WPA_WPA2_PSK < WAPI_PSK < WPA3_PSK = WPA2_WPA3_PSK = DPP`.
  - Threshold `WIFI_AUTH_WPA2_WPA3_PSK` rejects WPA2-only routers (it ranks as WPA3). Use `WPA2_PSK` to accept both.
  - Since IDF v5.0, joining WEP or WPA networks requires explicitly setting `WIFI_AUTH_WEP` / `WIFI_AUTH_WPA_PSK`.
- OWE (Enhanced Open): IDF ≥ 5.2, `CONFIG_ESP_WIFI_ENABLE_WPA3_OWE_STA`, leave password empty.
- WPA3 SoftAP: IDF ≥ 5.1. PMF: supported with WPA2 and WPA3.
- iPhone warns "low security WPA/WPA2 (TKIP)" on ESP SoftAP: set `ap.authmode = WIFI_AUTH_WPA2_PSK`, `ap.pairwise_cipher = WIFI_CIPHER_TYPE_CCMP` (`WPA_WPA2_PSK` includes TKIP).
- Old clients (e.g. ESP8266) cannot join a v5.3+ `softAP` example: it sets `pmf_cfg.required = true`; set it to `false`.
- Enterprise: WPA2/WPA3-Enterprise and EAP-FAST supported; EAP-TLS client certificate max 4 KB; Cisco CCKM not supported. WAPI-PSK only (no certificate/AS mode). DPP and WPS supported.

## SoftAP
Source: https://docs.espressif.com/projects/esp-faq/en/latest/software-framework/wifi.html

- `ap.max_connection` default 4. Hardware ceiling is `ESP_WIFI_MAX_CONN_NUM` for the target (ESP32-C2: 4); check the header rather than assuming a number.
- Hidden SSID: `ap.ssid_hidden = 1`.
- AP+STA where the router also uses 192.168.4.x clashes with the SoftAP default 192.168.4.1: change the AP subnet, or bind sockets to one netif (`SO_BINDTODEVICE` with the netif name, or `bind()` to its IP). See example `protocols/sockets/tcp_client_multi_net`.
- AP on/off while STA is connected does not drop the STA link: `esp_wifi_set_mode(WIFI_MODE_STA)` disables AP.
- With a client on the SoftAP, the default route may move off the uplink (e.g. 4G PPP): check routing priority or disable AP to confirm.
- Not supported: automatic channel selection (scan and pick yourself), power save in SoftAP, U-APSD, roaming as AP.
- Station RSSI: `esp_wifi_ap_get_sta_list()`; it is a smoothed value (13/16 old + 3/16 new), not instantaneous.
- Phones/PCs from other vendors drop off the SoftAP: disable `CONFIG_ESP_WIFI_AMPDU_RX_ENABLED` / `..._TX_ENABLED`, then capture packets.

## IP, DHCP, DNS, sockets
Source: https://docs.espressif.com/projects/esp-faq/en/latest/software-framework/wifi.html

- Static IP: STA needs `esp_netif_dhcpc_stop()` then `esp_netif_set_ip_info()` (set DNS with `esp_netif_set_dns_info`); SoftAP needs `esp_netif_dhcps_stop()`, set, `esp_netif_dhcps_start()`.
- DHCP server options via `esp_netif_dhcps_option()` (stop DHCPS first): `ESP_NETIF_IP_ADDRESS_LEASE_TIME` (minutes); `ESP_NETIF_DOMAIN_NAME_SERVER` with value `OFFER_DNS` (otherwise the AP's own IP is offered as DNS); `ESP_NETIF_ROUTER_SOLICITATION_ADDRESS` = 0 omits the router option.
- Hostname: `CONFIG_LWIP_LOCAL_HOSTNAME` (default `espressif`) or `esp_netif_set_hostname()`.
- Sockets: default `CONFIG_LWIP_MAX_SOCKETS` 10, range 1-253 (heap-limited). Read errors from `errno`.
- TCP keepalive defaults: 2 h idle, 75 s interval, 9 probes (set per socket). Initial RTO about 3 s with exponential backoff.
- DNS answers are cached per TTL. ARP entries age out after 5 min (`ARP_MAXAGE`, no Kconfig); gratuitous ARP every 60 s by default (`CONFIG_LWIP_GARP_TMR_INTERVAL`).
- UDP send `errno 12` (ENOMEM): producer outruns the Wi-Fi TX path; delay and retry.
- DHCP renewal is automatic; if it fails the IP is lost, so handle `IP_EVENT_STA_LOST_IP`.
- MTU 1500; changing it is not advised.

## Power save and current draw
Source: https://docs.espressif.com/projects/esp-faq/en/latest/software-framework/wifi.html

- Default `WIFI_PS_MIN_MODEM` wakes every DTIM (DTIM × 102.4 ms). `WIFI_PS_MAX_MODEM` wakes every `sta.listen_interval` beacons.
- DFS in modem sleep: `CONFIG_PM_ENABLE` plus `esp_pm_configure()`; CPU can drop to 40 MHz on ESP32.
- Modem/light-sleep current too high: AP+STA mode (savings need STA only), heavy traffic or broadcasts, inaccurate router beacon timestamps, weak signal, active peripherals, busy tasks or short-period `esp_timer`.
- About 60 mA idle after connect: capture packets; `NULL(1)` every 10 s is keepalive; beacon TIM "group frames buffered" keeps RF on.
- Router DTIM 10 with listen interval 10 can draw more than DTIM 1: all buffered broadcasts arrive in one burst the STA must stay awake for.

## Throughput, latency, memory
Source: https://docs.espressif.com/projects/esp-faq/en/latest/software-framework/wifi.html

- Measure with the `iperf` example; for range, run UDP and walk until the rate hits 0.
- iperf rate drops or disconnects: bad RF; modem sleep (disable with `WIFI_PS_NONE`, needed especially before IDF v5.1); peer incompatibility with S2/S3 SoftAP (disable AMPDU RX, then TX).
- Disabling RX AMPDU costs throughput and can itself break compatibility with some routers; treat as a diagnostic.
- High ping latency with modem sleep off: try AMPDU off; air contention dominates; for ESP-to-ESP low latency use ESP-NOW.
- Save IRAM: disable `CONFIG_ESP_WIFI_IRAM_OPT`, `CONFIG_ESP_WIFI_RX_IRAM_OPT`, `CONFIG_LWIP_IRAM_OPTIMIZATION` (slower).
- Wi-Fi unused: simply never call `esp_wifi_init()` so the linker drops it. At runtime `esp_wifi_stop()`, then `esp_wifi_deinit()` to free resources.
- ESP32-S2 max PHY rate 150 Mbps.

## RF power, country, channels
Source: https://docs.espressif.com/projects/esp-faq/en/latest/software-framework/wifi.html

- Max TX 20 dBm (ESP32, range 2-20 dBm). Kconfig `CONFIG_ESP_PHY_MAX_WIFI_TX_POWER`; runtime `esp_wifi_set_max_tx_power()` after `esp_wifi_start()`, unit 0.25 dBm.
- Configured value maps to hardware steps: on ESP32 a 17 dBm setting yields 16 dBm; on ESP32-C3 it is exact.
- Default country since IDF v5.0 is `"01"` (world safe: 1-11, `WIFI_COUNTRY_POLICY_AUTO`); AUTO adopts the connected AP's country and reverts on disconnect. Set with `esp_wifi_set_country()`.
- Channel 14 (Japan, 802.11b only) is not joined by default.

## ESP32-C5, C6, C2 specifics
Source: https://docs.espressif.com/projects/esp-faq/en/latest/software-framework/wifi.html

- C5: one band at a time. `esp_wifi_set_band_mode()` (`WIFI_BAND_MODE_AUTO` default, `_2G_ONLY`, `_5G_ONLY`); bias dual-band SSIDs with `threshold.rssi_5g_adjustment`. Band switch during scan ≈ 1.5 ms.
- C5 5 GHz SoftAP works: 40 MHz only in 11n (not 11ac/ax); no OFDMA/MU-MIMO in AP; same MAC on both bands. No radar detection, so do not place a SoftAP on DFS channels.
- C5 with Bluetooth on: dual-band scans are much slower. First scan likely channels (`channel = 0` + `channel_bitmap`), try passive dwell about 240 ms (verify hit rate), trim DFS channels (`WIFI_COUNTRY_POLICY_MANUAL` + `wifi_5g_channel_mask`, persisted in flash).
- C5 sniffs 11ac/11ax 20 MHz frames on the current channel, and can run promiscuous mode alongside STA.
- C6: 11ax is 20 MHz only. HT40 (router or `esp_wifi_set_bandwidth`) falls back to b/g/n. STA prefers 11ax; restrict with `esp_wifi_set_protocol()`.
- C6 SoftAP defaults to b/g/n; for 11ax set bandwidth 20 MHz, then enable the 11ax protocol bit.
- Negotiated mode: compare `esp_wifi_sta_get_negotiated_phymode()` against `WIFI_PHY_MODE_*` names (`HT20/HT40` = Wi-Fi 4, `HE20` = Wi-Fi 6); numeric values differ between IDF versions.
- C2 SoftAP: 4 stations max.

## Sniffing, raw frames, CSI, FTM, unsupported features
Source: https://docs.espressif.com/projects/esp-faq/en/latest/software-framework/wifi.html

- Raw TX `esp_wifi_80211_tx()` (hardware appends FCS); RX via `esp_wifi_set_promiscuous_rx_cb()` + `esp_wifi_set_promiscuous(true)`.
- `esp_wifi_config_80211_tx_rate()` fixes the rate only for raw 802.11 TX, not normal data (that needs the private `esp_wifi_internal_set_fix_rate`).
- CSI: `esp_wifi_set_csi_rx_cb()` with `CONFIG_ESP_WIFI_CSI_ENABLED`; see espressif/esp-csi.
- FTM: not on original ESP32; S2, S3, C2, C3, C5, C6 and C61 declare support (check chip errata for initiator limits). No association needed (scan first to confirm the AP is an FTM responder); one AP at a time.
- Decrypting captures: WPA2 needs password plus all 4 EAPOL frames (reconnect while capturing); WPA3 also needs the PMK (print with Wi-Fi debug enabled).
- Not supported: Wi-Fi Direct/P2P, HaLow (802.11ah), boundary scan.
- Roaming: 802.11k/v as STA, example `wifi/roaming`.
- LAN8720 Ethernet and Wi-Fi AP can run together.
- ADC2 on ESP32 is unavailable to the ADC while Wi-Fi runs; those pins still work as digital GPIO.

## Coexistence with Bluetooth
Source: https://docs.espressif.com/projects/esp-faq/en/latest/software-framework/coexistence.html

- Enable `CONFIG_ESP_COEX_SW_COEXIST_ENABLE` (IDF ≥ 5.1: Component config > Wireless Coexistence; v5.0: under Wi-Fi). Radio is time-shared.
- BLE scan finds little while Wi-Fi is active: Wi-Fi slots cut the scan window; set scan `interval` == `window`.
- ESP-WIFI-MESH + BLE Mesh: not supported. ESP-WIFI-MESH + BLE, or Wi-Fi STA + BLE Mesh: supported.
- Low Wi-Fi throughput with BLE Mesh on ESP32 without PSRAM is expected; with PSRAM > 1 Mbps using `CONFIG_SPIRAM_TRY_ALLOCATE_WIFI_LWIP`, `CONFIG_BT_ALLOCATION_FROM_SPIRAM_FIRST`, `CONFIG_BT_BLE_DYNAMIC_ENV_MEMORY`, `CONFIG_BTDM_CTRL_FULL_SCAN_SUPPORTED`, coexistence on.
- A2DP audio drops when BLE scanning starts: buffer audio in a ringbuffer, or pause playback while scanning.
- HFP or LE Audio degrades during heavy Wi-Fi transfer: expected (shared antenna); reduce traffic.
- Connectable advertising plus iBeacon at once: on ESP32 alternate them in software; C3/S3 do it natively (multiple advertising sets).

## Provisioning
Source: https://docs.espressif.com/projects/esp-faq/en/latest/software-framework/provisioning.html

- SoftAP/web provisioning: `network_provisioning` component from idf-extra-components (all ESP32 Wi-Fi chips).
- SmartConfig (https://docs.espressif.com/projects/esp-faq/en/latest/software-framework/wifi.html): WPA/WPA2/WEP only (no open networks); password 8-64 characters. `esp_smartconfig_start()` goes promiscuous and hops channels, dropping any existing connection.
- ESP-Touch fails often when: AP is crowded, phone signal weak, router does not forward multicast, phone is on the 5 GHz side of a merged SSID.
- ESP-Touch cannot carry custom data (e.g. device ID): use BluFi, or send it over MQTT/HTTP after connecting.
- BluFi: Wi-Fi list scan fails or the device restarts when wrong credentials keep it connecting: call `esp_wifi_disconnect()` before scanning in the `ESP_BLUFI_EVENT_GET_WIFI_LIST` handler.
- SmartConfig with BLE Mesh: avoid (SmartConfig monopolizes the radio); use BluFi.
- Apps: EspressifApp/EspBlufiForAndroid and EspBlufiForiOS.
