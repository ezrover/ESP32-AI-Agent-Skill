# Troubleshooting FAQ index

Symptom-to-fix notes distilled from [Espressif ESP-FAQ](https://docs.espressif.com/projects/esp-faq/en/latest/) ([source](https://github.com/espressif/esp-faq), Apache-2.0), snapshot 2026-12-28, commit `60bf8a8`. Text is condensed and reworded, with stale answers converted or dropped.

Load only the file that matches the symptom. Search all of them for a log line or error code: `grep -ri "<text>" references/faq/`.

| File | Load for |
|---|---|
| [build-flash-debug.md](build-flash-debug.md) | Environment setup, build and flash failures, download mode, serial monitor, panics, coredump, JTAG, OTA and firmware update |
| [system-security.md](system-security.md) | Reset reasons, watchdogs, memory, FreeRTOS, sleep and wake, logging, partitions, secure boot, flash encryption |
| [wifi.md](wifi.md) | Wi-Fi disconnect codes, scan, SoftAP, DHCP/sockets, power save, throughput, coexistence, provisioning |
| [bluetooth-mesh-802154.md](bluetooth-mesh-802154.md) | BLE, Bluetooth Classic, ESP-NOW, Wi-Fi mesh, BLE Mesh, Thread, Zigbee, Matter |
| [networking.md](networking.md) | lwIP, TLS/mbedTLS, HTTP, MQTT, WebSocket, SNTP, Ethernet |
| [peripherals.md](peripherals.md) | GPIO, ADC, DAC, I2C, I2S, SPI, UART, LEDC, MCPWM, RMT, PCNT, TWAI, touch, LCD, USB, SDIO |
| [storage-psram.md](storage-psram.md) | SPI flash, PSRAM, NVS, SPIFFS, FATFS, SD cards |
| [hardware-production.md](hardware-production.md) | Chip and board selection, schematic and RF design, ESD, production test, power measurement |
| [applications.md](applications.md) | Camera, audio, speech and AI, ESP-AT, third-party clouds |

Answers reflect Espressif's FAQ, not a run on your hardware. Confirm limits that affect safety or a board design against the chip datasheet.
