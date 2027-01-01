# ESP32 Specifics Reference

## Table of Contents

- [1. Hardware Architecture & Chip Families](#1-hardware-architecture--chip-families)
- [2. Memory Management Unit (MMU) & Heap Allocation](#2-memory-management-unit-mmu--heap-allocation)
- [3. Peripherals, Timers & Interrupts](#3-peripherals-timers--interrupts)
- [4. Strapping Pins Deep Dive](#4-strapping-pins-deep-dive)
- [5. ADC2/WiFi Conflict Explained](#5-adc2wifi-conflict-explained)
- [6. Flash and PSRAM Pin Details](#6-flash-and-psram-pin-details)
- [7. Input-Only Pins](#7-input-only-pins)
- [8. RTC Domain and Deep Sleep](#8-rtc-domain-and-deep-sleep)

---

## 1. Hardware Architecture & Chip Families

When advising on hardware selection, apply the following matrix of architectures, wireless protocols, and target use cases (12 Espressif ESP32-family SoCs):

* **ESP32 (Original):** Dual-core Xtensa LX6, 240 MHz, Wi-Fi 4, BT Classic, BLE 4.2. Best for legacy projects requiring Bluetooth Classic.
* **ESP32-S2:** Single-core Xtensa LX7, 240 MHz, Wi-Fi 4 (no Bluetooth). Best for ultra-low power and native USB OTG/HID.
* **ESP32-S3 (Performance):** Dual-core Xtensa LX7, 240 MHz, Wi-Fi 4, BLE 5.0. Features PIE Vector instructions for AI/ML, RGB/I80 LCD, and Octal PSRAM (8 MB N8R8/N16R8 reserves GPIO33–37).
* **ESP32-C2 (ESP8684):** Single-core RISC-V, 120 MHz, Wi-Fi 4, BLE 5.0. Ultra-low-cost ESP8266 replacement (14 user GPIOs on SiP).
* **ESP32-C3 (Connectivity):** Single-core RISC-V, 160 MHz, Wi-Fi 4, BLE 5.0. Standard budget IoT node.
* **ESP32-C5 (Dual-Band):** Single-core HP RISC-V 240 MHz + LP core, **Dual-band Wi-Fi 6 (2.4/5 GHz)**, BLE 5.0, Zigbee/Thread (802.15.4), CAN FD, external PSRAM.
* **ESP32-C6 (Matter/Mesh):** Single-core HP RISC-V 160 MHz + LP core, Wi-Fi 6 (2.4 GHz), BLE 5.3, Zigbee 3.0 / Thread 1.4. Next-gen Matter/mesh nodes & standard ESP32-P4 wireless co-processor.
* **ESP32-C61 (Value Wi-Fi 6 + PSRAM):** Single-core RISC-V, 160 MHz, 2.4 GHz Wi-Fi 6, BLE 5.0 (no 802.15.4), **in-package PSRAM**, SDIO 2.0 slave.
* **ESP32-H2 (802.15.4 Hub/Node):** Single-core RISC-V, 96 MHz, BLE 5.0, Zigbee/Thread (802.15.4). *Crucial Note: No Wi-Fi*.
* **ESP32-H4 (Ultra-Low-Power BLE 6.0 / 802.15.4):** Dual-core RISC-V, **BLE 5.4 / Bluetooth 6.0** (LE Audio, PAwR), Thread 1.4 / Zigbee 3.0, integrated DC-DC, up to 40 GPIOs. *Crucial Note: No Wi-Fi*.
* **ESP32-P4 (Multimedia Powerhouse):** Dual-core HP RISC-V 360–400 MHz + LP core, 768 KB SRAM, 16/32 MB in-package PSRAM, 55 GPIOs, H.264, MIPI-CSI/DSI, ISP, PPA, USB 2.0 HS OTG, Ethernet MAC, I3C. *Crucial Note: No wireless on-chip* (pair with ESP32-C6/C5 via ESP-Hosted-MCU).
* **ESP32-S31 (Next-Gen Wireless Multimedia):** Dual-core RISC-V 320 MHz, Wi-Fi 6 (2.4 GHz), BLE 5.4 (LE Audio) + **Bluetooth Classic (BR/EDR)** + 802.15.4, 8-bit DDR PSRAM (up to 250 MHz), 24-bit RGB LCD, 16-bit DVP, PPA, JPEG, USB 2.0 HS OTG, Gigabit Ethernet MAC.

---

## 2. Memory Management Unit (MMU) & Heap Allocation

Understand the complex memory hierarchy managed by the MMU:

* **DRAM (Data RAM):** Holds standard variables and the heap. Single-byte accessible (`MALLOC_CAP_8BIT`).
* **IRAM (Instruction RAM):** Strictly holds executable code operating at full CPU speed. Code handling interrupts or flash writes MUST reside here. Generic access requires 32-bit alignment (`MALLOC_CAP_32BIT`).
* **D/IRAM:** Flexible RAM usable dynamically on both data and instruction buses.
* **RTC Memory:** On the original ESP32, Slow memory holds the ULP program and `RTC_DATA_ATTR` variables across Deep Sleep; Fast memory can hold the wake stub and other `RTC_FAST_ATTR` data.
* **PSRAM (Pseudo-Static RAM):** External/integrated RAM mapped to virtual address space for heavy workloads.
* **Heap Allocation:** Use capabilities-based allocation: `heap_caps_malloc(size, MALLOC_CAP_DMA)` for hardware DMA, `MALLOC_CAP_SPIRAM` for external PSRAM, and `MALLOC_CAP_SIMD` for 16-byte aligned SIMD operations.

---

## 3. Peripherals, Timers & Interrupts

### Timers, Drivers & Watchdogs (ESP-IDF v5.5 LTS / v6.0)
* **Modern Driver Requirement (ESP-IDF v6.0):** Legacy peripheral drivers (`driver/adc.h`, `driver/timer.h`, `driver/i2s.h`, `driver/rmt.h`, `driver/pcnt.h`, `driver/mcpwm.h`, `driver/dac.h`) are removed in ESP-IDF v6.0, and legacy `driver/i2c.h` is deprecated/EOL (scheduled for removal in v7.0). Always use modern replacements (`driver/i2c_master.h`, `esp_adc/adc_oneshot.h`, `driver/gptimer.h`, `driver/i2s_std.h`, `driver/rmt_tx.h`, `driver/pulse_cnt.h`, `driver/mcpwm_prelude.h`, `driver/dac_oneshot.h`) and declare explicit `esp_driver_*` / `esp_adc` dependencies in `CMakeLists.txt`. See `references/frameworks-and-ecosystem.md`.
* **GPTimer:** Replaces legacy Timer Group (`driver/gptimer.h`). Requires `gptimer_config_t` (clock source, direction, resolution). Operations include `gptimer_start()`, `stop()`, and `set_raw_count()`.
* **Watchdog Timers:** Interrupt WDT (IWDT) monitors CPU stalls from long ISRs. Task WDT (TWDT) triggers if a task fails to yield via `vTaskDelay`.
* **Default C Library (v6.0):** ESP-IDF v6.0 switches from Newlib to **Picolibc** by default for reduced RAM/flash footprint, and upgrades cryptography to **MbedTLS v4.x + PSA Crypto API**.

### Interrupt Architecture
* **Xtensa:** Uses internal Xtensa controller (High-level assembly, Low-level C).
* **RISC-V:** Uses standard PLIC and CLIC.
* **Interrupt Matrix:** Maps physical hardware interrupts to specific CPU lines (Core 0 vs Core 1).

### Specialized Peripherals & Accelerators
* **Comm Interfaces:** I2S (digital audio/PDM), TWAI (CAN 2.0B bus; **CAN FD** on C5, H4, S31), USB-OTG (S2/S3/H4 FS, P4/S31 HS Host/Device), USB-Serial/JTAG (S3, C3, C5, C6, C61, H2, H4, P4, S31 direct OpenOCD debug).
* **Motor/Lighting:** LEDC (Hardware PWM), MCPWM (Advanced BLDC driving, dead-time), PCNT (Quadrature encoders; absent on C2/C3/C61), RMT (WS2812/IR/1-Wire; absent on C2/C61).
* **Zero-BOM Built-In Tools:** SoftAP/Captive Portal, USB Host/Device, Bluetooth HID, ESP-NOW v2.0, Promiscuous/CSI/FTM, Capacitive Touch (v1/v2/v3), GPIO Matrix/ETM/Dedicated GPIO, ULP/LP Core, SDM, Analog Comparator, and Internal Temp Sensor — see `references/builtin-tools-and-bom-savings.md` and `scripts/check_features.py`.
* **P4 / S31 / S3 Accelerators:** Hardware JPEG (P4, S31), H.264 encode (P4), ISP for MIPI cameras (P4), PPA pixel blending (P4, S31); GDMA and crypto/TRNG on all three. S3 has no hardware JPEG, H.264, ISP or PPA.

---

## 4. Strapping Pins Deep Dive

ESP32 reads the state of five GPIO pins at boot to determine operating mode. These pins are safe to use for other purposes after boot completes, but their state at reset/power-on matters.

### GPIO0 — Boot Mode Selection

| State at Boot | Result |
|---------------|--------|
| HIGH (default) | Normal execution from flash |
| LOW | Download mode (firmware upload via UART) |

**Details:**
- Has internal pull-up resistor (default HIGH)
- Safe to use after boot for any function
- Commonly used for: buttons, capacitive touch, general I/O

**Warning:** If using GPIO0 as a button input, ensure it is not held LOW during reset/power-on, or the chip will enter download mode instead of running your program.

---

### GPIO12 (MTDI) — DANGER — Flash Voltage Selection

| State at Boot | Result |
|---------------|--------|
| **LOW (required)** | 3.3V flash voltage — CORRECT for most modules |
| **HIGH** | 1.8V flash voltage — WILL FAIL TO BOOT on 3.3V flash modules |

**THIS IS THE MOST DANGEROUS STRAPPING PIN**

**Safe usage patterns:**
- Use external pull-DOWN resistor if GPIO12 must be used
- Ensure any connected device doesn't drive HIGH during boot
- Use `espefuse.py` to permanently set flash voltage (irreversible)

**Recovery from "bricked" state:**
1. Disconnect anything from GPIO12
2. Add pull-down resistor (10kΩ to GND) if needed
3. Hold GPIO0 LOW
4. Power cycle the module
5. Flash should now be accessible via esptool

---

## 5. ADC2/WiFi Conflict Explained

### The Problem
ADC2 shares internal hardware resources with the WiFi RF calibration and transmission circuits. When WiFi is active, ADC2 readings are unreliable or completely invalid.

### ADC1 Channels (Always Safe)
ADC1 has its own dedicated hardware and works regardless of WiFi state:
- **GPIO32-39** (Original ESP32)

### Variants Without This Conflict
- **ESP32-C2, C5, C6, C61, H2, H4:** Single ADC1 unit (no ADC2), always available
- **ESP32-P4:** Has ADC1 + ADC2, but no onboard wireless radio — zero RF conflict
- **ESP32-C3 Note:** `ADC1` (`GPIO0`–`4`) is always Wi-Fi safe, but `GPIO5` (`ADC2_CH0`) conflicts with Wi-Fi and is subject to Silicon Errata `[ADC-183]` (ADC2 DMA/continuous mode unsupported in ESP-IDF). Always use `GPIO0`–`4` for analog inputs on C3.

---

## 6. Flash and PSRAM Pin Details

### SPI Flash Pins (Variant-Specific) — NEVER USE
These pins are hardwired to the SPI flash chip inside the module. Using them will immediately crash the chip:
- **ESP32:** `GPIO6`–`11`
- **ESP32-S2 / ESP32-S3:** `GPIO26`–`32`
- **ESP32-C2 / ESP32-C3:** `GPIO12`–`17`
- **ESP32-C5:** `GPIO16`–`22` (`GPIO15` for external PSRAM CS)
- **ESP32-C6:** `GPIO24`–`30` (including `GPIO30` = `SPID`)
- **ESP32-C61:** `GPIO15`–`21` (plus `GPIO14` on SiP PSRAM variants)
- **ESP32-H2:** `GPIO15`–`21`
- **ESP32-H4:** SiP-dependent — verify reserved flash pins in the target module datasheet
- **ESP32-P4:** Uses dedicated package flash pads (no user GPIOs consumed)

### PSRAM Pins
- **ESP32-WROVER:** `GPIO16` and `GPIO17` are reserved for onboard PSRAM.
- **ESP32-S3 Octal PSRAM (N8R8 / N16R8):** `GPIO33` (`DQ4`), `GPIO34` (`DQ5`), `GPIO35` (`DQ6`), `GPIO36` (`DQ7`), and `GPIO37` (`DQS/DM`) are **hardwired to Octal PSRAM** — NEVER assign on R8 modules! (Quad PSRAM `R2` modules leave GPIO33–37 free.)

---

## 7. Input-Only Pins

### GPIO34, 35, 36, 39 — Hardware Limitations
These four pins CANNOT be used for digital output, I2C, SPI MOSI/SCLK, or UART TX. They have no internal pull resistors.

---

## 8. RTC Domain and Deep Sleep

### RTC GPIO Overview
Only specific GPIOs can function during deep sleep or wake the ESP32 from deep sleep.

**Deep Sleep Wake Sources:**
- EXT0: Single RTC GPIO, level-triggered
- EXT1: Multiple RTC GPIOs
- Touch pad wake (ESP32, S2, S3, H4, P4, S31)
- ULP coprocessor (FSM on ESP32/S2/S3; ULP-RISC-V on S2/S3) or LP Core (C5/C6/P4/S31 with LP-I2C/LP-UART — see `references/builtin-tools-and-bom-savings.md`)
