#!/usr/bin/env python3
"""ESP32 Built-In Feature & BOM-Replacement Checker.

Verifies silicon eligibility across all 12 Espressif ESP32-family SoCs
(grounded in espressif/esp-idf soc_caps.h), filters chips that satisfy a
required set of built-in features, and maps external parts/modules to
native ESP32 hardware & software replacements.

Python 3.9+ compatible. Uses only standard library modules.

Usage:
    python3 scripts/check_features.py --chip esp32-s3
    python3 scripts/check_features.py --chip esp32-c6 --check usb_host esp_now
    python3 scripts/check_features.py --require usb_host ble_hid touch
    python3 scripts/check_features.py --replaces nrf24l01
    python3 scripts/check_features.py --list-features --format text
"""

import argparse
import json
import re
import sys
from typing import Any, Dict, List, Optional, Tuple


# Ensure UTF-8 output on Windows Git Bash / narrow consoles
if hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
if hasattr(sys.stderr, "reconfigure"):
    try:
        sys.stderr.reconfigure(encoding="utf-8")
    except Exception:
        pass


ALL_CHIPS: Tuple[str, ...] = (
    "esp32",
    "esp32s2",
    "esp32s3",
    "esp32c2",
    "esp32c3",
    "esp32c5",
    "esp32c6",
    "esp32c61",
    "esp32h2",
    "esp32h4",
    "esp32p4",
    "esp32s31",
)

ADVISORY_CHIPS = {"esp32s31"}

CHIP_METADATA: Dict[str, Dict[str, Any]] = {
    "esp32": {
        "display": "ESP32",
        "arch": "Dual-core Xtensa LX6 (240 MHz)",
        "advisory": False,
        "summary": "Legacy Wi-Fi 4 + BT Classic/BLE 4.2 + 2x DAC + 10x Touch v1 + 100M EMAC",
    },
    "esp32s2": {
        "display": "ESP32-S2",
        "arch": "Single-core Xtensa LX7 (240 MHz)",
        "advisory": False,
        "summary": "Wi-Fi 4 (no BT) + USB-OTG FS + 14x Touch v2 + 2x DAC + ULP-RISC-V",
    },
    "esp32s3": {
        "display": "ESP32-S3",
        "arch": "Dual-core Xtensa LX7 (240 MHz)",
        "advisory": False,
        "summary": "Wi-Fi 4 + BLE 5.0 + USB-OTG FS + USB-Serial/JTAG + 14x Touch v2 + ULP-RISC-V + RMT DMA",
    },
    "esp32c2": {
        "display": "ESP32-C2 (ESP8684)",
        "arch": "Single-core RISC-V (120 MHz)",
        "advisory": False,
        "summary": "Ultra-low-cost Wi-Fi 4 + BLE 5.0 (minimal peripherals; no USB, RMT, PCNT, SDM, TWAI)",
    },
    "esp32c3": {
        "display": "ESP32-C3",
        "arch": "Single-core RISC-V (160 MHz)",
        "advisory": False,
        "summary": "Budget Wi-Fi 4 + BLE 5.0 + USB-Serial/JTAG + RMT + SDM + TWAI (no PCNT/ULP/USB-OTG)",
    },
    "esp32c5": {
        "display": "ESP32-C5",
        "arch": "Single-core HP RISC-V (240 MHz) + LP Core",
        "advisory": False,
        "summary": "Dual-band 2.4/5 GHz Wi-Fi 6 + BLE 5.0 + 802.15.4 + LP Core + 2x CAN FD + AnaCmpr + BitScrambler",
    },
    "esp32c6": {
        "display": "ESP32-C6",
        "arch": "Single-core HP RISC-V (160 MHz) + LP Core",
        "advisory": False,
        "summary": "2.4 GHz Wi-Fi 6 + BLE 5.3 + 802.15.4 + LP Core (LP-I2C/UART) + 2x TWAI + PARLIO + ETM",
    },
    "esp32c61": {
        "display": "ESP32-C61",
        "arch": "Single-core RISC-V (160 MHz)",
        "advisory": False,
        "summary": "Value Wi-Fi 6 + BLE 5.0 + SiP PSRAM + USB-Serial/JTAG + AnaCmpr + ETM (no 802.15.4/RMT/PCNT/SDM/TWAI)",
    },
    "esp32h2": {
        "display": "ESP32-H2",
        "arch": "Single-core RISC-V (96 MHz)",
        "advisory": False,
        "summary": "No Wi-Fi; BLE 5.0 + 802.15.4 + USB-Serial/JTAG + AnaCmpr + RMT + PCNT + SDM + TWAI + ETM",
    },
    "esp32h4": {
        "display": "ESP32-H4",
        "arch": "Dual-core ULP RISC-V",
        "advisory": False,
        "summary": "No Wi-Fi; BLE 5.4/6.0 LE Audio + 802.15.4 + USB-OTG FS + 15x Touch v3 + CAN FD + AnaCmpr",
    },
    "esp32p4": {
        "display": "ESP32-P4",
        "arch": "Dual-core HP RISC-V (360-400 MHz) + LP Core",
        "advisory": False,
        "summary": "No onboard wireless; USB 2.0 HS+FS OTG + 14x Touch v3 + LP Core (I2C/UART/SPI/ADC) + 100M EMAC + 3x TWAI + AnaCmpr",
    },
    "esp32s31": {
        "display": "ESP32-S31",
        "arch": "Dual-core HP RISC-V (320 MHz) + LP Core",
        "advisory": True,
        "summary": "Next-gen Wi-Fi 6 + BLE 5.4 + BT Classic + 802.15.4 + USB 2.0 HS OTG + 14x Touch v3 + 2x DAC + 2x CAN FD + GbE EMAC",
    },
}

# Verified directly from espressif/esp-idf components/soc/<chip>/include/soc/soc_caps.h
FEATURES: Dict[str, Dict[str, Any]] = {
    "wifi_softap": {
        "name": "Wi-Fi SoftAP / Standalone Hotspot",
        "category": "wireless",
        "chips": {
            "esp32": "2.4 GHz Wi-Fi 4 SoftAP",
            "esp32s2": "2.4 GHz Wi-Fi 4 SoftAP",
            "esp32s3": "2.4 GHz Wi-Fi 4 SoftAP",
            "esp32c2": "2.4 GHz Wi-Fi 4 SoftAP (max 4 stations)",
            "esp32c3": "2.4 GHz Wi-Fi 4 SoftAP",
            "esp32c5": "2.4 GHz or non-DFS 5 GHz Wi-Fi 6 SoftAP",
            "esp32c6": "2.4 GHz Wi-Fi 6 SoftAP (11ax at 20 MHz)",
            "esp32c61": "2.4 GHz Wi-Fi 6 SoftAP",
            "esp32s31": "2.4 GHz Wi-Fi 6 SoftAP",
        },
        "idf_api": "esp_wifi.h (WIFI_MODE_AP / WIFI_MODE_APSTA), esp_http_server.h",
        "idf_requires": ["esp_wifi", "esp_http_server", "esp_netif", "nvs_flash"],
        "arduino_api": "WiFi.softAP(), WebServer.h",
        "caveats": [
            "Use WIFI_AUTH_WPA2_PSK + WIFI_CIPHER_TYPE_CCMP (avoid WPA_WPA2_PSK TKIP warning on iOS).",
            "No modem power save in SoftAP mode (~70-120 mA continuous).",
            "ESP32-P4 has no onboard Wi-Fi; pair with ESP32-C6/C5 over esp-hosted-mcu.",
        ],
    },
    "captive_portal": {
        "name": "Wi-Fi Captive Portal (RFC 8910 Option 114 + DNS)",
        "category": "wireless",
        "chips": {
            "esp32": "Supported over 2.4 GHz SoftAP",
            "esp32s2": "Supported over 2.4 GHz SoftAP",
            "esp32s3": "Supported over 2.4 GHz SoftAP",
            "esp32c2": "Supported over 2.4 GHz SoftAP (watch RAM budget)",
            "esp32c3": "Supported over 2.4 GHz SoftAP",
            "esp32c5": "Supported over 2.4/5 GHz SoftAP",
            "esp32c6": "Supported over 2.4 GHz SoftAP",
            "esp32c61": "Supported over 2.4 GHz SoftAP",
            "esp32s31": "Supported over 2.4 GHz SoftAP",
        },
        "idf_api": "esp_netif_dhcps_option(..., ESP_NETIF_CAPTIVEPORTAL_URI, ...) (RFC 8910 Option 114) + esp_http_server + DNS wildcard (IDF example wraps this in Kconfig CONFIG_ESP_ENABLE_DHCP_CAPTIVEPORTAL)",
        "idf_requires": ["esp_wifi", "esp_http_server", "esp_netif", "lwip"],
        "arduino_api": "WiFi.softAP() + DNSServer.h + WebServer.h",
        "caveats": [
            "Enable DHCP Option 114 (RFC 8910) alongside DNS wildcard + HTTP 302 so modern iOS/Android open the portal without HTTPS errors.",
            "Cannot intercept HTTPS/HSTS URLs without triggering browser certificate warnings.",
        ],
    },
    "wifi_5ghz": {
        "name": "5 GHz Wi-Fi 6 Dual-Band Radio",
        "category": "wireless",
        "chips": {
            "esp32c5": "2.4 GHz & 5 GHz Wi-Fi 6 (20 MHz 11ax; one band active at a time)",
        },
        "idf_api": "esp_wifi_set_band_mode(WIFI_BAND_MODE_AUTO / _5G_ONLY)",
        "idf_requires": ["esp_wifi"],
        "arduino_api": "WiFi.h (Arduino-ESP32 v3.3.x on ESP32-C5)",
        "caveats": [
            "Do not host a 5 GHz SoftAP on DFS channels (no radar detection on chip).",
            "Requires a dual-band 2.4/5 GHz antenna.",
        ],
    },
    "esp_now": {
        "name": "ESP-NOW Peer-to-Peer Wireless (v1.0 250B / v2.0 1470B)",
        "category": "wireless",
        "chips": {
            "esp32": "2.4 GHz ESP-NOW (v1.0/v2.0 in IDF >= 5.4, WIFI_PROTOCOL_LR)",
            "esp32s2": "2.4 GHz ESP-NOW (v1.0/v2.0, LR)",
            "esp32s3": "2.4 GHz ESP-NOW (v1.0/v2.0, LR)",
            "esp32c2": "2.4 GHz ESP-NOW (encrypted peers default 2, max 4)",
            "esp32c3": "2.4 GHz ESP-NOW (v1.0/v2.0, LR)",
            "esp32c5": "2.4 GHz & 5 GHz ESP-NOW (v1.0/v2.0)",
            "esp32c6": "2.4 GHz ESP-NOW (v1.0/v2.0, LR)",
            "esp32c61": "2.4 GHz ESP-NOW (v1.0/v2.0)",
            "esp32s31": "2.4 GHz ESP-NOW (v1.0/v2.0)",
        },
        "idf_api": "esp_now.h (esp_now_set_peer_rate_config in v5.2+/v6.0), espressif/esp-now component",
        "idf_requires": ["esp_wifi"],
        "arduino_api": "ESP32_NOW.h (ESP_NOW singleton + ESP_NOW_Peer subclass in Arduino-ESP32 v3.x)",
        "caveats": [
            "v2.0 supports up to 1470 B (IDF >= 5.4); cap at 250 B when interoperating with v1.0 peers.",
            "esp_wifi_config_espnow_rate() is removed in IDF v6.0; call esp_now_set_peer_rate_config() after esp_now_add_peer().",
            "Concurrent Wi-Fi STA + ESP-NOW locks all peers to the AP channel.",
        ],
    },
    "wifi_promiscuous": {
        "name": "Wi-Fi Promiscuous Mode & Raw 802.11 TX",
        "category": "wireless",
        "chips": {
            "esp32": "2.4 GHz promiscuous RX + esp_wifi_80211_tx()",
            "esp32s2": "2.4 GHz promiscuous RX + esp_wifi_80211_tx()",
            "esp32s3": "2.4 GHz promiscuous RX + esp_wifi_80211_tx()",
            "esp32c2": "2.4 GHz promiscuous RX + esp_wifi_80211_tx()",
            "esp32c3": "2.4 GHz promiscuous RX + esp_wifi_80211_tx()",
            "esp32c5": "2.4 & 5 GHz (11ac/11ax 20 MHz) promiscuous RX; works alongside STA",
            "esp32c6": "2.4 GHz promiscuous RX + esp_wifi_80211_tx()",
            "esp32c61": "2.4 GHz promiscuous RX + esp_wifi_80211_tx()",
            "esp32s31": "2.4 GHz promiscuous RX + esp_wifi_80211_tx()",
        },
        "idf_api": "esp_wifi_set_promiscuous_rx_cb(), esp_wifi_set_promiscuous(true), esp_wifi_80211_tx()",
        "idf_requires": ["esp_wifi"],
        "arduino_api": "esp_wifi.h (called directly under Arduino-ESP32 v3.x)",
        "caveats": [
            "Authorized diagnostics and RF analysis only; encrypted WPA2/WPA3 payloads stay unreadable without handshake/PMK.",
            "Keep RX callback minimal (copy metadata to a FreeRTOS queue; never block or log heavily inside it).",
        ],
    },
    "wifi_csi": {
        "name": "Wi-Fi CSI (Channel State Information Motion/Presence Sensing)",
        "category": "wireless",
        "chips": {
            "esp32": "2.4 GHz CSI (SOC_WIFI_CSI_SUPPORT)",
            "esp32s2": "2.4 GHz CSI",
            "esp32s3": "2.4 GHz CSI",
            "esp32c3": "2.4 GHz CSI",
            "esp32c5": "2.4 & 5 GHz CSI",
            "esp32c6": "2.4 GHz CSI (Wi-Fi 6)",
            "esp32c61": "2.4 GHz CSI (Wi-Fi 6)",
            "esp32s31": "2.4 GHz CSI (Wi-Fi 6)",
        },
        "idf_api": "CONFIG_ESP_WIFI_CSI_ENABLED=y, esp_wifi_set_csi_rx_cb(), espressif/esp-csi",
        "idf_requires": ["esp_wifi"],
        "arduino_api": "esp_wifi.h CSI APIs (ESP-IDF / espressif/esp-csi recommended)",
        "caveats": [
            "Not supported on ESP32-C2 (SOC_WIFI_CSI_SUPPORT absent).",
            "Copy wifi_csi_info_t buffer inside the callback before returning (freed immediately on return).",
        ],
    },
    "wifi_ftm": {
        "name": "Wi-Fi FTM (IEEE 802.11mc RTT Distance Ranging)",
        "category": "wireless",
        "chips": {
            "esp32s2": "FTM Initiator & Responder",
            "esp32s3": "FTM Initiator & Responder",
            "esp32c2": "FTM supported",
            "esp32c3": "FTM Initiator & Responder",
            "esp32c5": "FTM (2.4 / 5 GHz)",
            "esp32c6": "FTM Initiator & Responder",
            "esp32c61": "FTM supported",
            "esp32s31": "FTM supported",
        },
        "idf_api": "esp_wifi_ftm_initiate_session(), wifi_ftm_initiator_cfg_t, WIFI_EVENT_FTM_REPORT",
        "idf_requires": ["esp_wifi"],
        "arduino_api": "WiFi.initiateFTM() / esp_wifi.h",
        "caveats": [
            "Not supported on original ESP32.",
            "Typical raw accuracy is ~1-2 m line-of-sight; check chip errata for initiator limits.",
        ],
    },
    "ble_hid": {
        "name": "Bluetooth LE HID (HOGP Keyboard/Mouse/Gamepad)",
        "category": "wireless",
        "chips": {
            "esp32": "BLE 4.2 HOGP (Bluedroid or NimBLE)",
            "esp32s3": "BLE 5.0 HOGP (NimBLE recommended)",
            "esp32c2": "BLE 5.0 HOGP (NimBLE required for RAM)",
            "esp32c3": "BLE 5.0 HOGP (NimBLE recommended)",
            "esp32c5": "BLE 5.0 HOGP (NimBLE recommended)",
            "esp32c6": "BLE 5.3 HOGP (NimBLE recommended)",
            "esp32c61": "BLE 5.0 HOGP (NimBLE recommended)",
            "esp32h2": "BLE 5.0 HOGP (NimBLE recommended)",
            "esp32h4": "BLE 5.4/6.0 HOGP (ultra-low-power)",
            "esp32s31": "BLE 5.4 HOGP",
        },
        "idf_api": "esp_hid component (esp_hidd_dev_init with ESP_HID_TRANSPORT_BLE) + NimBLE host",
        "idf_requires": ["bt", "esp_hid", "nvs_flash"],
        "arduino_api": "NimBLE-Arduino v2.x (NimBLEHIDDevice)",
        "caveats": [
            "ESP32-S2 and ESP32-P4 have NO Bluetooth hardware.",
            "Modern iOS/macOS/Windows/Android require Secure Connections + bonding; wait for encryption complete before sending reports.",
        ],
    },
    "bt_classic_hid": {
        "name": "Bluetooth Classic HID (BR/EDR Keyboard/Mouse/Gamepad)",
        "category": "wireless",
        "chips": {
            "esp32": "BR/EDR HID via Bluedroid (esp_hid / esp_hidd_api.h)",
            "esp32s31": "BR/EDR + BLE 5.4 dual-mode HID",
        },
        "idf_api": "esp_hid component (ESP_HID_TRANSPORT_BT) / esp_hidd_api.h (Bluedroid required)",
        "idf_requires": ["bt", "esp_hid", "nvs_flash"],
        "arduino_api": "ESP-IDF Bluedroid component (prefer BLE HOGP on newer chips)",
        "caveats": [
            "ESP32-S3, C3, C5, C6, C61, H2, H4 are BLE-only and DO NOT support Bluetooth Classic.",
        ],
    },
    "ieee802154": {
        "name": "IEEE 802.15.4 (Thread / Zigbee / Matter)",
        "category": "wireless",
        "chips": {
            "esp32c5": "802.15.4 + Dual-band Wi-Fi 6 + BLE 5.0",
            "esp32c6": "802.15.4 + 2.4 GHz Wi-Fi 6 + BLE 5.3",
            "esp32h2": "802.15.4 + BLE 5.0 (no Wi-Fi)",
            "esp32h4": "802.15.4 + BLE 5.4/6.0 LE Audio (no Wi-Fi)",
            "esp32s31": "802.15.4 + Wi-Fi 6 + BLE 5.4 + BT Classic",
        },
        "idf_api": "esp-zigbee-sdk, openthread, espressif/esp-matter",
        "idf_requires": ["ieee802154", "openthread"],
        "arduino_api": "Zigbee.h, OpenThread.h (built into Arduino-ESP32 v3.x)",
        "caveats": [
            "ESP32-C61 omits 802.15.4; choose C6, C5, H2, or H4 for Thread/Zigbee.",
        ],
    },
    "usb_host": {
        "name": "Native USB-OTG Host (Keyboards, Mice, Flash Drives, CDC, UVC)",
        "category": "usb",
        "chips": {
            "esp32s2": "Full-Speed 12 Mbps OTG (GPIO19 D-, GPIO20 D+; 8 host channels)",
            "esp32s3": "Full-Speed 12 Mbps OTG (GPIO19 D-, GPIO20 D+ shared with USJ; 8 host channels)",
            "esp32h4": "Full-Speed 12 Mbps OTG (GPIO21 D-, GPIO22 D+; separate from USJ on GPIO13/14)",
            "esp32p4": "2x OTG: USB 2.0 High-Speed 480 Mbps (dedicated pads, 16 ch) + FS (GPIO26/27, 8 ch)",
            "esp32s31": "USB 2.0 High-Speed 480 Mbps OTG (dedicated HS pads; separate USJ on GPIO33/34)",
        },
        "idf_api": "usb/usb_host.h (usb_host_install; IDF v6.0+: idf.py add-dependency 'espressif/usb') + espressif/usb_host_hid, usb_host_msc, usb_host_cdc_acm, usb_host_uvc",
        "idf_requires": ["usb (IDF v6.0+: espressif/usb)"],
        "arduino_api": "usb/usb_host.h (direct IDF call in Arduino v3.x) or EspUsbHost",
        "caveats": [
            "REQUIRES external 5V VBUS supply/boost + current-limit load switch (~500 mA) + bulk cap.",
            "In ESP-IDF v6.0+, the core usb component moved to the Component Registry: run idf.py add-dependency 'espressif/usb'.",
            "C3, C5, C6, C61, H2 only have USB-Serial/JTAG and CANNOT act as USB Host.",
            "On ESP32-S3, enabling OTG disables USB-Serial/JTAG auto-reset flashing (hold BOOT to flash).",
        ],
    },
    "usb_device": {
        "name": "Native USB-OTG Device (HID Keyboard/Mouse/Gamepad, MSC, MIDI, CDC)",
        "category": "usb",
        "chips": {
            "esp32s2": "Full-Speed OTG Device (GPIO19 D-, GPIO20 D+)",
            "esp32s3": "Full-Speed OTG Device (GPIO19 D-, GPIO20 D+ shared with USJ)",
            "esp32h4": "Full-Speed OTG Device (GPIO21 D-, GPIO22 D+)",
            "esp32p4": "USB 2.0 HS (dedicated pads) + FS (GPIO26/27) OTG Device",
            "esp32s31": "USB 2.0 HS OTG Device (dedicated pads)",
        },
        "idf_api": "espressif/esp_tinyusb (tinyusb_driver_install, HID/MSC/CDC/MIDI/UAC)",
        "idf_requires": ["esp_tinyusb"],
        "arduino_api": "USB.h + USBHIDKeyboard, USBHIDMouse, USBHIDGamepad, USBMSC, USBMIDI (USB Mode = TinyUSB)",
        "caveats": [
            "C3, C5, C6, C61, H2 have fixed USB-Serial/JTAG descriptors and CANNOT emulate USB HID/MSC/MIDI.",
            "Self-powered devices must sense VBUS on a GPIO to detect cable unplug.",
        ],
    },
    "usb_serial_jtag": {
        "name": "Built-In USB-Serial/JTAG (No CP2102/CH340 or External JTAG Probe)",
        "category": "usb",
        "chips": {
            "esp32s3": "GPIO19 D-, GPIO20 D+ (shared PHY with OTG)",
            "esp32c3": "GPIO18 D-, GPIO19 D+",
            "esp32c5": "GPIO13 D-, GPIO14 D+",
            "esp32c6": "GPIO12 D-, GPIO13 D+",
            "esp32c61": "GPIO12 D-, GPIO13 D+",
            "esp32h2": "GPIO26 D-, GPIO27 D+",
            "esp32h4": "GPIO13 D-, GPIO14 D+",
            "esp32p4": "GPIO24 D-, GPIO25 D+",
            "esp32s31": "GPIO33 D-, GPIO34 D+",
        },
        "idf_api": "driver/usb_serial_jtag.h (CONFIG_ESP_CONSOLE_USB_SERIAL_JTAG)",
        "idf_requires": ["esp_driver_usb_serial_jtag"],
        "arduino_api": "HWCDC / Serial (USB CDC On Boot enabled)",
        "caveats": [
            "Not present on original ESP32, ESP32-S2, or ESP32-C2.",
            "Always expose the BOOT strapping button in case firmware repurposes the USB D-/D+ GPIOs.",
        ],
    },
    "touch": {
        "name": "Capacitive Touch Sensing (v1 / v2 / v3)",
        "category": "sensing",
        "chips": {
            "esp32": "v1: 10 ch (GPIO4, 0, 2, 15, 13, 12, 14, 27, 33, 32); raw value DECREASES on touch",
            "esp32s2": "v2: 14 ch (GPIO1-14); waterproof + proximity (3 ch) + denoise; raw value INCREASES",
            "esp32s3": "v2: 14 ch (GPIO1-14); waterproof + proximity (3 ch) + denoise; raw value INCREASES",
            "esp32h4": "v3: 15 ch (GPIO0-3, GPIO29-39); 3-freq hopping + waterproof + proximity (3 ch)",
            "esp32p4": "v3: 14 ch (GPIO2-15, T0 internal); 3-freq hopping + waterproof + 3V EMS immunity",
            "esp32s31": "v3: 14 ch (GPIO6-19); 3-freq hopping + waterproof + proximity (3 ch)",
        },
        "idf_api": "driver/touch_sens.h (unified v1/v2/v3 driver in IDF v5.5+/v6.0 for ESP32, S2, S3, H4, P4, S31)",
        "idf_requires": ["esp_driver_touch_sens"],
        "arduino_api": "touchRead(), touchAttachInterrupt(), esp_sleep_enable_touchpad_wakeup()",
        "caveats": [
            "Touch pins are fixed in silicon (never GPIO-matrix routable).",
            "C2, C3, C5, C6, C61, H2 have NO capacitive touch hardware.",
            "Never ground a touch pad; add 470R-1k series ESD resistor and recalibrate for overlays.",
        ],
    },
    "ulp_or_lp_core": {
        "name": "ULP Coprocessor or LP RISC-V Core (Deep-Sleep Sensor Polling)",
        "category": "low_power",
        "chips": {
            "esp32": "ULP FSM (assembly/macros; RTC GPIO, ADC, Touch)",
            "esp32s2": "ULP FSM + ULP-RISC-V (C; RTC GPIO, ADC, Touch, RTC I2C)",
            "esp32s3": "ULP FSM + ULP-RISC-V (C; RTC GPIO, ADC, Touch, RTC I2C)",
            "esp32c5": "LP RISC-V Core (C; LP-GPIO, LP-I2C, LP-UART, ETM; runs during active & sleep)",
            "esp32c6": "LP RISC-V Core (C; LP-GPIO, LP-I2C, LP-UART, ETM; runs during active & sleep)",
            "esp32p4": "LP RISC-V Core (C; LP-GPIO, LP-I2C, LP-UART, LP-SPI, LP-ADC, ETM; runs during active & sleep)",
            "esp32s31": "LP RISC-V Core (C; LP-GPIO, LP-I2C, LP-UART, LP-SPI, ETM; runs during active & sleep)",
        },
        "idf_api": "ulp_lp_core.h (C5/C6/P4/S31), ulp_riscv.h (S2/S3), ulp_fsm_common.h (ESP32)",
        "idf_requires": ["ulp"],
        "arduino_api": "ESP-IDF ULP/LP Core component (not exposed as native Arduino sketch)",
        "caveats": [
            "C2, C3, C61, H2, H4 have no ULP/LP coprocessor (use deep-sleep timer/GPIO wake instead).",
        ],
    },
    "lp_core": {
        "name": "LP RISC-V Core (Hardware LP-I2C / LP-UART + Concurrent Active Execution)",
        "category": "low_power",
        "chips": {
            "esp32c5": "LP Core + LP-I2C + LP-UART + ETM",
            "esp32c6": "LP Core + LP-I2C + LP-UART + ETM",
            "esp32p4": "LP Core + LP-I2C + LP-UART + LP-SPI + LP-ADC + ETM",
            "esp32s31": "LP Core + LP-I2C + LP-UART + LP-SPI + ETM",
        },
        "idf_api": "ulp_lp_core.h (ulp_lp_core_load_binary, ulp_lp_core_run, ulp_lp_core_wakeup_main_processor)",
        "idf_requires": ["ulp"],
        "arduino_api": "ESP-IDF ulp_lp_core component",
        "caveats": [
            "Unlike ULP-RISC-V on S2/S3, the LP Core can run concurrently while the HP CPU is awake.",
        ],
    },
    "gpio_matrix": {
        "name": "GPIO Matrix Flexible Signal Routing & Internal Loopback",
        "category": "routing",
        "chips": {c: "Full digital crossbar + hardware inversion via esp_rom_gpio_connect_*" for c in ALL_CHIPS},
        "idf_api": "driver/gpio.h, esp_rom_gpio.h (esp_rom_gpio_connect_out_signal / _in_signal)",
        "idf_requires": ["esp_driver_gpio"],
        "arduino_api": "Wire.begin(sda, scl), SPI.begin(sclk, miso, mosi, ss), Serial1.begin(..., rx, tx)",
        "caveats": [
            "Adds ~25 ns delay: SPI master caps at 40 MHz (26 MHz full-duplex) via matrix vs 80 MHz via direct IO_MUX.",
            "Analog/PHY signals (ADC, DAC, Touch, USB D-/D+, MIPI) are fixed and cannot use the matrix.",
        ],
    },
    "dedicated_gpio": {
        "name": "Dedicated GPIO (Single-Cycle CPU Bit-Banging)",
        "category": "routing",
        "chips": {c: "CPU-direct single-cycle parallel GPIO bundle" for c in ALL_CHIPS if c != "esp32"},
        "idf_api": "driver/dedic_gpio.h",
        "idf_requires": ["esp_driver_gpio"],
        "arduino_api": "driver/dedic_gpio.h (IDF header available in Arduino-ESP32 v3.x)",
        "caveats": ["Not available on original ESP32."],
    },
    "etm": {
        "name": "ETM (Event Task Matrix — Zero-CPU Hardware Triggers)",
        "category": "routing",
        "chips": {
            "esp32c5": "ETM with GPIO, GPTimer, LEDC, MCPWM, AnaCmpr, LP Core",
            "esp32c6": "ETM with GPIO, GPTimer, LEDC, MCPWM, LP Core",
            "esp32c61": "ETM with GPIO, GPTimer, LEDC, AnaCmpr",
            "esp32h2": "ETM with GPIO, GPTimer, LEDC, MCPWM",
            "esp32h4": "ETM with GPIO, GPTimer, LEDC, MCPWM, AnaCmpr",
            "esp32p4": "ETM with GPIO, GPTimer, LEDC, MCPWM, AnaCmpr, LP Core",
            "esp32s31": "ETM with GPIO, GPTimer, LEDC, MCPWM, AnaCmpr, LP Core",
        },
        "idf_api": "esp_etm.h (core ETM) + per-peripheral headers (e.g. driver/gpio_etm.h, driver/gptimer_etm.h)",
        "idf_requires": ["esp_hw_support"],
        "arduino_api": "ESP-IDF esp_etm.h (esp_hw_support)",
        "caveats": ["Not available on ESP32, S2, S3, C2, or C3."],
    },
    "rmt": {
        "name": "RMT (WS2812 LEDs, IR TX/RX, 1-Wire, DShot, DMX512)",
        "category": "peripherals",
        "chips": {
            "esp32": "RMT (64 words/ch, no DMA)",
            "esp32s2": "RMT (64 words/ch, no DMA)",
            "esp32s3": "RMT with DMA (48 words/ch, flags.with_dma)",
            "esp32c3": "RMT (48 words/ch, no DMA)",
            "esp32c5": "RMT (48 words/ch, no DMA)",
            "esp32c6": "RMT (48 words/ch, no DMA)",
            "esp32h2": "RMT (48 words/ch, no DMA)",
            "esp32h4": "RMT (48 words/ch, no DMA)",
            "esp32p4": "RMT with DMA (48 words/ch, flags.with_dma)",
            "esp32s31": "RMT with DMA (48 words/ch, flags.with_dma)",
        },
        "idf_api": "driver/rmt_tx.h, driver/rmt_rx.h, espressif/led_strip, espressif/onewire_bus",
        "idf_requires": ["esp_driver_rmt"],
        "arduino_api": "rmtInit() / rmtWrite() (v3.x) or FastLED / Adafruit_NeoPixel",
        "caveats": [
            "Absent on ESP32-C2 and ESP32-C61.",
            "Legacy driver/rmt.h removed in IDF v6.0; use driver/rmt_tx.h and driver/rmt_rx.h.",
        ],
    },
    "pcnt": {
        "name": "PCNT (Hardware Pulse Counter & Quadrature Encoder)",
        "category": "peripherals",
        "chips": {
            "esp32": "PCNT hardware quadrature + glitch filter",
            "esp32s2": "PCNT hardware quadrature + glitch filter",
            "esp32s3": "PCNT hardware quadrature + glitch filter",
            "esp32c5": "PCNT hardware quadrature + glitch filter",
            "esp32c6": "PCNT hardware quadrature + glitch filter",
            "esp32h2": "PCNT hardware quadrature + glitch filter",
            "esp32h4": "PCNT hardware quadrature + glitch filter",
            "esp32p4": "PCNT hardware quadrature + glitch filter",
            "esp32s31": "PCNT hardware quadrature + glitch filter",
        },
        "idf_api": "driver/pulse_cnt.h (pcnt_new_unit, pcnt_unit_set_glitch_filter)",
        "idf_requires": ["esp_driver_pcnt"],
        "arduino_api": "driver/pulse_cnt.h or ESP32Encoder",
        "caveats": [
            "Absent on ESP32-C2, ESP32-C3, and ESP32-C61 (use espressif/knob software decoder on C3).",
            "Legacy driver/pcnt.h removed in IDF v6.0; use driver/pulse_cnt.h.",
        ],
    },
    "dac": {
        "name": "Built-In 8-bit DAC (+ Hardware Cosine Generator)",
        "category": "peripherals",
        "chips": {
            "esp32": "2x 8-bit DAC on GPIO25 (DAC1) & GPIO26 (DAC2) + cosine wave generator",
            "esp32s2": "2x 8-bit DAC on GPIO17 (DAC1) & GPIO18 (DAC2) + cosine wave generator",
            "esp32s31": "2x 8-bit DAC + cosine wave generator",
        },
        "idf_api": "driver/dac_oneshot.h, driver/dac_cosine.h, driver/dac_continuous.h",
        "idf_requires": ["esp_driver_dac"],
        "arduino_api": "dacWrite(pin, val)",
        "caveats": [
            "Absent on S3, C2, C3, C5, C6, C61, H2, H4, P4 — use Sigma-Delta (sdm) + RC filter or I2S DAC instead.",
            "Legacy driver/dac.h removed in IDF v6.0.",
        ],
    },
    "sdm": {
        "name": "Sigma-Delta Modulator (GPIO-Routable DAC with External RC Filter)",
        "category": "peripherals",
        "chips": {
            c: "Hardware SDM routable to any output GPIO (pair with external RC low-pass filter)"
            for c in ALL_CHIPS
            if c not in ("esp32c2", "esp32c61")
        },
        "idf_api": "driver/sdm.h (sdm_new_channel, sdm_channel_set_pulse_density)",
        "idf_requires": ["esp_driver_sdm"],
        "arduino_api": "sigmaDeltaAttach() / sigmaDeltaWrite() (Arduino-ESP32 v3.x)",
        "caveats": [
            "Absent on ESP32-C2 and ESP32-C61.",
            "Requires a passive RC low-pass filter (e.g., 1 kOhm + 100 nF) to convert pulse density to smooth analog voltage.",
        ],
    },
    "temp_sensor": {
        "name": "Internal Silicon Temperature Sensor",
        "category": "sensing",
        "chips": {
            c: "Built-in die temperature sensor (driver/temperature_sensor.h)"
            for c in ALL_CHIPS
            if c != "esp32"
        },
        "idf_api": "driver/temperature_sensor.h (temperature_sensor_install)",
        "idf_requires": ["esp_driver_tsens"],
        "arduino_api": "temperatureRead()",
        "caveats": [
            "Not supported on original ESP32.",
            "Reads silicon die temperature (~5-15 C above ambient under load); pick the narrowest operating range for best accuracy.",
        ],
    },
    "ana_cmpr": {
        "name": "Built-In Analog Comparator (Internal/External Reference + ETM)",
        "category": "sensing",
        "chips": {
            "esp32c5": "Analog Comparator + ETM + auto-scan",
            "esp32c61": "Analog Comparator + ETM + auto-scan",
            "esp32h2": "Analog Comparator + auto-scan",
            "esp32h4": "Analog Comparator + ETM + ETM-scan",
            "esp32p4": "Analog Comparator + ETM + auto-scan",
            "esp32s31": "Analog Comparator + ETM + ETM-scan",
        },
        "idf_api": "driver/ana_cmpr.h (ana_cmpr_new_unit, ana_cmpr_set_internal_reference)",
        "idf_requires": ["esp_driver_ana_cmpr"],
        "arduino_api": "ESP-IDF esp_driver_ana_cmpr",
        "caveats": [
            "Absent on ESP32, S2, S3, C2, C3, and C6.",
            "Analog comparator inputs are fixed analog IO pads (not GPIO-matrix routable): C5/C61 GPIO9/8, H2 GPIO11/10, H4 GPIO0-3, P4 GPIO52/51 & 54/53, S31 GPIO37-40.",
            "Internal reference steps 0%-70% VDD in 10% increments, or compare against an external reference pad.",
        ],
    },
    "twai": {
        "name": "TWAI (Built-In CAN 2.0B Controller)",
        "category": "peripherals",
        "chips": {
            "esp32": "1x CAN 2.0B (review ESP32 TWAI errata)",
            "esp32s2": "1x CAN 2.0B",
            "esp32s3": "1x CAN 2.0B",
            "esp32c3": "1x CAN 2.0B",
            "esp32c5": "2x TWAI (CAN 2.0B + CAN FD)",
            "esp32c6": "2x CAN 2.0B",
            "esp32h2": "1x CAN 2.0B",
            "esp32h4": "1x TWAI (CAN 2.0B + CAN FD)",
            "esp32p4": "3x CAN 2.0B",
            "esp32s31": "2x TWAI (CAN 2.0B + CAN FD)",
        },
        "idf_api": "esp_twai.h / esp_twai_onchip.h (modern v5.5+/v6.0 API; legacy driver/twai.h is deprecated)",
        "idf_requires": ["esp_driver_twai"],
        "arduino_api": "esp_twai.h / ESP32-TWAI-CAN",
        "caveats": [
            "Absent on ESP32-C2 and ESP32-C61.",
            "Still requires an external 3.3V CAN bus transceiver IC (e.g., SN65HVD230 or TJA1051T/3) and 120 Ohm bus termination.",
        ],
    },
    "can_fd": {
        "name": "TWAI CAN FD (Flexible Data-Rate CAN)",
        "category": "peripherals",
        "chips": {
            "esp32c5": "2x CAN FD controllers",
            "esp32h4": "1x CAN FD controller",
            "esp32s31": "2x CAN FD controllers",
        },
        "idf_api": "esp_twai.h / esp_twai_onchip.h (FD mode; legacy driver/twai.h lacks CAN FD)",
        "idf_requires": ["esp_driver_twai"],
        "arduino_api": "ESP-IDF esp_driver_twai (esp_twai.h)",
        "caveats": [
            "Still requires a CAN FD-rated 3.3V transceiver (e.g., TCAN330 / TJA1051T/3).",
            "Other ESP32 variants need an external SPI CAN FD controller (e.g., MCP2518FD).",
        ],
    },
    "ethernet_mac": {
        "name": "Built-In Ethernet MAC (RMII / RGMII)",
        "category": "peripherals",
        "chips": {
            "esp32": "10/100 Mbps RMII MAC",
            "esp32p4": "10/100 Mbps RMII MAC + IEEE 1588v2 PTP",
            "esp32s31": "10/100/1000 Mbps Gigabit MAC + IEEE 1588v2 PTP",
        },
        "idf_api": "esp_eth.h (esp_eth_mac_new_esp32)",
        "idf_requires": ["esp_eth"],
        "arduino_api": "ETH.h",
        "caveats": [
            "Still requires an external Ethernet PHY chip (e.g., LAN8720, IP101, RTL8201, or RTL8211 for GbE).",
        ],
    },
    "parlio": {
        "name": "PARLIO (DMA Parallel IO Bus / Emulated I80 / LED Matrix)",
        "category": "peripherals",
        "chips": {
            "esp32c5": "8-bit PARLIO + BitScrambler (supports I80 LCD emulation)",
            "esp32c6": "16-bit PARLIO (no I80 LCD emulation)",
            "esp32h2": "8-bit PARLIO",
            "esp32h4": "8-bit PARLIO (supports I80 LCD emulation)",
            "esp32p4": "16-bit PARLIO + BitScrambler (supports I80 LCD emulation)",
            "esp32s31": "16-bit PARLIO + BitScrambler (supports I80 LCD emulation)",
        },
        "idf_api": "driver/parlio_tx.h, driver/parlio_rx.h",
        "idf_requires": ["esp_driver_parlio"],
        "arduino_api": "ESP-IDF esp_driver_parlio",
        "caveats": ["Absent on ESP32, S2, S3, C2, C3, and C61."],
    },
    "hw_crypto_trng": {
        "name": "Hardware Crypto Accelerators + True RNG (AES/SHA/ECC/HMAC/DS)",
        "category": "security",
        "chips": {
            "esp32": "AES, SHA, RSA, TRNG (no HMAC/DS peripheral)",
            "esp32s2": "AES, SHA, RSA, HMAC, Digital Signature (DS), TRNG",
            "esp32s3": "AES, SHA, RSA, HMAC, DS, TRNG",
            "esp32c2": "SHA, ECC, TRNG (XTS-AES flash encryption)",
            "esp32c3": "AES, SHA, RSA, HMAC, DS, TRNG",
            "esp32c5": "AES, SHA, RSA, ECC/ECDSA, HMAC, DS, KMU, TRNG",
            "esp32c6": "AES, SHA, RSA, ECC, HMAC, DS, TRNG",
            "esp32c61": "SHA, ECC/ECDSA, XTS-AES, TRNG",
            "esp32h2": "AES, SHA, RSA, ECC/ECDSA, HMAC, DS, TRNG",
            "esp32h4": "AES, SHA, ECC/ECDSA, HMAC, KMU, TRNG",
            "esp32p4": "AES, SHA, RSA, ECC/ECDSA, HMAC, DS, KMU, TRNG",
            "esp32s31": "AES, SHA, RSA, ECC/ECDSA, HMAC, DS, KMU, TRNG",
        },
        "idf_api": "psa/crypto.h (MbedTLS v4 in IDF v6.0), esp_random.h, esp_ds.h, esp_hmac.h",
        "idf_requires": ["mbedtls", "esp_hw_support"],
        "arduino_api": "esp_random(), mbedtls / WiFiClientSecure",
        "caveats": [
            "esp_random() requires Wi-Fi, BLE, or bootloader_random_enable() (SAR ADC entropy) to be true hardware random.",
        ],
    },
}

FEATURE_ALIASES: Dict[str, str] = {
    "softap": "wifi_softap",
    "ap": "wifi_softap",
    "hotspot": "wifi_softap",
    "wifi_ap": "wifi_softap",
    "captive": "captive_portal",
    "portal": "captive_portal",
    "5g": "wifi_5ghz",
    "5ghz": "wifi_5ghz",
    "dual_band": "wifi_5ghz",
    "espnow": "esp_now",
    "esp_now_v2": "esp_now",
    "promiscuous": "wifi_promiscuous",
    "sniffer": "wifi_promiscuous",
    "packet_sniffing": "wifi_promiscuous",
    "raw_80211": "wifi_promiscuous",
    "csi": "wifi_csi",
    "wifi_sensing": "wifi_csi",
    "ftm": "wifi_ftm",
    "ranging": "wifi_ftm",
    "ble": "ble_hid",
    "hogp": "ble_hid",
    "bluetooth_hid": "ble_hid",
    "bt_hid": "bt_classic_hid",
    "bt_classic": "bt_classic_hid",
    "classic_bt": "bt_classic_hid",
    "thread": "ieee802154",
    "zigbee": "ieee802154",
    "802154": "ieee802154",
    "802_15_4": "ieee802154",
    "usb_otg": "usb_host",
    "tinyusb": "usb_device",
    "usb_hid": "usb_device",
    "usb_msc": "usb_device",
    "usb_midi": "usb_device",
    "usj": "usb_serial_jtag",
    "jtag": "usb_serial_jtag",
    "capacitive_touch": "touch",
    "touch_sensor": "touch",
    "ulp": "ulp_or_lp_core",
    "ulp_riscv": "ulp_or_lp_core",
    "ulp_fsm": "ulp_or_lp_core",
    "lp": "lp_core",
    "matrix": "gpio_matrix",
    "dedic_gpio": "dedicated_gpio",
    "event_task_matrix": "etm",
    "ws2812": "rmt",
    "ir": "rmt",
    "onewire": "rmt",
    "1wire": "rmt",
    "1_wire": "rmt",
    "encoder": "pcnt",
    "quadrature": "pcnt",
    "sigma_delta": "sdm",
    "temp": "temp_sensor",
    "temperature": "temp_sensor",
    "tsens": "temp_sensor",
    "comparator": "ana_cmpr",
    "analog_comparator": "ana_cmpr",
    "can": "twai",
    "can2": "twai",
    "canfd": "can_fd",
    "eth": "ethernet_mac",
    "emac": "ethernet_mac",
    "ethernet": "ethernet_mac",
    "parallel_io": "parlio",
    "crypto": "hw_crypto_trng",
    "trng": "hw_crypto_trng",
}

REPLACEMENTS: List[Dict[str, Any]] = [
    {
        "id": "wifi_router_or_config_screen",
        "external_parts": ["external wifi shield", "dedicated router", "config lcd and buttons", "esp-01"],
        "keywords": ["router", "wifi shield", "hotspot", "config lcd", "keypad", "captive", "provisioning", "esp-01"],
        "features": ["wifi_softap", "captive_portal"],
        "summary": "Broadcast a local SoftAP with RFC 8910 DHCP Option 114 + DNS captive portal and embedded HTTP UI directly from the ESP32.",
        "remaining_hardware": "None (antenna/RF matching on module).",
    },
    {
        "id": "usb_host_shield",
        "external_parts": ["MAX3421E", "Arduino USB Host Shield", "CH375", "CH376"],
        "keywords": ["max3421", "max3421e", "usb host", "host shield", "ch375", "ch376", "keyboard host", "flash drive"],
        "features": ["usb_host"],
        "summary": "Use native USB-OTG Host (usb/usb_host.h + espressif/usb_host_hid/msc/cdc_acm/uvc) on S2, S3, H4, P4, or S31.",
        "remaining_hardware": "External 5V VBUS supply/boost + 500 mA current-limiting load switch (e.g., SY6280/TPS2051B) + 100-150 uF VBUS bulk cap.",
    },
    {
        "id": "usb_hid_bridge_mcu",
        "external_parts": ["Teensy", "Arduino Pro Micro (ATmega32U4)", "dedicated USB HID/MIDI MCU"],
        "keywords": ["teensy", "pro micro", "32u4", "atmega32u4", "usb keyboard", "usb mouse", "usb midi", "usb msc", "macropad"],
        "features": ["usb_device"],
        "summary": "Use native USB-OTG Device (espressif/esp_tinyusb or Arduino v3 USB.h USBHIDKeyboard/Mouse/Gamepad/MIDI/MSC) on S2, S3, H4, P4, or S31.",
        "remaining_hardware": "USB connector + ESD protection (and VBUS sense GPIO if self-powered).",
    },
    {
        "id": "usb_uart_and_jtag_probe",
        "external_parts": ["CP2102", "CH340", "FT232RL", "FTDI", "ESP-Prog / FT2232 JTAG probe"],
        "keywords": ["cp2102", "ch340", "ch343", "ft232", "ftdi", "usb-uart", "usb to serial", "jtag", "esp-prog"],
        "features": ["usb_serial_jtag"],
        "summary": "Wire USB D-/D+ directly to the built-in USB-Serial/JTAG controller on S3, C3, C5, C6, C61, H2, H4, P4, or S31 for flashing, logs, and OpenOCD GDB.",
        "remaining_hardware": "USB-C receptacle with two 5.1 kOhm CC pull-down resistors, ESD diodes, and an accessible BOOT button.",
    },
    {
        "id": "bluetooth_hid_module",
        "external_parts": ["RN-42", "HC-05", "HC-06", "HM-10", "Bluefruit EZ-Key"],
        "keywords": ["rn42", "rn-42", "hc05", "hc-05", "hc06", "hm10", "hm-10", "ez-key", "bluetooth hid", "wireless keyboard", "air mouse"],
        "features": ["ble_hid", "bt_classic_hid"],
        "summary": "Emulate a wireless keyboard, mouse, media remote, or gamepad natively via BLE HOGP (all BLE chips via NimBLE/esp_hid) or Classic BT HID (ESP32 and S31 only).",
        "remaining_hardware": "None (just buttons/IMU on GPIO; enable bonding/encryption in firmware).",
    },
    {
        "id": "short_range_rf_module",
        "external_parts": ["nRF24L01+", "CC1101", "433 MHz ASK/FSK module", "HC-12", "XBee (short range)"],
        "keywords": ["nrf24", "nrf24l01", "cc1101", "433mhz", "433 mhz", "hc-12", "rf module", "radio transceiver", "walkie", "peer to peer"],
        "features": ["esp_now"],
        "summary": "Use built-in ESP-NOW (v1.0 250 B, v2.0 1470 B, optional WIFI_PROTOCOL_LR long-range mode, or 5 GHz on ESP32-C5) for direct low-latency board-to-board links.",
        "remaining_hardware": "None (uses onboard Wi-Fi RF).",
    },
    {
        "id": "wifi_sniffer_or_pir_or_ranging",
        "external_parts": ["USB Wi-Fi monitor adapter", "HC-SR501 PIR sensor (experimental)", "coarse indoor ranging beacon"],
        "keywords": ["sniffer", "monitor mode", "packet capture", "pir", "hc-sr501", "motion sensor", "presence", "ranging", "distance", "csi", "ftm"],
        "features": ["wifi_promiscuous", "wifi_csi", "wifi_ftm"],
        "summary": "Use Promiscuous Mode for RF/channel diagnostics, Wi-Fi CSI (espressif/esp-csi, all Wi-Fi except C2) for presence/motion sensing, and 802.11mc FTM (all Wi-Fi except ESP32) for ~1-2 m ranging.",
        "remaining_hardware": "None (authorized networks only; CSI requires baseline calibration).",
    },
    {
        "id": "capacitive_touch_ic",
        "external_parts": ["MPR121", "TTP223", "CAP1188", "AT42QT1010", "mechanical tactile switches"],
        "keywords": ["mpr121", "ttp223", "cap1188", "at42qt", "touch ic", "capacitive", "touch button", "proximity"],
        "features": ["touch"],
        "summary": "Use native capacitive touch channels on ESP32 (v1), S2/S3 (v2 waterproof+proximity), or H4/P4/S31 (v3 frequency-hopping/EMS-hardened).",
        "remaining_hardware": "PCB copper pad + 470 Ohm-1 kOhm series ESD resistor (never ground pad).",
    },
    {
        "id": "external_wake_supervisor_mcu",
        "external_parts": ["ATtiny85", "MSP430 wake controller", "TPL5110 nano-power timer (threshold polling)"],
        "keywords": ["attiny", "attiny85", "msp430", "tpl5110", "supervisor mcu", "wake controller", "deep sleep poll", "ulp"],
        "features": ["ulp_or_lp_core", "lp_core"],
        "summary": "Poll ADC/GPIO/Touch/I2C/UART sensors during deep sleep on ULP-RISC-V (S2/S3) or the LP RISC-V Core (C5/C6/P4/S31) and wake the HP CPU only on threshold events.",
        "remaining_hardware": "None (optional 32.768 kHz crystal if tight sleep timing/BLE light sleep is needed).",
    },
    {
        "id": "glue_logic_and_inverters",
        "external_parts": ["74HC04 inverter IC", "external PCB jumpers", "simple timer/trigger glue logic"],
        "keywords": ["74hc04", "inverter", "glue logic", "jumper", "pin swap", "loopback", "etm", "hardware trigger"],
        "features": ["gpio_matrix", "etm", "dedicated_gpio"],
        "summary": "Reroute digital buses, invert signals in hardware (esp_rom_gpio_connect_*), loop peripherals internally, or wire zero-CPU event->task triggers with ETM (C5/C6/C61/H2/H4/P4/S31).",
        "remaining_hardware": "None.",
    },
    {
        "id": "led_ir_onewire_controller",
        "external_parts": ["DS2482 1-Wire bridge", "dedicated WS2812/IR encoder MCU"],
        "keywords": ["ds2482", "ws2812", "neopixel", "ir transmitter", "ir receiver", "dshot", "dmx512", "1-wire bridge"],
        "features": ["rmt"],
        "summary": "Drive WS2812/SK6812 strips, IR NEC/RC5, 1-Wire (DS18B20), DShot, and DMX512 in hardware via RMT (all chips except C2/C61; DMA on S3/P4/S31).",
        "remaining_hardware": "3.3V->5V level shifter for 5V WS2812 data; 4.7 kOhm pull-up for 1-Wire; MOSFET/IR LED for IR TX.",
    },
    {
        "id": "quadrature_counter_ic",
        "external_parts": ["LS7366R", "HCTL-2022", "external encoder counter IC"],
        "keywords": ["ls7366", "ls7366r", "hctl", "quadrature", "rotary encoder", "pulse counter", "tachometer"],
        "features": ["pcnt"],
        "summary": "Decode quadrature rotary encoders and count pulses in hardware with glitch filtering via PCNT (all chips except C2, C3, C61).",
        "remaining_hardware": "Pull-ups / RC debounce if mechanical encoder is noisy.",
    },
    {
        "id": "external_dac_ic",
        "external_parts": ["MCP4725", "MCP4921", "PCF8591 DAC"],
        "keywords": ["mcp4725", "mcp4921", "pcf8591", "dac", "analog output", "sine wave", "cosine"],
        "features": ["dac", "sdm"],
        "summary": "Use built-in 8-bit DAC (ESP32, S2, S31) or GPIO-routable Sigma-Delta Modulation (sdm, 10 of 12 chips) + a passive RC low-pass filter for low-bandwidth analog output.",
        "remaining_hardware": "1 resistor + 1 capacitor RC low-pass filter (e.g., 1 kOhm + 100 nF) for SDM; op-amp buffer if driving low impedance.",
    },
    {
        "id": "external_comparator_ic",
        "external_parts": ["LM393", "LM339", "TLV3501", "MCP6561 analog comparator"],
        "keywords": ["lm393", "lm339", "tlv3501", "mcp6561", "comparator", "zero crossing", "overcurrent"],
        "features": ["ana_cmpr"],
        "summary": "Use the built-in Analog Comparator (esp_driver_ana_cmpr) on C5, C61, H2, H4, P4, or S31, optionally linked via ETM to trip MCPWM/LEDC in hardware.",
        "remaining_hardware": "Voltage divider / input clamp if monitored signal exceeds 3.3V.",
    },
    {
        "id": "die_thermal_monitor",
        "external_parts": ["board thermal watchdog / die temp thermistor"],
        "keywords": ["thermistor", "die temp", "thermal monitor", "overheat", "temperature sensor"],
        "features": ["temp_sensor"],
        "summary": "Read silicon die temperature directly with esp_driver_tsens on any modern ESP32 SoC (all except original ESP32).",
        "remaining_hardware": "None for die thermal monitoring (use an external sensor for accurate ambient air temperature).",
    },
    {
        "id": "spi_can_controller",
        "external_parts": ["MCP2515", "MCP2518FD", "SJA1000 SPI CAN controller"],
        "keywords": ["mcp2515", "mcp2518", "mcp2518fd", "sja1000", "can controller", "can bus", "can fd"],
        "features": ["twai", "can_fd"],
        "summary": "Use built-in TWAI (CAN 2.0B on all except C2/C61; CAN FD on C5, H4, S31) to eliminate the SPI CAN controller IC.",
        "remaining_hardware": "Still requires a 3.3V CAN bus transceiver IC (SN65HVD230 or TJA1051T/3) and 120 Ohm bus termination.",
    },
    {
        "id": "spi_ethernet_controller",
        "external_parts": ["W5500", "W5100", "ENC28J60 SPI Ethernet"],
        "keywords": ["w5500", "w5100", "enc28j60", "ethernet", "lan", "rj45", "poe"],
        "features": ["ethernet_mac"],
        "summary": "Use the integrated Ethernet MAC on ESP32 (100M), ESP32-P4 (100M + PTP), or ESP32-S31 (1000M GbE + PTP).",
        "remaining_hardware": "Still requires an external RMII/RGMII PHY (LAN8720, IP101, RTL8201, RTL8211) + RJ45 magnetics.",
    },
    {
        "id": "shift_register_parallel_expander",
        "external_parts": ["74HC595 shift register chain", "external parallel bus CPLD"],
        "keywords": ["74hc595", "shift register", "led matrix", "parallel bus", "parlio", "i80 emulation"],
        "features": ["parlio"],
        "summary": "Stream 8-bit or 16-bit DMA parallel data via PARLIO (C5, C6, H2, H4, P4, S31; plus BitScrambler on C5/P4/S31).",
        "remaining_hardware": "Level shifting / line drivers as required by load.",
    },
    {
        "id": "secure_element_rng",
        "external_parts": ["ATECC608 (basic TLS/signing)", "external hardware RNG"],
        "keywords": ["atecc608", "secure element", "crypto chip", "rng", "trng", "tls key"],
        "features": ["hw_crypto_trng"],
        "summary": "Use built-in AES/SHA/ECC/HMAC/Digital Signature peripherals + eFuse key storage + hardware TRNG (esp_random).",
        "remaining_hardware": "None (unless external tamper-certified FIPS/Common-Criteria element is contractually mandated).",
    },
]


def normalize_chip(raw: str) -> str:
    """Normalize chip names like 'esp32-s3', 'ESP32_C5', or 's3' -> 'esp32s3'."""
    cleaned = raw.lower().strip().replace("-", "").replace("_", "").replace(" ", "")
    if not cleaned:
        raise ValueError(
            f"Unknown ESP32 chip '{raw}'. Supported chips ({len(ALL_CHIPS)}): {', '.join(ALL_CHIPS)}"
        )
    if cleaned in ALL_CHIPS:
        return cleaned
    if cleaned == "esp8684":
        return "esp32c2"
    prefixed = f"esp32{cleaned}"
    if prefixed in ALL_CHIPS:
        return prefixed
    raise ValueError(
        f"Unknown ESP32 chip '{raw}'. Supported chips ({len(ALL_CHIPS)}): {', '.join(ALL_CHIPS)}"
    )


def normalize_feature(raw: str) -> str:
    """Normalize feature name or alias to canonical feature ID."""
    cleaned = re.sub(r"[\s\-./]+", "_", raw.lower().strip()).strip("_")
    if cleaned in FEATURES:
        return cleaned
    if cleaned in FEATURE_ALIASES:
        return FEATURE_ALIASES[cleaned]
    compact = cleaned.replace("_", "")
    if compact in FEATURE_ALIASES:
        return FEATURE_ALIASES[compact]
    raise ValueError(
        f"Unknown feature '{raw}'. Run --list-features to see all {len(FEATURES)} canonical feature IDs."
    )


def inspect_chip(chip_raw: str, check_features_raw: Optional[List[str]] = None) -> Tuple[Dict[str, Any], int]:
    """Return full capability profile for one chip, optionally checking required features."""
    chip = normalize_chip(chip_raw)
    meta = CHIP_METADATA[chip]

    supported: Dict[str, str] = {}
    unsupported: List[str] = []
    for fid, fdata in FEATURES.items():
        if chip in fdata["chips"]:
            supported[fid] = fdata["chips"][chip]
        else:
            unsupported.append(fid)

    payload: Dict[str, Any] = {
        "mode": "chip_check" if check_features_raw else "chip_profile",
        "chip": chip,
        "display": meta["display"],
        "arch": meta["arch"],
        "advisory": meta["advisory"],
        "summary": meta["summary"],
        "supported_count": len(supported),
        "supported_features": supported,
        "unsupported_features": unsupported,
    }

    exit_code = 0
    if check_features_raw:
        checked = list(dict.fromkeys(normalize_feature(f) for f in check_features_raw))
        passed = []
        failed = []
        for fid in checked:
            if chip in FEATURES[fid]["chips"]:
                passed.append({
                    "feature": fid,
                    "detail": FEATURES[fid]["chips"][chip],
                    "idf_api": FEATURES[fid]["idf_api"],
                    "idf_requires": FEATURES[fid]["idf_requires"],
                    "arduino_api": FEATURES[fid]["arduino_api"],
                    "caveats": FEATURES[fid]["caveats"],
                })
            else:
                failed.append({
                    "feature": fid,
                    "name": FEATURES[fid]["name"],
                    "supported_on": [c for c in ALL_CHIPS if c in FEATURES[fid]["chips"]],
                    "caveats": FEATURES[fid]["caveats"],
                })

        compatible = len(failed) == 0
        alternatives = [
            c for c in ALL_CHIPS if all(c in FEATURES[fid]["chips"] for fid in checked)
        ]
        payload["checked_features"] = checked
        payload["compatible"] = compatible
        payload["passed"] = passed
        payload["failed"] = failed
        payload["alternative_chips_supporting_all"] = alternatives
        if not compatible:
            exit_code = 1
            if not alternatives:
                payload["architecture_note"] = _no_single_chip_hint(checked)
            elif all(c in ADVISORY_CHIPS for c in alternatives):
                payload["architecture_note"] = _advisory_only_hint(checked, alternatives)

    return payload, exit_code


def find_chips_requiring(features_raw: List[str]) -> Tuple[Dict[str, Any], int]:
    """Find every ESP32 chip that supports all requested features."""
    req = list(dict.fromkeys(normalize_feature(f) for f in features_raw))
    matches = []
    for chip in ALL_CHIPS:
        if all(chip in FEATURES[fid]["chips"] for fid in req):
            meta = CHIP_METADATA[chip]
            matches.append({
                "chip": chip,
                "display": meta["display"],
                "arch": meta["arch"],
                "advisory": meta["advisory"],
                "feature_details": {fid: FEATURES[fid]["chips"][chip] for fid in req},
            })

    production_matches = [m["chip"] for m in matches if not m["advisory"]]
    advisory_matches = [m["chip"] for m in matches if m["advisory"]]

    payload: Dict[str, Any] = {
        "mode": "require",
        "required_features": req,
        "match_count": len(matches),
        "production_chips": production_matches,
        "advisory_chips": advisory_matches,
        "matches": matches,
        "api_summary": {
            fid: {
                "idf_api": FEATURES[fid]["idf_api"],
                "idf_requires": FEATURES[fid]["idf_requires"],
                "arduino_api": FEATURES[fid]["arduino_api"],
                "caveats": FEATURES[fid]["caveats"],
            }
            for fid in req
        },
    }
    if not matches:
        payload["architecture_note"] = _no_single_chip_hint(req)
        return payload, 1
    if not production_matches and advisory_matches:
        payload["architecture_note"] = _advisory_only_hint(req, advisory_matches)
    return payload, 0


def _advisory_only_hint(features: List[str], advisory_chips: List[str]) -> str:
    """Explain shipping-silicon alternatives dynamically when only advisory next-gen chips match."""
    fset = set(features)
    chip_list = ", ".join(advisory_chips)
    if "bt_classic_hid" in fset:
        ble_req = (fset - {"bt_classic_hid"}) | {"ble_hid"}
        ble_shipping = [
            CHIP_METADATA[c]["display"]
            for c in ALL_CHIPS
            if c not in ADVISORY_CHIPS and all(c in FEATURES[fid]["chips"] for fid in ble_req)
        ]
        otg_feats = {"usb_host", "usb_device"} & fset
        esp32_drop_otg = bool(otg_feats) and all(
            "esp32" in FEATURES[fid]["chips"] for fid in (fset - otg_feats)
        )
        if ble_shipping or esp32_drop_otg:
            opts = []
            if ble_shipping:
                opts.append(
                    f"replace Bluetooth Classic HID with BLE HOGP (ble_hid) on {', '.join(ble_shipping)}"
                )
            if esp32_drop_otg:
                opts.append("drop USB-OTG and use original ESP32")
            return (
                f"Only advisory next-gen silicon ({chip_list}) supports this combination. "
                f"For shipping silicon today, {' or '.join(opts)}."
            )
    return (
        f"Only advisory next-gen silicon ({chip_list}) supports every requested feature simultaneously; "
        "verify final production datasheet availability or split roles across shipping silicon (e.g., ESP32-P4 + ESP32-C6/C5)."
    )


def _no_single_chip_hint(features: List[str]) -> str:
    """Provide actionable architectural guidance when no single SoC supports the combination."""
    fset = set(features)
    if "wifi_5ghz" in fset and ({"usb_host", "usb_device", "ethernet_mac", "touch"} & fset):
        return (
            "No single ESP32 SoC combines 5 GHz Wi-Fi with USB-OTG/Ethernet/Touch yet. "
            "Pair ESP32-P4 (USB 2.0 HS OTG, Touch v3, Ethernet MAC) with ESP32-C5 (5 GHz Wi-Fi 6) "
            "over SDIO/SPI using espressif/esp-hosted-mcu."
        )
    return (
        "No single ESP32 SoC supports every requested feature simultaneously. "
        "Consider ESP32-P4 + ESP32-C6/C5 via espressif/esp-hosted-mcu, or drop a conflicting requirement."
    )


def _compact_token(text: str) -> str:
    """Strip hyphens, underscores, and spaces for part-number comparison ('hc-12' == 'hc12')."""
    return re.sub(r"[\s\-_]+", "", text.lower().strip())


def _match_score(q: str, q_compact: str, target: str, exact_pts: int, partial_pts: int) -> int:
    """Score a query against a part name or keyword without short-substring false positives."""
    tl = target.lower().strip()
    tc = _compact_token(tl)
    if q == tl or (q_compact and q_compact == tc):
        return exact_pts
    # Word-boundary match for short tokens (< 4 chars) avoids matching 'lan' inside 'wlan' or 'plant'
    if len(tl) < 4:
        if re.search(rf"\b{re.escape(tl)}\b", q):
            return partial_pts
        return 0
    if len(q_compact) < 3:
        return 0
    if q_compact in tc or tc in q_compact:
        return partial_pts
    return 0


def lookup_replacement(query: str) -> Tuple[Dict[str, Any], int]:
    """Match an external part/module name to built-in ESP32 feature replacement(s)."""
    q = query.lower().strip()
    if not q:
        raise ValueError("--replaces query must be non-empty")
    q_compact = _compact_token(q)

    scored: List[Tuple[int, Dict[str, Any]]] = []
    for entry in REPLACEMENTS:
        score = 0
        if q == entry["id"] or q_compact == _compact_token(entry["id"]):
            score += 100
        for part in entry["external_parts"]:
            score += _match_score(q, q_compact, part, 90, 50)
        for kw in entry["keywords"]:
            score += _match_score(q, q_compact, kw, 80, 40)
        for fid in entry["features"]:
            if q == fid or q_compact == _compact_token(fid):
                score += 60
        if score > 0:
            enriched_features = []
            for fid in entry["features"]:
                fdata = FEATURES[fid]
                enriched_features.append({
                    "feature": fid,
                    "name": fdata["name"],
                    "compatible_chips": [c for c in ALL_CHIPS if c in fdata["chips"]],
                    "idf_api": fdata["idf_api"],
                    "idf_requires": fdata["idf_requires"],
                    "arduino_api": fdata["arduino_api"],
                    "caveats": fdata["caveats"],
                })
            scored.append((
                score,
                {
                    "id": entry["id"],
                    "external_parts": entry["external_parts"],
                    "summary": entry["summary"],
                    "remaining_hardware": entry["remaining_hardware"],
                    "builtin_replacements": enriched_features,
                },
            ))

    scored.sort(key=lambda pair: pair[0], reverse=True)
    matches = [item for _, item in scored]
    payload: Dict[str, Any] = {
        "mode": "replaces",
        "query": query,
        "match_count": len(matches),
        "matches": matches,
    }
    if not matches:
        payload["hint"] = "No replacement entry matched. Run --list-replacements to view all cataloged external parts."
        return payload, 1
    return payload, 0


def format_text(payload: Dict[str, Any]) -> str:
    """Render any command payload as readable plain text."""
    mode = payload.get("mode")
    lines: List[str] = []

    if mode in ("chip_profile", "chip_check"):
        lines.append(f"{payload['display']} ({payload['chip']}) — {payload['arch']}")
        lines.append(f"Summary: {payload['summary']}")
        if mode == "chip_check":
            status = "COMPATIBLE" if payload["compatible"] else "INCOMPATIBLE"
            lines.append(f"\nCheck Result: {status}")
            if payload["passed"]:
                lines.append("\nSupported:")
                for item in payload["passed"]:
                    lines.append(f"  [OK] {item['feature']}: {item['detail']}")
                    lines.append(f"       IDF: {item['idf_api']} (REQUIRES: {', '.join(item['idf_requires'])})")
                    lines.append(f"       Arduino: {item['arduino_api']}")
            if payload["failed"]:
                lines.append("\nUnsupported on this chip:")
                for item in payload["failed"]:
                    lines.append(f"  [NO] {item['feature']} ({item['name']})")
                    lines.append(f"       Supported on: {', '.join(item['supported_on']) or 'none'}")
                alts = payload.get("alternative_chips_supporting_all", [])
                if alts:
                    lines.append(f"\nAlternative chips supporting all requested features: {', '.join(alts)}")
                if payload.get("architecture_note"):
                    lines.append(f"\nNote: {payload['architecture_note']}")
        else:
            lines.append(f"\nSupported built-in features ({payload['supported_count']}):")
            for fid, desc in payload["supported_features"].items():
                lines.append(f"  + {fid}: {desc}")
            if payload["unsupported_features"]:
                lines.append(f"\nUnsupported ({len(payload['unsupported_features'])}): "
                             + ", ".join(payload["unsupported_features"]))

    elif mode == "require":
        lines.append("Required features: " + ", ".join(payload["required_features"]))
        if payload["matches"]:
            lines.append(f"Matching chips ({payload['match_count']}):")
            for m in payload["matches"]:
                tag = " [advisory]" if m["advisory"] else ""
                lines.append(f"  * {m['display']} ({m['chip']}){tag} — {m['arch']}")
                for fid, detail in m["feature_details"].items():
                    lines.append(f"      - {fid}: {detail}")
            if payload.get("architecture_note"):
                lines.append(f"\nNote: {payload['architecture_note']}")
        else:
            lines.append("No single ESP32 chip supports all requested features.")
            if payload.get("architecture_note"):
                lines.append(f"Suggestion: {payload['architecture_note']}")

    elif mode == "replaces":
        lines.append(f"External part replacement search: '{payload['query']}'")
        if not payload["matches"]:
            lines.append(payload.get("hint", "No match found."))
        for m in payload["matches"]:
            lines.append(f"\n[{m['id']}] Replaces: {', '.join(m['external_parts'])}")
            lines.append(f"  Solution: {m['summary']}")
            lines.append(f"  Remaining hardware: {m['remaining_hardware']}")
            for rep in m["builtin_replacements"]:
                lines.append(f"  Built-in tool: {rep['feature']} ({rep['name']})")
                lines.append(f"    Compatible chips: {', '.join(rep['compatible_chips'])}")
                lines.append(f"    ESP-IDF: {rep['idf_api']} (REQUIRES: {', '.join(rep['idf_requires'])})")
                lines.append(f"    Arduino: {rep['arduino_api']}")
                for cav in rep["caveats"]:
                    lines.append(f"    Caveat: {cav}")

    elif mode == "list_features":
        lines.append(f"Built-in ESP32 Features ({len(payload['features'])}):")
        for f in payload["features"]:
            lines.append(f"  {f['id']:18s} [{f['category']:11s}] {f['name']} ({len(f['chips'])} chips)")

    elif mode == "list_replacements":
        lines.append(f"Cataloged External Part Replacements ({len(payload['replacements'])}):")
        for r in payload["replacements"]:
            lines.append(f"  {r['id']:30s} -> {', '.join(r['features'])} (replaces: {', '.join(r['external_parts'])})")

    return "\n".join(lines)


def parse_args(argv: Optional[List[str]] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Check built-in ESP32 hardware/software tools across all 12 SoCs and map external parts to native replacements."
    )
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--chip", help="Inspect built-in features of a specific chip (e.g. esp32-s3, esp32c6, esp32p4).")
    group.add_argument("--require", nargs="+", metavar="FEATURE", help="Find chips supporting ALL listed built-in features.")
    group.add_argument("--replaces", metavar="PART", help="Look up built-in ESP32 replacements for an external part/module (e.g. nrf24l01, max3421e, mpr121).")
    group.add_argument("--list-features", action="store_true", help="List all canonical built-in feature IDs.")
    group.add_argument("--list-replacements", action="store_true", help="List all cataloged external part replacements.")

    parser.add_argument(
        "--check",
        nargs="+",
        metavar="FEATURE",
        help="With --chip: verify that the chip supports every listed feature (exits 1 if any is unsupported).",
    )
    parser.add_argument(
        "--format",
        choices=["json", "text"],
        default="json",
        help="Output format (default: json).",
    )
    return parser.parse_args(argv)


def main(argv: Optional[List[str]] = None) -> None:
    args = parse_args(argv)
    if args.check and args.chip is None:
        print("Error: --check can only be used together with --chip.", file=sys.stderr)
        sys.exit(2)

    try:
        if args.chip is not None:
            payload, code = inspect_chip(args.chip, args.check)
        elif args.require is not None:
            payload, code = find_chips_requiring(args.require)
        elif args.replaces is not None:
            payload, code = lookup_replacement(args.replaces)
        elif args.list_features:
            payload = {
                "mode": "list_features",
                "features": [
                    {
                        "id": fid,
                        "name": fdata["name"],
                        "category": fdata["category"],
                        "chips": [c for c in ALL_CHIPS if c in fdata["chips"]],
                    }
                    for fid, fdata in FEATURES.items()
                ],
                "aliases": FEATURE_ALIASES,
            }
            code = 0
        else:
            payload = {
                "mode": "list_replacements",
                "replacements": [
                    {
                        "id": r["id"],
                        "external_parts": r["external_parts"],
                        "features": r["features"],
                    }
                    for r in REPLACEMENTS
                ],
            }
            code = 0

        if args.format == "json":
            print(json.dumps(payload, indent=2))
        else:
            print(format_text(payload))
        sys.exit(code)
    except ValueError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        sys.exit(2)


if __name__ == "__main__":
    main()
