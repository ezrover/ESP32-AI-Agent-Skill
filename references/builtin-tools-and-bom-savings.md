# Built-In ESP32 Tools & BOM-Saving Hardware Reference

> Last verified: 2027-01-01 | Primary sources: `espressif/esp-idf` `soc_caps.h` & peripheral headers (v5.5 LTS / v6.0 / `master`), `espressif/arduino-esp32` v3.3.x docs, Espressif Component Registry; expanded from the built-in tools highlighted by Adafruit / Geeky Gadgets / Tech Talkies.

Use this reference to replace external breakout boards, shields, transceivers, and helper ICs with native ESP32 silicon peripherals and software stacks. Always verify target chip eligibility with:

```bash
python3 scripts/check_features.py --chip <variant> --check <feature...>
python3 scripts/check_features.py --require <feature1> <feature2>
python3 scripts/check_features.py --replaces <external_part>
```

## Table of Contents

- [Master 12-SoC Built-In Capability Matrix](#master-12-soc-built-in-capability-matrix)
- [External Part to Built-In Replacement Table](#external-part-to-built-in-replacement-table)
- [1. Standalone Wi-Fi Hotspot (SoftAP) & Captive Portal](#1-standalone-wi-fi-hotspot-softap--captive-portal)
- [2. Native USB-OTG: USB Host & USB Device](#2-native-usb-otg-usb-host--usb-device)
- [3. Bluetooth HID (BLE HOGP & Classic BT HID)](#3-bluetooth-hid-ble-hogp--classic-bt-hid)
- [4. ESP-NOW Direct Peer-to-Peer Wireless](#4-esp-now-direct-peer-to-peer-wireless)
- [5. Wi-Fi Promiscuous Mode, Raw TX, CSI Sensing & FTM Ranging](#5-wi-fi-promiscuous-mode-raw-tx-csi-sensing--ftm-ranging)
- [6. Capacitive Touch Sensing (v1 / v2 / v3)](#6-capacitive-touch-sensing-v1--v2--v3)
- [7. GPIO Matrix, IO_MUX Bypass, Dedicated GPIO & ETM](#7-gpio-matrix-io_mux-bypass-dedicated-gpio--etm)
- [8. ULP Co-Processor & LP Core](#8-ulp-co-processor--lp-core)
- [9. Additional Built-In BOM-Saving Peripherals](#9-additional-built-in-bom-saving-peripherals)

---

## Master 12-SoC Built-In Capability Matrix

Verified directly against `components/soc/<chip>/include/soc/soc_caps.h` in `espressif/esp-idf`:

| Feature | ESP32 | S2 | S3 | C2 | C3 | C5 | C6 | C61 | H2 | H4 | P4 | S31* |
|---|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|
| **Wi-Fi (SoftAP / ESP-NOW / Promiscuous)** | 2.4 | 2.4 | 2.4 | 2.4 | 2.4 | **2.4/5** | 2.4 | 2.4 | — | — | —† | 2.4 |
| **Wi-Fi CSI (Motion/Presence)** | Yes | Yes | Yes | — | Yes | Yes | Yes | Yes | — | — | —† | Yes |
| **Wi-Fi FTM (802.11mc Ranging)** | — | Yes | Yes | Yes | Yes | Yes | Yes | Yes | — | — | —† | Yes |
| **BLE (HOGP HID)** | 4.2 | — | 5.0 | 5.0 | 5.0 | 5.0 | 5.3 | 5.0 | 5.0 | **5.4/6.0** | —† | **5.4** |
| **Bluetooth Classic (BR/EDR HID/A2DP/SPP)** | **Yes** | — | — | — | — | — | — | — | — | — | — | **Yes** |
| **IEEE 802.15.4 (Thread/Zigbee)** | — | — | — | — | — | Yes | Yes | — | Yes | Yes | —† | Yes |
| **USB-OTG (Host & Device)** | — | **FS** | **FS** | — | — | — | — | — | — | **FS** | **HS+FS** | **HS** |
| **USB-Serial/JTAG (No CP2102/JTAG probe)** | — | — | Yes | — | Yes | Yes | Yes | Yes | Yes | Yes | Yes | Yes |
| **Capacitive Touch** | v1 (10) | v2 (14) | v2 (14) | — | — | — | — | — | — | **v3 (15)** | **v3 (14)** | **v3 (14)** |
| **ULP / LP Core** | FSM | FSM + RV | FSM + RV | — | — | **LP Core** | **LP Core** | — | — | — | **LP Core** | **LP Core** |
| **LP Buses (I2C/UART/SPI/ADC)** | ADC | ADC / RTC I2C | ADC / RTC I2C | — | — | I2C/UART | I2C/UART | — | — | — | I2C/UART/SPI/ADC | I2C/UART/SPI |
| **ETM (Event Task Matrix)** | — | — | — | — | — | Yes | Yes | Yes | Yes | Yes | Yes | Yes |
| **Dedicated GPIO (Single-Cycle)** | — | Yes | Yes | Yes | Yes | Yes | Yes | Yes | Yes | Yes | Yes | Yes |
| **RMT (LED/IR/1-Wire)** | Yes | Yes | **DMA** | — | Yes | Yes | Yes | — | Yes | Yes | **DMA** | **DMA** |
| **PCNT (Quadrature Encoder)** | Yes | Yes | Yes | — | — | Yes | Yes | — | Yes | Yes | Yes | Yes |
| **DAC (8-bit + Cosine)** | **2 ch** | **2 ch** | — | — | — | — | — | — | — | — | — | **2 ch** |
| **SDM (Sigma-Delta DAC)** | Yes | Yes | Yes | — | Yes | Yes | Yes | — | Yes | Yes | Yes | Yes |
| **Internal Temp Sensor** | — | Yes | Yes | Yes | Yes | Yes | Yes | Yes | Yes | Yes | Yes | Yes |
| **Analog Comparator** | — | — | — | — | — | Yes | — | Yes | Yes | Yes | Yes | Yes |
| **TWAI (CAN 2.0B / CAN FD)** | 1× 2.0B | 1× 2.0B | 1× 2.0B | — | 1× 2.0B | **2× FD** | 2× 2.0B | — | 1× 2.0B | **1× FD** | 3× 2.0B | **2× FD** |
| **Ethernet MAC (needs PHY)** | 100M | — | — | — | — | — | — | — | — | — | 100M | **1000M** |
| **PARLIO / BitScrambler** | — | — | — | — | — | Both | PARLIO | — | PARLIO | PARLIO | Both | Both |

*\*ESP32-S31 is next-gen; verify final production datasheet and IDF v6.x readiness before tape-out.*
*†ESP32-P4 has no onboard wireless radio; pair with ESP32-C6/C5/C61 over SDIO/SPI via `espressif/esp-hosted-mcu`.*

---

## External Part to Built-In Replacement Table

| External Part / Module You Can Skip | Built-In ESP32 Replacement | Compatible Chips | Remaining Passives / Key Caveats |
|---|---|---|---|
| Wi-Fi router / shield / config LCD + keypad | **SoftAP + Captive Portal + HTTP Server** | Any Wi-Fi SoC (not H2/H4/P4) | Use RFC 8910 DHCP Option 114 + DNS wildcard; HTTPS cannot be intercepted |
| MAX3421E USB Host Shield / USB bridge | **USB-OTG Host (`usb/usb_host.h`)** | S2, S3, H4, P4, S31 | **Requires external 5 V VBUS boost + 500 mA current-limit switch** |
| Teensy / Pro Micro USB keyboard/MIDI/MSC | **USB-OTG Device (`esp_tinyusb` / Arduino `USB.h`)** | S2, S3, H4, P4, S31 | Set USB Mode to TinyUSB; S3 shares PHY with USB-Serial/JTAG |
| RN-42 / HC-05 / wireless macro-pad IC | **Bluetooth HID (BLE HOGP / Classic BT HID)** | BLE: all except S2, P4; Classic: ESP32, S31 | Bonding + encryption mandatory for iOS/macOS/Windows/Android |
| nRF24L01+ / 433 MHz RF / router for local link | **ESP-NOW v1.0 (250 B) / v2.0 (1470 B)** | Any Wi-Fi SoC (5 GHz on C5) | Must share channel when concurrent with Wi-Fi STA |
| Dedicated Wi-Fi sniffer / PIR (experimental) / coarse ranging | **Promiscuous Mode, Wi-Fi CSI, Wi-Fi FTM** | Promisc: all Wi-Fi; CSI: all Wi-Fi except C2; FTM: all Wi-Fi except ESP32 | Authorized diagnostic use; encrypted payloads stay encrypted; FTM ~1–2 m |
| MPR121 / TTP223 touch IC / tactile switches | **Capacitive Touch (`esp_driver_touch_sens`)** | ESP32 (v1), S2/S3 (v2), H4/P4/S31 (v3) | Fixed GPIOs (no matrix); 470 Ω–1 kΩ series ESD resistor; never ground pad |
| External glue logic / PCB jumpers / inverter IC | **GPIO Matrix + ETM + Dedicated GPIO** | Matrix: all 12; ETM: C5/C6/C61/H2/H4/P4/S31 | SPI > 40 MHz (or > 26 MHz full-duplex) needs direct IO_MUX pins |
| External wake supervisor MCU (ATtiny / MSP430) | **ULP FSM / ULP-RISC-V / LP Core** | ESP32 (FSM), S2/S3 (FSM+RV), C5/C6/P4/S31 (LP Core) | Absent on C2/C3/C61/H2/H4; LP Core runs C + LP-I2C/UART in sleep & active |
| External LED/IR/1-Wire timing controller | **RMT (`esp_driver_rmt`)** | All except C2, C61 (DMA on S3/P4/S31) | Pin task off radio core or use DMA to avoid WS2812 Wi-Fi glitches |
| LS7366R quadrature decoder IC | **PCNT (`esp_driver_pcnt`)** | All except C2, C3, C61 | Hardware glitch filter + watch points; on C3 use `espressif/knob` |
| MCP4725 DAC (low-bandwidth analog output) | **DAC (8-bit) or SDM (`esp_driver_sdm`) + RC filter** | DAC: ESP32, S2, S31; SDM: all except C2, C61 | SDM only needs 1 resistor + 1 capacitor (low-pass filter) |
| LM393 / TLV3501 analog comparator | **Analog Comparator (`esp_driver_ana_cmpr`)** | C5, C61, H2, H4, P4, S31 | Internal reference 0–70% VDD (10% steps) or external ref; ETM-linkable |
| Board/die thermal sensor | **Internal Temp Sensor (`esp_driver_tsens`)** | All except original ESP32 | Measures silicon die temp (typically 5–15 °C above ambient) |
| CP2102 / CH340 USB-UART + ESP-Prog JTAG | **Built-In USB-Serial/JTAG** | S3, C3, C5, C6, C61, H2, H4, P4, S31 | Reserve USB D-/D+ pins; wire BOOT button in case firmware repurposes pins |
| MCP2515 SPI CAN controller | **Built-In TWAI (CAN 2.0B / CAN FD)** | All except C2, C61 (CAN FD: C5, H4, S31) | **Still requires a 3.3 V CAN transceiver** (e.g., SN65HVD230 / TJA1051T/3) |
| W5500 SPI Ethernet / ATECC608 crypto / shift regs | **Ethernet MAC, Crypto+TRNG+eFuse, PARLIO** | EMAC: ESP32, P4, S31; PARLIO: C5/C6/H2/H4/P4/S31 | EMAC still requires an RMII/RGMII PHY (e.g., LAN8720 / IP101 / RTL8211) |

---

## 1. Standalone Wi-Fi Hotspot (SoftAP) & Captive Portal

An ESP32 Wi-Fi SoC can broadcast its own local Wi-Fi network (`WIFI_MODE_AP` or `WIFI_MODE_APSTA`) and serve a configuration/control web UI directly to phones and laptops—eliminating external routers, Wi-Fi shields, and physical configuration screens/keypads.

### Modern Captive Portal Architecture (2026 Standard)
Relying on DNS redirection alone is unreliable on modern iOS, Android, and macOS because of HTTPS/HSTS. Combine **both** mechanisms:
1. **DHCP Option 114 (RFC 8910 — preferred primary trigger):** The ESP32 DHCP server advertises the portal URL directly in the DHCP lease via `esp_netif_dhcps_option(ap_netif, ESP_NETIF_OP_SET, ESP_NETIF_CAPTIVEPORTAL_URI, uri, strlen(uri))` (wrapped by example Kconfig `CONFIG_ESP_ENABLE_DHCP_CAPTIVEPORTAL` in `examples/protocols/http_server/captive_portal`). Modern phones open the sign-in sheet immediately without DNS spoofing or TLS errors.
2. **DNS Wildcard + HTTP `302` Fallback:** Run a minimal UDP port-53 DNS responder that answers every `A` query with the SoftAP IP (default `192.168.4.1`) and redirect unknown HTTP paths (OS connectivity checks such as `/generate_204`, `/hotspot-detect.html`, `/connecttest.txt`) with `302 Found` to `http://192.168.4.1/`.

### Framework Patterns
- **ESP-IDF v5.5 / v6.0:** `esp_wifi` + `esp_http_server` + `esp_netif` (`REQUIRES esp_wifi esp_http_server esp_netif nvs_flash`). For Wi-Fi onboarding specifically, prefer Espressif's managed **`espressif/network_provisioning`** component (supports SoftAP + BLE provisioning with proof-of-possession security).
- **Arduino-ESP32 v3.x:** `WiFi.softAP(ssid, pass)` + `<DNSServer.h>` (`dnsServer.start(53, "*", WiFi.softAPIP())`) + `<WebServer.h>` (or `ESPAsyncWebServer`).

### Critical Gotchas
- **iOS "Weak Security" warning:** Never use `WIFI_AUTH_WPA_WPA2_PSK` (enables TKIP). Set `ap.authmode = WIFI_AUTH_WPA2_PSK` and `ap.pairwise_cipher = WIFI_CIPHER_TYPE_CCMP` (or `WIFI_AUTH_WPA3_PSK`).
- **AP+STA subnet clash:** If the upstream router uses `192.168.4.x`, change the SoftAP IP via `esp_netif_dhcps_stop()` → `esp_netif_set_ip_info()` → `esp_netif_dhcps_start()`.
- **Max clients & power:** Default `ap.max_connection` is 4 (hardware ceiling `ESP_WIFI_MAX_CONN_NUM`; 4 max on ESP32-C2). SoftAP does not support modem power save (~70–120 mA continuous).
- **ESP32-C5 5 GHz SoftAP:** Works on non-DFS 5 GHz channels only (no radar/DFS detection on chip).

---

## 2. Native USB-OTG: USB Host & USB Device

Chips with a hardware **USB-OTG** controller can act as either a **USB Host** (reading USB keyboards, mice, gamepads, flash drives, CDC serial/4G modems, UVC webcams) or a **USB Device** (emulating a USB keyboard, mouse, gamepad, MIDI instrument, mass-storage drive, or virtual COM port)—replacing MAX3421E host shields, FTDI/CP2102 bridges, and separate HID microcontrollers.

### Silicon & Pin Map (Verified from `soc_caps.h` / `io_mux_reg.h`)

| Chip | USB-OTG Role & Speed | OTG D- / D+ Pins | Separate USB-Serial/JTAG Pins | Host Channels |
|---|---|---|---|---|
| **ESP32-S2** | Host + Device (Full-Speed 12 Mbps) | `GPIO19` / `GPIO20` | None | 8 |
| **ESP32-S3** | Host + Device (Full-Speed 12 Mbps) | `GPIO19` / `GPIO20` *(shared PHY)* | `GPIO19` / `GPIO20` *(one at a time)* | 8 |
| **ESP32-H4** | Host + Device (Full-Speed 12 Mbps) | `GPIO21` / `GPIO22` | `GPIO13` / `GPIO14` | — |
| **ESP32-P4** | **2× OTG:** High-Speed (480 Mbps) + Full-Speed (12 Mbps) | HS: dedicated pads (pins 49/50); FS: `GPIO26` / `GPIO27` | `GPIO24` / `GPIO25` | 16 (HS) / 8 (FS) |
| **ESP32-S31** | Host + Device (High-Speed 480 Mbps) | Dedicated HS pads | `GPIO33` / `GPIO34` | — |
| **C3, C5, C6, C61, H2** | **NO USB-OTG** (cannot be USB Host or TinyUSB HID/MSC) | — | C3 `18/19`, C5 `13/14`, C6/C61 `12/13`, H2 `26/27` | 0 |
| **ESP32, ESP32-C2** | **No native USB** | — | None | 0 |

### Mandatory USB Host Hardware Requirement (VBUS Power)
The ESP32 USB-OTG peripheral handles **data lines (`D-`/`D+`) only**—it does **not** boost 3.3 V to 5 V. For USB Host mode:
- Provide a regulated **5 V VBUS rail** (from an external 5 V supply or a boost converter) through a current-limiting load switch (e.g., SY6280 / AP22802 / TPS2051B set to ~500 mA) and bulk decoupling (~100–150 µF on VBUS so hot-plugging a flash drive does not brown out the ESP32).
- On dev boards with two USB ports (e.g., ESP32-S3-DevKitC-1), power via the UART port or external 5 V pin and check whether the OTG VBUS solder jumper must be closed.

### ESP-IDF v5.5 / v6.0 Stack & Component Registry
- **USB Host Core (`usb/usb_host.h`):** Built-in `REQUIRES usb` in ESP-IDF v5.5; **in ESP-IDF v6.0+, `usb` moved out of core IDF to the Component Registry** — run `idf.py add-dependency "espressif/usb"` (`espressif/usb: "^1.0.0"` in `idf_component.yml`). Call `usb_host_install(&host_config)` and run a dedicated daemon task calling `usb_host_lib_handle_events()`. Enable USB hubs with `CONFIG_USB_HOST_HUBS_SUPPORTED=y`. On ESP32-P4, select the FS controller with `usb_host_config_t.peripheral_map = BIT1`.
- **Official USB Host Class Drivers (`idf.py add-dependency`):**
  - `espressif/usb_host_hid` — USB keyboards, mice, boot/report-protocol HID peripherals
  - `espressif/usb_host_msc` — USB flash drives mounted to VFS (`fopen`/`fread`/`fwrite`) + `espressif/esp_msc_ota` for USB-stick firmware updates
  - `espressif/usb_host_cdc_acm` — USB-UART bridges, modems, other MCUs
  - `espressif/usb_host_uvc` — USB webcams (raise `CONFIG_USB_HOST_CONTROL_TRANSFER_MAX_SIZE` to `2048`; S2/S3 limited to `wMaxPacketSize <= 512`, ~500 KB/s MJPEG; P4 HS handles high-bandwidth UVC)
- **USB Device (`espressif/esp_tinyusb`):** CDC-ACM, HID, MSC, MIDI, NCM/RNDIS, UAC (`espressif/usb_device_uac`).

### Arduino-ESP32 v3.x Stack
- **USB Device (built-in):** Set board **USB Mode → `USB-OTG (TinyUSB)`**, include `"USB.h"` plus `"USBHIDKeyboard.h"`, `"USBHIDMouse.h"`, `"USBHIDGamepad.h"`, `"USBMSC.h"`, or `"USBMIDI.h"`; call each class's `.begin()` **before** `USB.begin()`.
- **USB Host in Arduino-ESP32 v3.x:** Arduino-ESP32 v3 sits on ESP-IDF v5.5 and exposes `<usb/usb_host.h>` directly (or use community wrappers like `EspUsbHost` built on top of `usb_host_install()`).

### Critical Gotchas
- **ESP32-S3 flashing trap:** USB-Serial/JTAG and USB-OTG share `GPIO19`/`20`. Once firmware switches `GPIO19`/`20` to OTG Host/Device, auto-reset flashing stops working—hold **BOOT** and tap **RESET** to enter download mode.
- **No USB PD / HNP / SRP:** Role switching works in software, but USB Power Delivery and OTG HNP/SRP negotiation are not built in.

---

## 3. Bluetooth HID (BLE HOGP & Classic BT HID)

An ESP32 with Bluetooth can pair natively with Windows, macOS, Linux, iOS, and Android as a wireless keyboard, mouse, media remote, gamepad, or IMU-driven air mouse—eliminating external Bluetooth HID modules (RN-42/HC-05) and dedicated keyboard encoders.

### Silicon Eligibility (Avoid the S2/S3/P4 Traps!)
- **BLE HID (HOGP — HID over GATT Profile):** Supported on **ESP32, S3, C2, C3, C5, C6, C61, H2, H4, S31**. Best choice for modern hosts (including iOS/iPadOS) and battery-powered macro pads/remotes.
- **Bluetooth Classic HID (BR/EDR):** Supported on **ESP32 (original) and ESP32-S31 ONLY**. **ESP32-S3 does NOT have Bluetooth Classic.**
- **No Bluetooth Hardware:** **ESP32-S2** and **ESP32-P4** cannot do Bluetooth HID natively.

### Framework Patterns
- **ESP-IDF v5.5 / v6.0:**
  - Use the **`esp_hid`** component (`esp_hidd_dev_init(&config, ESP_HID_TRANSPORT_BLE | ESP_HID_TRANSPORT_BT, callback)` — see IDF `examples/bluetooth/esp_hid_device`).
  - **Prefer NimBLE** (`CONFIG_BT_NIMBLE_ENABLED=y`) for BLE-only HID: saves ~45–50 KB DRAM compared to Bluedroid and is supported across all BLE chips. Use Bluedroid only when Bluetooth Classic BR/EDR HID is required.
- **Arduino-ESP32 v3.x:**
  - Prefer **`NimBLE-Arduino` v2.x** (`NimBLEHIDDevice`) rather than older Bluedroid-based `ESP32-BLE-Keyboard` forks, which frequently hit compile or heap issues under Arduino-ESP32 v3.x.

### Mandatory Pairing & OS Compatibility Rules
- **Encryption & Bonding Required:** iOS, macOS, Windows 11, and Android silently refuse HID input reports from unencrypted links. Enable Secure Connections + bonding (`ESP_LE_AUTH_REQ_SC_BOND` or `ESP_LE_AUTH_REQ_SC_MITM_BOND`) and wait for the encryption-change callback (`BLE_GAP_EVENT_ENC_CHANGE` / `ESP_GAP_BLE_AUTH_CMPL_EVT`) before sending reports.
- **Required GATT Services & Appearance:** Advertise GAP Appearance (`0x03C1` Keyboard, `0x03C2` Mouse, `0x03C4` Gamepad), HID Service UUID `0x1812`, Battery Service `0x180F`, and Device Information `0x180A` (PnP ID characteristic) so OS Bluetooth settings display and reconnect reliably.
- **Latency Tuning:** Request a 7.5–15 ms BLE connection interval for snappy mouse/gaming input; relax to 30–100 ms with peripheral latency for battery macro pads.

---

## 4. ESP-NOW Direct Peer-to-Peer Wireless

ESP-NOW is Espressif's connectionless, router-free 802.11 action-frame protocol allowing multiple ESP boards to exchange sensor readings, button events, telemetry, or voice/audio frames with sub-5 ms latency—replacing external nRF24L01+, CC1101, or 433 MHz RF modules.

### Capabilities & Limits (ESP-IDF v5.5 / v6.0)
- **Supported Chips:** All Wi-Fi SoCs (**ESP32, S2, S3, C2, C3, C5, C6, C61, S31**). **Not** H2/H4 (no Wi-Fi); P4 requires an ESP-Hosted co-processor.
- **Payload Size (v1.0 vs v2.0):**
  - **v1.0:** 250 bytes (`ESP_NOW_MAX_DATA_LEN`).
  - **v2.0 (IDF ≥ v5.4):** **1470 bytes (`ESP_NOW_MAX_DATA_LEN_V2`)** — single-frame telemetry bursts, JSON payloads, or compressed audio without manual splitting. Verify peer version with `esp_now_get_version()`; cap at ≤ 250 B when talking to v1.0 peers.
- **5 GHz ESP-NOW on ESP32-C5:** Configure country code, `esp_wifi_set_band_mode(WIFI_BAND_MODE_5G_ONLY)` (or auto), and `esp_wifi_set_channel()` to run ESP-NOW in the less congested 5 GHz band.
- **Long-Range Mode (`WIFI_PROTOCOL_LR`):** Set `esp_wifi_set_protocol(WIFI_IF_STA, WIFI_PROTOCOL_LR)` on both endpoints to trade throughput for several hundred meters of line-of-sight range.
- **Peer Limits:** Up to **20 peers** (`ESP_NOW_MAX_TOTAL_PEER_NUM`); encrypted peers default 7, max 17 via `CONFIG_ESP_WIFI_ESPNOW_MAX_ENCRYPT_NUM` (ESP32-C2: default 2, max 4). For > 20 nodes, use broadcast (`FF:FF:FF:FF:FF:FF`) or the managed **`espressif/esp-now`** component (adds fragmentation, group addressing, app-layer encryption, OTA, and RSSI-gated forwarding).

### Modern APIs (Do Not Emit Removed v5/v2 Calls!)
- **ESP-IDF v6.0 Rate Configuration:** Legacy `esp_wifi_config_espnow_rate()` is **removed in ESP-IDF v6.0**. Always use `esp_now_set_peer_rate_config(peer_mac, &rate_cfg)` in this exact sequence:
  1. `esp_wifi_start()`
  2. `esp_now_init()`
  3. `esp_now_add_peer(&peer_info)`
  4. `esp_now_set_peer_rate_config(peer_info.peer_addr, &rate_cfg)`
- **Receive Callback RSSI:** Read `info->rx_ctrl->rssi` directly from `const esp_now_recv_info_t *info` (no promiscuous workaround needed since IDF v5.0.1).
- **Arduino-ESP32 v3.x Object-Oriented API (`#include "ESP32_NOW.h"`):** Prefer the modern `ESP_NOW` global singleton + subclassing `ESP_NOW_Peer` (`onReceive()`, `onSent()`, `ESP_NOW.begin()`, `ESP_NOW.onNewPeer()`) over legacy C wrappers.

### Critical Gotchas
- **Concurrent Wi-Fi STA + ESP-NOW:** Both share the single radio channel. Once associated to a router, all ESP-NOW peers **must** operate on the router's channel (the STA cannot hop channels).
- **Power Saving:** Default ESP-NOW keeps the RX radio on (~60–80 mA). Use `esp_now_set_wake_window()` + `esp_wifi_connectionless_module_set_wake_interval()` (plus `CONFIG_ESP_WIFI_STA_DISCONNECTED_PM_ENABLE=y` when unconnected) and synchronize TX/RX windows, or use sender deep sleep with wake-on-button/timer.

---

## 5. Wi-Fi Promiscuous Mode, Raw TX, CSI Sensing & FTM Ranging

> **Scope & Authorization:** Use promiscuous capture and raw 802.11 frame transmission strictly for RF diagnostics, channel planning, authorized network monitoring, and research on networks you own or have explicit permission to test.

### 1. Promiscuous Packet Monitoring (`esp_wifi_set_promiscuous`)
Replaces external USB monitor-mode adapters for channel-utilization meters, beacon/probe analyzers, and RSSI heatmaps across all Wi-Fi ESP32 chips (**2.4 GHz** on all Wi-Fi SoCs; **2.4 & 5 GHz 11ac/11ax 20 MHz** on **ESP32-C5**, which can also run promiscuous mode concurrently with STA).
- **API Sequence:** `esp_wifi_set_promiscuous_filter(&filter)` → `esp_wifi_set_promiscuous_rx_cb(cb)` → `esp_wifi_set_promiscuous(true)` → cycle channels with `esp_wifi_set_channel(ch, WIFI_SECOND_CHAN_NONE)`.
- **Callback Hygiene:** `cb(void *buf, wifi_promiscuous_pkt_type_t type)` executes in the high-priority Wi-Fi task—copy only the needed header/metadata (`pkt->rx_ctrl.rssi`, MACs, frame subtype) into a FreeRTOS queue/ringbuffer and return immediately. Never run `ESP_LOGI`, file I/O, or blocking calls inside the callback.
- **Encryption Reality:** Captures management/control headers and encrypted data frames; WPA2/WPA3 payloads remain unreadable without credentials and the captured handshake/PMK.

### 2. Raw 802.11 Frame TX (`esp_wifi_80211_tx`)
Transmits custom management/data/vendor frames (hardware automatically appends FCS; fix PHY rate with `esp_wifi_config_80211_tx_rate()`). Useful for custom low-overhead beacons and protocol testing.

### 3. Wi-Fi CSI — Channel State Information (`espressif/esp-csi`)
Extracts per-OFDM-subcarrier amplitude and phase (`CONFIG_ESP_WIFI_CSI_ENABLED=y`, `esp_wifi_set_csi_rx_cb()`) to detect **human presence, motion, gestures, and breathing** using existing Wi-Fi / ESP-NOW traffic—replacing standalone PIR or radar modules in indoor sensing setups.
- **Supported Chips:** All Wi-Fi SoCs **except ESP32-C2** (`SOC_WIFI_CSI_SUPPORT` is absent on C2).
- **Memory Rule:** Copy `info->buf` inside the callback before returning; the driver frees the buffer immediately on return.

### 4. Wi-Fi FTM — 802.11mc Indoor Ranging (`esp_wifi_ftm_initiate_session`)
Measures round-trip time (RTT) to an FTM-capable AP or another ESP32 SoftAP (`wifi_ftm_initiator_cfg_t`, `WIFI_EVENT_FTM_REPORT`) without associating to the AP.
- **Supported Chips:** **S2, S3, C2, C3, C5, C6, C61, S31** (**NOT original ESP32**).
- **Accuracy:** Typically **±1–2 m** line-of-sight (good for room/zone presence; use UWB or BLE Channel Sounding on H4 when sub-meter precision is required).

---

## 6. Capacitive Touch Sensing (v1 / v2 / v3)

Built-in capacitive touch channels turn bare PCB copper pads, foil, or wires into buttons, sliders, and proximity sensors—eliminating mechanical switches and external touch ICs (MPR121, TTP223, CAP1188).

### Hardware Generations & Fixed GPIO Maps (No GPIO Matrix Remapping!)

| Generation | Chips | External Channels & Fixed GPIOs | Reading Polarity | Key Capabilities |
|---|---|---|---|---|
| **v1** | **ESP32** | 10 ch (`TOUCH0`–`9`): `GPIO4, 0, 2, 15, 13, 12, 14, 27, 33, 32` | **Decreases** on touch | Basic IIR filter, deep-sleep wake, ULP FSM readable |
| **v2** | **ESP32-S2, ESP32-S3** | 14 ch (`TOUCH1`–`14`): `GPIO1`–`GPIO14` | **Increases** on touch | Hardware benchmark, **waterproof guard ring**, **proximity (up to 3 ch)**, denoise channel (`T0`), sleep wake |
| **v3** | **ESP32-P4** | 14 ch (`TOUCH1`–`14`): `GPIO2`–`GPIO15` (`T0` internal) | **Increases** on touch | **3-frequency hopping**, waterproof, proximity (3 ch), passes 3 V conducted-immunity (EMS) testing |
| **v3** | **ESP32-H4** | 15 ch (`TOUCH0`–`14`): `GPIO0`–`3`, `GPIO29`–`39` | **Increases** on touch | 3-frequency hopping, waterproof, proximity (3 ch), sleep wake |
| **v3** | **ESP32-S31** | 14 ch (`TOUCH0`–`13`): `GPIO6`–`GPIO19` | **Increases** on touch | 3-frequency hopping, waterproof, proximity (3 ch), sleep wake |
| **None** | **C2, C3, C5, C6, C61, H2** | **No touch hardware** | — | Use an external touch IC (e.g., TTP223/MPR121) or pick S2/S3/H4/P4 |

### Modern ESP-IDF v5.5 / v6.0 Driver
- **Modern Header:** `#include "driver/touch_sens.h"` with `REQUIRES esp_driver_touch_sens` (unified v1/v2/v3 driver covering ESP32, S2, S3, H4, P4, and S31, replacing legacy `driver/touch_pad.h`).
- **Arduino-ESP32 v3.x:** `touchRead(pin)` + `touchAttachInterrupt(pin, isr, threshold)` + `esp_sleep_enable_touchpad_wakeup()`.

### Hardware & PCB Rules
- **Never tie a touch pad to GND** (locks readings to a stuck constant).
- Add a **470 Ω–1 kΩ series resistor** near the MCU pin for ESD protection and RF noise damping; use a hatched ground plane behind pads.
- **Acrylic/glass overlays:** Always recalibrate baseline thresholds after adding or changing overlay material/thickness.
- **Scan latency:** ~2 ms per channel (~2n ms for n channels).

---

## 7. GPIO Matrix, IO_MUX Bypass, Dedicated GPIO & ETM

ESP32's internal signal crossbar lets firmware fix PCB wiring mistakes, reroute buses around strapping/PSRAM pins, and connect peripherals together internally without external jumpers or glue logic.

### 1. GPIO Matrix vs. Direct IO_MUX
- **GPIO Matrix:** Routes almost any digital peripheral (SPI, I2C, UART, I2S, LEDC, MCPWM, RMT, PCNT, TWAI, SDM) to any valid output/input GPIO. Adds ~25 ns propagation delay (~1–2 APB cycles).
- **Direct IO_MUX Bypass:** Specific default pins bypass the matrix for maximum speed:
  - **SPI Master:** Up to **80 MHz** on direct IO_MUX pins vs **40 MHz** (and **26 MHz max full-duplex**) through the GPIO Matrix.
  - **Resetting stale IOMUX functions:** Call `gpio_reset_pin(pin)` or `gpio_func_sel(pin, PIN_FUNC_GPIO)` when reclaiming pins that boot on JTAG/SDIO/UART functions (e.g., ESP32-C6 `GPIO20`).
- **Fixed Analog/PHY Pins (Never Matrix-Routed):** ADC, DAC, Touch, Analog Comparator (`ana_cmpr`), USB `D-`/`D+`, RTC/XTAL, and MIPI-DSI/CSI are hardwired to specific pads.

### 2. Internal Peripheral-to-Peripheral Routing & Signal Inversion (Zero Wires)
Using `#include "esp_rom_gpio.h"`:
- **Hardware logic inversion (no external NOT gate):** Pass `out_inv = true` to `esp_rom_gpio_connect_out_signal(gpio, sig_idx, true, false)` or `inv = true` to `esp_rom_gpio_connect_in_signal(gpio, sig_idx, true)` (UART also exposes `uart_set_line_inverse()`).
- **Internal loopback / chaining without jumper wires:** Connect one peripheral's output signal and another peripheral's input signal to the same GPIO (with input+output enabled on the pad)—for example, feeding LEDC/RMT pulses directly into PCNT, or running built-in UART/SPI self-tests.

### 3. Dedicated GPIO (`driver/dedic_gpio.h`, `esp_driver_gpio`)
Available on **all variants except original ESP32** (`SOC_DEDICATED_GPIO_SUPPORTED=1`). Binds up to 8 GPIOs directly to CPU instructions for single-cycle parallel writes/reads—ideal for custom high-speed bit-banged buses or software UART (`examples/peripherals/dedicated_gpio/soft_uart`) without an external CPLD.

### 4. Event Task Matrix — ETM (`esp_etm.h`, `REQUIRES esp_hw_support`)
Available on **ESP32-C5, C6, C61, H2, H4, P4, S31** (`SOC_ETM_SUPPORTED=1`). Core channel wiring lives in `#include "esp_etm.h"` (component `esp_hw_support`), paired with per-peripheral ETM headers (`driver/gpio_etm.h`, `driver/gptimer_etm.h`, etc.). Connects peripheral **events** directly to peripheral **tasks** in silicon with **zero CPU intervention and zero ISR jitter**:
- Example 1: GPIO rising edge → starts/captures `GPTimer` or triggers `ADC` sample.
- Example 2: Analog Comparator (`ana_cmpr`) threshold trip → immediately cuts off `MCPWM`/`LEDC` motor gate drive (hardware over-current fault protection without waiting for software!).
- Example 3: `GPTimer` alarm → toggles GPIO or wakes/triggers LP Core.

---

## 8. ULP Co-Processor & LP Core

Instead of adding an external ATtiny/MSP430 supervisor MCU or analog window-comparator circuit to poll sensors while saving battery, use the on-chip Ultra-Low-Power coprocessor or Low-Power RISC-V Core to monitor thresholds at ~10–30 µA and wake the High-Performance (HP) CPU only when an event occurs.

### Three Hardware Generations

| Architecture | Supported Chips | Programming Model | Peripherals Accessible in Deep Sleep | Active-Mode Concurrency |
|---|---|---|---|---|
| **ULP FSM** | **ESP32, S2, S3** | ULP assembly / C macros (`ulp_fsm_common.h`) | RTC GPIO, SAR ADC, Touch (ESP32), I2C (bit-bang/RTC I2C) | Deep sleep only |
| **ULP-RISC-V** | **ESP32-S2, ESP32-S3** | Standard C (`ulp_riscv.h`, RV32IMC) | RTC GPIO, SAR ADC, Touch, RTC I2C (`ulp_riscv_i2c_*`) | Deep sleep only |
| **LP Core** | **ESP32-C5, C6, P4, S31** | Standard C (`ulp_lp_core.h`, full RV32IMAC + debug + interrupts) | **LP-GPIO, LP-I2C, LP-UART**, ETM; **+ LP-SPI** (P4, S31); **+ LP-ADC** (P4) | **Runs even while HP CPU is awake!** |
| **None** | **C2, C3, C61, H2, H4** | — | Standard deep sleep timer/GPIO wake only (H4 supports autonomous BLE adv) | — |

### ESP-IDF v5.5 / v6.0 Integration
- Enable `CONFIG_ULP_COPROC_ENABLED=y` and select `CONFIG_ULP_COPROC_TYPE_LP_CORE` (C5/C6/P4/S31) or `CONFIG_ULP_COPROC_TYPE_RISCV` (S2/S3).
- Build the ULP/LP binary automatically via `ulp_embed_binary()` in `CMakeLists.txt`, then load and start from HP `app_main()`:
  - `ulp_lp_core_load_binary(...)` → `ulp_lp_core_run(&cfg)` → inside LP code, share variables via `RTC_DATA_ATTR` / shared LP SRAM and call `ulp_lp_core_wakeup_main_processor()` when thresholds trip.
- **Note for ESP32-C6/C5 LP-I2C:** `LP_I2C_NUM_0` is accessible from the HP CPU too, letting you initialize sensors before sleeping or poll them seamlessly on the LP Core.

---

## 9. Additional Built-In BOM-Saving Peripherals

### RMT — Remote Control Transceiver (`driver/rmt_tx.h`, `driver/rmt_rx.h`, `REQUIRES esp_driver_rmt`)
- **Supported:** All chips **except ESP32-C2 and ESP32-C61**. Hardware **DMA** (`flags.with_dma`) on **ESP32-S3, P4, S31**.
- **Replaces:** Dedicated WS2812/SK6812 LED controllers, IR encoder/decoder ICs (NEC/RC5), 1-Wire bridge chips (DS18B20 via `espressif/onewire_bus`), DShot ESC generators, stepper pulse generators, and DMX512 transmitters.
- **Gotchas:** On non-DMA chips running Wi-Fi/BLE, create the RMT channel from a task pinned away from the radio core or enlarge `mem_block_symbols` (stay within 1 block = 48 symbols on S3 / 64 on ESP32 if you need all channels). Never call `rmt_transmit()` from an ISR.

### PCNT — Hardware Pulse Counter (`driver/pulse_cnt.h`, `REQUIRES esp_driver_pcnt`)
- **Supported:** All chips **except ESP32-C2, ESP32-C3, and ESP32-C61**.
- **Replaces:** External quadrature encoder counter ICs (LS7366R) and tachometer/flow-meter counters. Includes a hardware glitch filter (`pcnt_unit_set_glitch_filter()`) and watch-point interrupts (`pcnt_unit_add_watch_point()`).
- **C3 Workaround:** Use the `espressif/knob` software decoder for human-turned rotary encoders.

### DAC & Sigma-Delta Modulator — SDM (`driver/dac_oneshot.h`, `driver/sdm.h`)
- **True 8-bit DAC (`REQUIRES esp_driver_dac`):** Only **ESP32 (`GPIO25`/`26`)**, **ESP32-S2 (`GPIO17`/`18`)**, and **ESP32-S31** (2 channels; supports oneshot, continuous DMA, and hardware cosine wave generation via `driver/dac_cosine.h`). Note output tops out around ~3.1–3.2 V on a 3.3 V rail.
- **Sigma-Delta Modulator (`REQUIRES esp_driver_sdm`):** Available on **10 of 12 chips** (all except **ESP32-C2** and **ESP32-C61**), routable to **any output GPIO** via the GPIO Matrix! Pair with a simple external RC low-pass filter (e.g., 1 kΩ + 100 nF) to produce smooth analog control voltages or low-cost audio without an MCP4725 external DAC.

### Analog Comparator (`driver/ana_cmpr.h`, `REQUIRES esp_driver_ana_cmpr`)
- **Supported:** **ESP32-C5, C61, H2, H4, P4, S31** (**NOT** ESP32, S2, S3, C2, C3, or C6!).
- **Fixed Analog Pads (Not GPIO-Matrix Routable):** C5/C61 `GPIO9` (src) / `GPIO8` (ext ref); H2 `GPIO11` (src) / `GPIO10` (ext ref); H4 `GPIO0`–`GPIO3`; P4 Unit 0 `GPIO52`/`51` & Unit 1 `GPIO54`/`53`; S31 `GPIO37`–`GPIO40`.
- **Replaces:** External LM393 / TLV3501 comparators for zero-crossing detection, battery threshold trips, and hardware over-current cutoffs.
- **Features:** Supports internal stepped reference (0%–70% VDD in 10% increments) or an external reference pad, programmable hysteresis/debounce, and direct **ETM** integration (C5/C61/H4/P4/S31) to trip MCPWM/LEDC/GPTimer without CPU latency.

### Internal Temperature Sensor (`driver/temperature_sensor.h`, `REQUIRES esp_driver_tsens`)
- **Supported:** **All 11 modern SoCs** (S2, S3, C2, C3, C5, C6, C61, H2, H4, P4, S31). **Not supported on original ESP32** (legacy Hall and temp sensor APIs removed in ESP-IDF v5+).
- **Usage:** Pick the narrowest temperature range (`range_min` / `range_max`) covering your operating envelope for minimum quantization error (±1–3 °C). Measures internal silicon die temperature (~5–15 °C above ambient under Wi-Fi/CPU load)—great for thermal throttling and self-diagnostics, not ambient room thermometry.

### Built-In USB-Serial/JTAG Debugger
- **Supported:** **ESP32-S3, C3, C5, C6, C61, H2, H4, P4, S31** (**NOT** original ESP32, S2, or C2).
- **Replaces:** External CP2102/CH340 USB-to-UART bridge ICs AND external FT2232/ESP-Prog JTAG adapters—wire `D-`/`D+` directly to a USB-C connector (with 5.1 kΩ CC pull-downs + ESD protection) for flashing, serial logging, and OpenOCD GDB debugging.

### TWAI (CAN 2.0B / CAN FD), Ethernet MAC, Hardware Crypto & PARLIO
- **TWAI (`esp_twai.h` / `esp_twai_onchip.h`, `REQUIRES esp_driver_twai`):** Built-in CAN controller on all chips **except C2 and C61**; **CAN FD** supported on **ESP32-C5 (2×), ESP32-H4 (1×), and ESP32-S31 (2×)** (ESP32-P4 has 3× CAN 2.0B; C6 has 2× CAN 2.0B). Always use modern `esp_twai.h`/`esp_twai_onchip.h` (legacy `driver/twai.h` is deprecated and lacks CAN FD / multi-controller support). Eliminates external MCP2515 SPI CAN controllers—still requires a 3.3 V CAN transceiver IC (SN65HVD230 / TJA1051T/3) and 120 Ω bus termination.
- **Ethernet MAC (`esp_eth`):** Built-in 10/100 RMII MAC on **ESP32** and **ESP32-P4** (with IEEE 1588v2 PTP on P4), and **1000 Mbps Gigabit MAC + PTP** on **ESP32-S31**. Eliminates SPI Ethernet MAC+PHY chips (W5500); requires only a low-cost external PHY (LAN8720, IP101, RTL8201, or RTL8211 for 1000M).
- **Hardware Crypto & TRNG:** On-chip AES, SHA, RSA/ECC/ECDSA, HMAC, Digital Signature (DS) peripheral (private key never leaves eFuse/hardware), Flash Encryption, Secure Boot v2, and True RNG (`esp_random()`, hardware-backed when RF/SAR ADC entropy source is enabled)—often eliminating external ATECC608 secure elements.
- **PARLIO & BitScrambler (`esp_driver_parlio`, `esp_driver_bitscrambler`):** DMA-driven parallel I/O bus (8-bit on C5/H2/H4, 16-bit on C6/P4/S31) + programmable bit-stream engine (C5, P4, S31) replacing shift registers or small CPLDs for LED matrices, emulated I80 LCDs, and custom serial protocols.
