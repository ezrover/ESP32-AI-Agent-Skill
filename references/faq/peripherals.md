# ESP-FAQ: Peripherals

Symptom-to-fix notes for ADC/DAC, GPIO, I2C, I2S, UART, SPI, SDIO, LEDC, MCPWM, PCNT, RMT, timers, touch, TWAI, LCD and USB, distilled from espressif/esp-faq (2026-12-28) and adjusted to ESP-IDF v5.5/v6.0.

## Contents
- [ADC and DAC](#adc-and-dac)
- [GPIO](#gpio)
- [I2C](#i2c)
- [I2S](#i2s)
- [UART](#uart)
- [SPI](#spi)
- [SDIO and SD host](#sdio-and-sd-host)
- [LEDC](#ledc)
- [MCPWM](#mcpwm)
- [PCNT](#pcnt)
- [RMT](#rmt)
- [Timers](#timers)
- [Touch sensor](#touch-sensor)
- [TWAI](#twai)
- [LCD: choosing and tuning](#lcd-choosing-and-tuning)
- [LCD: RGB problems](#lcd-rgb-problems)
- [LCD: MIPI-DSI on ESP32-P4](#lcd-mipi-dsi-on-esp32-p4)
- [LCD: SPI/I80 panels and LVGL](#lcd-spii80-panels-and-lvgl)
- [USB device and Serial/JTAG](#usb-device-and-serialjtag)
- [USB host](#usb-host)
- [Other](#other)

## ADC and DAC
Source: https://docs.espressif.com/projects/esp-faq/en/latest/software-framework/peripherals/adc.html (DAC: `.../peripherals/dac.html`)

- ADC2 read fails with Wi-Fi running (ESP32) -> the Wi-Fi driver owns ADC2 with priority -> use ADC1, or check the return of `adc_oneshot_read()` (`ESP_ERR_TIMEOUT`) and retry. Bluetooth alone can run alongside ADC2.
- ESP32 continuous (DMA) mode: ADC1 only, ADC2 has no DMA. One unit cannot serve oneshot and continuous at once; ADC1 continuous + ADC2 oneshot is allowed (subject to the Wi-Fi rule).
- Channels of one unit are never sampled simultaneously; poll or scan them.
- Sample rate limits: ESP32 DMA up to 2 MHz theoretical (use less); ESP32-S2 DMA 611 Hz to 83333 Hz; ESP32 oneshot with Wi-Fi about 1 ksps.
- ESP32-S3 at `ADC_ATTEN_DB_12` saturates or reads nonsense near 3 V (e.g. raw 4095, calibrated ~4985 mV) -> the effective range is about 2900 mV on some chips (3100 mV nominal); above it the result is undefined -> divide the input. Range-extension method for S2/S3 (to 3300 mV, IDF v4.4.8 / v5.3.1 based): https://docs.espressif.com/projects/esp-iot-solution/en/latest/others/adc_range.html
- No external reference input; internal Vref is 1.1 V. Chip-to-chip error on ESP32 is about +/-6% before calibration. Sample-and-hold capacitance about 1 pF (ESP32).
- ESP32-S31: pin names carry `_P`/`_N`, but sampling is single-ended only.
- DAC (ESP32-S2, 3.3 V supply) tops out around 3.1-3.2 V, not at the rail.

## GPIO
Source: https://docs.espressif.com/projects/esp-faq/en/latest/software-framework/peripherals/gpio.html

- ESP32-WROOM-32E/UE with embedded QSPI PSRAM: GPIO16 is taken by the PSRAM.
- ESP32-WROVER: GPIO12 is pulled up on the module, so avoid it for touch.
- ESP32 GPIO36/39 see a ~80 ns low glitch when SARADC1/2, AMP or HALL power up -> ignore or debounce them around that event.
- ESP32 edge interrupts misfiring with several edge-triggered pins -> silicon erratum; check the ESP32 errata sheet.
- `gpio_install_isr_service()` returns `ESP_ERR_NOT_FOUND` -> no free CPU interrupt -> release interrupts held by other drivers.
- Buttons in light sleep: a non-RTC GPIO cannot use edge interrupt and level wake at once; the `espressif/button` component handles this.
- RTC GPIO input level: `rtc_gpio_get_level()`.
- C3/S3 USB pins: the USB pull-up can keep D+ high despite an internal pull-down (C3 GPIO19, fixed in the GPIO driver since v4.4.3).
- ESP32-C6 GPIO20 powers up on its SDIO function -> select the GPIO function (`gpio_reset_pin()` / `gpio_func_sel(20, PIN_FUNC_GPIO)`).
- VDD_SPI pin as GPIO needs flash powered from an external supply in every case:
  - C3 GPIO11: burn `ESP_EFUSE_VDD_SPI_AS_GPIO` with `esp_efuse_write_field_bit()`. **Irreversible.**
  - C6 GPIO27 (C5 and C61 similar): driven high at power-up; release it by setting `PMU_VDD_SPI_PWR_SEL_SW`=1 and `PMU_VDD_SPI_PWR_SW`=0 in `PMU_POWER_VDD_SPI_CNTL_REG` (`soc/pmu_reg.h`).
- ESP32-P4 IO voltage is per power domain: domains may differ (e.g. VDD_IO_4 at 1.8 V, VDD_IO_6 at 3.3 V), but every pin inside one domain follows that domain's supply.
- Waveform glitches from scheduling jitter: both ESP32 cores run SMP (no bare-metal core) -> generate with RMT/SPI/I2S, put ISRs and callbacks in IRAM, or use the ULP.

## I2C
Source: https://docs.espressif.com/projects/esp-faq/en/latest/software-framework/peripherals/i2c.html

- ESP32 (original) master reads occasionally corrupt with Wi-Fi/BT on -> I2C FIFO bug -> use IDF v5.4 or later (software fix). Later chips fixed it in hardware.
- Gap between 8th and 9th clock on ESP32 only: hardware limitation. SDA spikes after the 8th/9th falling edge: normal master/slave handover.
- Slave needs time between command and data -> `i2c_master_transmit()`, delay, then `i2c_master_receive()` (separate transactions, not `transmit_receive`).
- Clock stretching longer than the default -> set `scl_wait_us` in `i2c_device_config_t`.
- LP I2C (C6) works while HP is awake too: select `LP_I2C_NUM_0` / LP port in `esp_driver_i2c`.
- Any free GPIO can be SDA/SCL (ESP32 GPIO32/33 only if no 32.768 kHz crystal).

## I2S
Source: https://docs.espressif.com/projects/esp-faq/en/latest/software-framework/peripherals/i2s.html

- ESP32 I2S cannot be clocked from the main crystal. APLL vs PLL makes no notable difference up to 144 kHz sample rate.
- ESP32-C3 PDM RX delivers raw PDM only (no PDM-to-PCM converter, unlike S3).
- ESP32-S3 full duplex: TX and RX may share the same BCK pin. MCLK only if the codec needs it.

## UART
Source: https://docs.espressif.com/projects/esp-faq/en/latest/software-framework/peripherals/uart.html

- Reusing UART0 for a device: silence the ROM log (ESP32: MTDO/GPIO15 low at boot), set bootloader log level to none (`CONFIG_BOOTLOADER_LOG_LEVEL_NONE`) and app log level to none (`CONFIG_LOG_DEFAULT_LEVEL_NONE`), and fit a 0 ohm link so the device can be disconnected when flashing fails.
- Move the console: Component config > ESP System Settings > Channel for console output (custom UART).
- Logging on TX0 while reading console input on RX0 works.
- ESP32 GPIO34-39 are valid UART RX and TWAI RX pins.
- No synchronous (USRT) mode, no mark/space parity, no hardware LIN.
- Inverted lines: `uart_set_line_inverse()`. Runtime baud change: `uart_set_baudrate()`.
- UART DMA is the UHCI peripheral, which is shared with Bluetooth HCI: do not use UART DMA and BT HCI together.
- ESP32-S3 RX samples at mid-bit. Software UART: IDF `peripherals/dedicated_gpio/soft_uart` example.

## SPI
Source: https://docs.espressif.com/projects/esp-faq/en/latest/software-framework/peripherals/spi.html

- SPI0/SPI1 (MSPI) serve flash (CS0) and PSRAM (CS1); apps use SPI2 (HSPI) and SPI3 (VSPI).
- ESP32 master clock: 80 MHz on IO_MUX pins; 40 MHz through the GPIO matrix; 26 MHz max for full-duplex through the matrix.
- ESP32 as SPI slave: 10 MHz max.
- Transfer size: without DMA 64 bytes per transaction; with DMA one descriptor holds 4095 bytes (C6: 4092), chain descriptors via `max_transfer_sz`, capped at `SPI_LL_DMA_MAX_BIT_LEN / 8`. Up to 32 bits can use the transaction's inline `tx_data` (`SPI_TRANS_USE_TXDATA`).
- Several slaves on one bus: fine, one CS each. Serialize access when tasks share one device handle.
- 9-bit "3-wire" LCD protocol (D/C bit first): send D/C as a 1-bit command phase followed by 8 data bits.
- MOSI/SCLK idle level is wrong -> change `mode` in `spi_device_interface_config_t`.
- Half-duplex TX: unused MISO idles low on ESP32, high on later chips (set `SPI_Q_POL`=0 for low).
- Slave receives garbage or drops packets (seen on C3 at 10-20 MHz with the receiver example) -> master clocks before the slave's DMA is queued -> implement the handshake GPIO (high = ready), or use `spi_slave_hd`, which keeps buffers queued itself. Handshake is a protocol requirement (ESP-AT SPI, ESP-Hosted), not a SPI one.

## SDIO and SD host
Source: https://docs.espressif.com/projects/esp-faq/en/latest/software-framework/peripherals/sdio.html

- SDMMC slot 0 pins on ESP32-WROOM/WROVER collide with the module flash.
- ESP32-S2 has no SDIO/SDMMC (no eMMC, no SDIO slave) -> SD card over SPI2/SPI3 in SPI mode.
- ESP32-C6 is SDIO slave only; the host sets the clock. ESP8266 is slave only too.
- SDIO slave stops accepting data from the host -> buffers not returned -> call `sdio_slave_recv_load_buf()` after consuming each one.
- ESP32-P4 host can drive two SDIO slaves (e.g. two co-processors) at once.
- P4 + C5 over ESP-Hosted-MCU >= 2.10.0: drive the C5's GPIOs with `esp_hosted_cp_gpio_*` (RPC, so not for fast toggling; avoid the SDIO pins).

## LEDC
Source: https://docs.espressif.com/projects/esp-faq/en/latest/software-framework/peripherals/ledc.html

- PWM stops in auto light sleep -> clock source stops -> set `.clk_cfg = LEDC_USE_RC_FAST_CLK`.
- Duty overflow in a decreasing fade when scale = 1 and duty = 2^duty_resolution (full scale) -> avoid that combination.
- Hardware gamma fade on chips with `SOC_LEDC_GAMMA_CURVE_FADE_SUPPORTED`: `ledc_fill_multi_fade_param_list()` + `ledc_set_multi_fade_and_start()`.
- Hand the pin to another peripheral: `ledc_stop()`, then `gpio_reset_pin()` to detach it from the matrix.
- Complementary outputs with dead time need MCPWM, not LEDC.

## MCPWM
Source: https://docs.espressif.com/projects/esp-faq/en/latest/software-framework/peripherals/mcpwm.html

- Output frequency jitters -> no fractional divider, and the target does not divide the source clock evenly (average stays right) -> choose an integer-divisible frequency.
- ESP32-S3: 2 groups x 3 operators x 2 generators = 12 independently dutied outputs. Measured at 10 kHz complementary: 1 us duty step, 100 ns dead time.
- Trigger ADC sampling from timer callbacks (`on_full`, `on_empty`, `on_stop`) or the comparator `on_reach` callback.

## PCNT
Source: https://docs.espressif.com/projects/esp-faq/en/latest/software-framework/peripherals/pcnt.html

- Interrupts fire only at watch points/limits, not on every count.
- Unused control input: pass `-1` for its GPIO. Edge behaviour: `pcnt_channel_set_edge_action()`.
- Cannot measure time between pulses -> use RMT RX (or MCPWM capture).
- ESP32-C3 has no PCNT: the `espressif/knob` component decodes slow quadrature in software.

## RMT
Source: https://docs.espressif.com/projects/esp-faq/en/latest/software-framework/peripherals/rmt.html

- WS2812 glitches when Wi-Fi/BLE is active (chips without RMT DMA) -> the ping-pong refill ISR is late -> enlarge `mem_block_symbols`, create the channel from a task pinned to the core without the radio stack (interrupt lands there), or drive the strip with SPI DMA. With DMA (`SOC_RMT_SUPPORT_DMA`, e.g. S3) set `flags.with_dma`.
- Third `rmt_new_tx_channel()` fails (S3) -> `mem_block_symbols` above one block borrows the neighbouring channel's block -> keep it at 48 symbols on S3 (64 on ESP32) to get all channels.
- Synchronous multi-channel TX: enable the channels, create `rmt_new_sync_manager()` over them, then call `rmt_transmit()` on each.
- Endless loop: `rmt_transmit_config_t.loop_count = -1`.
- `rmt_transmit()` is task context only, never from an ISR.
- 1-Wire works over RMT (IDF `peripherals/rmt/onewire`).

## Timers
Source: https://docs.espressif.com/projects/esp-faq/en/latest/software-framework/peripherals/timer.html

- esp_timer interrupt level: `CONFIG_ESP_TIMER_INTERRUPT_LEVEL`. GPTimer: `intr_priority` in `gptimer_config_t`.
- Late GPTimer callbacks -> place the ISR and the callback in IRAM.

## Touch sensor
Source: https://docs.espressif.com/projects/esp-faq/en/latest/software-framework/peripherals/touch.html

- Conducted-immunity (EMS) testing: ESP32/S2/S3 touch is weak -> use a dedicated touch IC or ESP32-P4 (passes 3 V with a special driver from Espressif).
- Channels read a stuck constant -> pad was tied/touched to ground; a touch pad must never be grounded.
- Touch pins are fixed in hardware (no remapping).
- Adding or removing an acrylic overlay needs new thresholds; no automatic detection.
- ESP32-S2 waterproofing copes with droplets; a fully submerged pad locks out until dry. The shield channel is software-selectable.
- Scan time is about 2 ms per channel, so n channels give ~2n ms latency.

## TWAI
Source: https://docs.espressif.com/projects/esp-faq/en/latest/software-framework/peripherals/twai.html

- ESP32: read the TWAI errata section before relying on it.
- ESP32-S3 has no CAN FD -> external SPI controller (e.g. MCP2518FD); ESP32-C5 has CAN FD via `esp_driver_twai`.

## LCD: choosing and tuning
Source: https://docs.espressif.com/projects/esp-faq/en/latest/software-framework/peripherals/lcd.html

- No native I80 on C5/H2/H4: `esp_lcd` can emulate it with PARLIO (in v5.5 on C5 only; H2/H4 need a newer IDF, check `SOC_PARLIO_SUPPORT_I80_LCD`). ESP32-C6 lacks `SOC_PARLIO_LCD_SUPPORTED` (v6.1.1). ESP32/S2 drive I80 through I2S LCD mode (`esp_lcd_new_i80_bus()`).
- Native RGB on S3/S31/P4: `v_res + vsync pulse + back porch + front porch` <= 1024 lines. Taller S31 panels: generate VSYNC with PARLIO (IDF >= v6.1).
- HDMI on P4 needs a DSI bridge (LT8912B, LT9611). Segment LCDs cannot be driven from GPIOs.
- Frame rate, ESP32-S3 (octal): `CONFIG_ESP_DEFAULT_CPU_FREQ_MHZ_240`, `CONFIG_COMPILER_OPTIMIZATION_PERF`, `CONFIG_FREERTOS_HZ=1000`, `CONFIG_ESPTOOLPY_FLASHMODE_QIO`, `CONFIG_SPIRAM_MODE_OCT`, `CONFIG_SPIRAM_FETCH_INSTRUCTIONS`, `CONFIG_SPIRAM_RODATA`, `CONFIG_ESP32S3_DATA_CACHE_LINE_64B`.
- Frame rate, ESP32-P4 (v5.4+, v6.0 advised): `CONFIG_CACHE_L2_CACHE_256KB`, `CONFIG_CACHE_L2_CACHE_LINE_128B`, `CONFIG_SPIRAM_XIP_FROM_PSRAM`, `CONFIG_COMPILER_OPTIMIZATION_PERF`.
- LVGL v8: `CONFIG_LV_MEM_CUSTOM`, `CONFIG_LV_MEMCPY_MEMSET_STD`, `CONFIG_LV_ATTRIBUTE_FAST_MEM_USE_IRAM`. LVGL v9: `CONFIG_LV_OS_FREERTOS`, `CONFIG_LV_USE_CLIB_MALLOC/STRING/SPRINTF`, `CONFIG_LV_DEF_REFR_PERIOD=15`.
- S3 octal PSRAM at 120 MHz (IDF >= 5.1): `CONFIG_IDF_EXPERIMENTAL_FEATURES`, `CONFIG_SPIRAM_SPEED_120M`, `CONFIG_ESPTOOLPY_FLASHFREQ_120M`. Experimental: may fail above 65 C even with ECC or on temperature swings; not supported on WROOM-1-N16R16V (hang/reset at power-up).
- Hardware JPEG: P4 and S31 (`esp_driver_jpeg`).
- Arduino: use arduino-esp32 3.x with `ESP32_Display_Panel`; 2.x (IDF 4.4) cannot fix RGB drift.
- 90/270 rotation and tear-free RGB/DSI under LVGL: `espressif/esp_lvgl_adapter`.

## LCD: RGB problems
Source: https://docs.espressif.com/projects/esp-faq/en/latest/software-framework/peripherals/lcd.html

- Picture drifts/shifts (ESP32-S3) -> PCLK exceeds PSRAM/GDMA bandwidth, or flash writes (Wi-Fi, OTA, BLE) stall PSRAM. Fix in order:
  - Lower PCLK; raise PSRAM/flash clock or width; `CONFIG_COMPILER_OPTIMIZATION_PERF`.
  - Move code and rodata to PSRAM (`CONFIG_SPIRAM_XIP_FROM_PSRAM`, or `FETCH_INSTRUCTIONS` + `RODATA`) so flash writes no longer disable it.
  - Use bounce buffers (about `10 * width * 4` bytes of SRAM) with 64-byte data cache line and `CONFIG_FREERTOS_HZ=1000`. Without bounce buffers prefer the 32-byte line. Long critical sections still cause drift; higher CPU load and possible interrupt WDT.
  - If SRAM is short with Wi-Fi, turn off `CONFIG_SPIRAM_TRY_ALLOCATE_WIFI_LWIP`.
  - Around a short flash write: `esp_lcd_rgb_panel_set_pclk()` down (e.g. 6 MHz), wait a VSYNC, write, restore (brief blank possible).
  - Last resort: `CONFIG_LCD_RGB_RESTART_IN_VSYNC` or `esp_lcd_rgb_panel_restart()` (recovers, does not prevent).
- Approximate max PCLK on S3: quad PSRAM 80 MHz ~11 MHz; octal 80 MHz ~22 MHz; octal 120 MHz ~30 MHz. Initializing the RGB panel on the same core as `lv_timer_handler()` raises the ceiling.
- Quad PSRAM is not recommended for RGB. Without a full framebuffer: `no_fb` + nonzero `bounce_buffer_size_px`, filled in `on_bounce_empty` in time.
- `TG1WDT_SYS_RST` or hang in `esp_lcd_new_rgb_panel()`/`panel_init()` -> RGB pins overlap PSRAM pins (S3R8: GPIO35-37 among them) -> remap.
- Red/blue swapped -> RGB/BGR order (ST7789 MADCTL 0x36 bit 3). Black/white inverted -> INVON 0x21 / INVOFF 0x20. Odd RGB565 colors -> byte order of the LVGL buffer. Missing colors -> check each R/G/B group's wiring.
- P4 wrong colors -> the VDDPST domain of the RGB pins is at 1.8 V or unpowered -> supply 3.3 V.
- S3 8-bit serial RGB888: `.data_width = 8` with `.in_color_format = LCD_COLOR_FMT_RGB888` (v6.x) or `.bits_per_pixel = 24` (v5.5). Parallel bus is 16 bits max.
- No auto light sleep with RGB running: the driver holds `ESP_PM_NO_LIGHT_SLEEP` (with `CONFIG_PM_ENABLE`) -> `esp_lcd_panel_del()` before sleep, re-init after.

## LCD: MIPI-DSI on ESP32-P4
Source: https://docs.espressif.com/projects/esp-faq/en/latest/software-framework/peripherals/lcd.html

- 1 or 2 lanes only, 1.5 Gbps each; RGB565/666/888. Panels strapped for 4 lanes (ILI9881C, JD9365) need init registers switching them to 2.
- `lane_bit_rate_mbps` = resolution x refresh x bpp / lanes + ~20%; keep 480-1500.
- D-PHY needs 2.5 V from an on-chip LDO channel: acquire it first.
- Hang/watchdog on init -> frame ACK is on by default and the panel does not answer -> check wiring, init commands, reset timing. Probing the output with no panel: `flags.disable_frame_ack` in `esp_lcd_dpi_panel_config_t` (v6.1.1).
- Black screen, no log -> 2.5 V rail, reset/init sequence, clock and data pairs; use the DSI test pattern.
- Torn/skewed image -> `lane_bit_rate_mbps` inconsistent with pixel clock or panel requirement.
- Flashing blue + `can't fetch data from external memory fast enough, underrun happens` -> PSRAM bandwidth: lower lane rate and `dpi_clock_freq_mhz`, RGB565 instead of RGB888, `CONFIG_SPIRAM_SPEED_200M`, plus the P4 cache/XIP options above.

## LCD: SPI/I80 panels and LVGL
Source: https://docs.espressif.com/projects/esp-faq/en/latest/software-framework/peripherals/lcd.html

- Vertically displaced/garbled LVGL output -> flush reported before DMA ended -> call `lv_display_flush_ready()` (v8: `lv_disp_flush_ready()`) from the color-transfer-done callback.
- Not enough SRAM for a full buffer: framebuffer in PSRAM, copy chunks to an internal DMA buffer. S3 can also DMA from PSRAM directly on recent IDF (e.g. v5.5.5): `SPI_TRANS_DMA_USE_PSRAM` or `flags.psram_dma_direct` in `esp_lcd_panel_io_spi_config_t`, with aligned buffer/length and a clock within PSRAM bandwidth.
- Diagonal tearing after hardware 90/270 rotation (LVGL v8) -> use `sw_rotate`, without `full_refresh`/`direct_mode` (it silently does nothing with them).
- Crash when another task touches widgets -> take the LVGL task's lock (`esp_lv_adapter_lock(-1)` / `esp_lv_adapter_unlock()`).
- Blank screen with FreeType/Lottie -> stack overflow: FreeType 32 KB (`CONFIG_ESP_MAIN_TASK_STACK_SIZE` in v8, `CONFIG_LV_DRAW_THREAD_STACK_SIZE` in v9); Lottie > 30 KB.
- PNG/JPEG blank (v8) -> decoder not enabled or out of memory (PNG decodes to 4 B/pixel; LodePNG error 83 = alloc failed). Slow image cycling -> raise `LV_IMG_CACHE_DEF_SIZE` to the number of images.
- Missing spaces/glyphs -> enable "drawing placeholders when glyph dsc is not found" (`CONFIG_LV_USE_FONT_PLACEHOLDER`).
- Multi-touch: LVGL v9 only.
- Static image in deep sleep on an SPI panel works if the controller has GRAM and stays powered; SPI cannot run from the RTC clock.

## USB device and Serial/JTAG
Source: https://docs.espressif.com/projects/esp-faq/en/latest/software-framework/peripherals/usb.html

- S2/S3 have full-speed OTG (host and device); S3 adds USB-Serial/JTAG; C3 has only USB-Serial/JTAG (fixed descriptors, no host). High speed: P4 and S31 only.
- S3 USB-Serial/JTAG and OTG: only one works at a time. With OTG in use (RNDIS, CDC...), auto-reset flashing is gone -> hold BOOT to enter download mode.
- USB pins reused as GPIO (C3 18/19, S3 19/20) kill USB flashing -> wire BOOT (C3 GPIO9, S3 GPIO0) out.
- Port appears and disappears every few seconds -> blank flash or crashing firmware reboots and re-enumerates USB -> enter download mode manually (or flash good firmware over UART once).
- `Failed to get PID of a device on com35` on Windows -> write the port as `COM35` (upper case).
- Windows assigns a new COM number per board: add (admin) `REG ADD HKLM\SYSTEM\CurrentControlSet\Control\usbflags\303A10010101 /V IgnoreHWSerNum /t REG_BINARY /d 01`, reboot.
- S2/S3 console over OTG CDC: Channel for console output > USB CDC (`CONFIG_ESP_CONSOLE_USB_CDC`).
- Self-powered device must sense VBUS on a GPIO to detect unplug; TinyUSB mount/unmount callbacks report events.
- UAC drift/noise -> USB gives no clock -> use a feedback endpoint (`espressif/usb_device_uac`).
- No USB PD. OTG role switch in software works, HNP/SRP negotiation has no software support.
- P4 FS PHYs: Serial/JTAG on FS_PHY1 (GPIO24/25), OTG_FS on FS_PHY2 (D- 26, D+ 27); eFuse `USB_PHY_SEL` swaps them (irreversible). HS D-/D+ are dedicated pads (package pins 49/50, not GPIOs). Download over HS USB works once in download mode.
- P4 HS CDC ACM count: 7 usable IN endpoints, 2 per standard CDC -> 3 ports; `process_set_config: ASSERT FAILED` means over the limit. Up to 7 by dropping the notification endpoint (custom descriptors, relaxed esp_tinyusb check, smaller MPS).
- P4 CDC throughput with 8192-byte endpoint buffer: ~220-230 Mbit/s.

## USB host
Source: https://docs.espressif.com/projects/esp-faq/en/latest/software-framework/peripherals/usb.html

- Hubs: `CONFIG_USB_HOST_HUBS_SUPPORTED=y`.
- Device count is limited by host channels (one per endpoint, hub included): S2/S3 8, P4 HS 16, P4 FS 8.
- `Configuration descriptor larger than control transfer max length` (common with UVC) -> raise `CONFIG_USB_HOST_CONTROL_TRANSFER_MAX_SIZE` from 256 (e.g. 2048).
- UVC on S2/S3: camera needs an alternate setting with `wMaxPacketSize` <= 512; otherwise overflow errors. Throughput ~500 KB/s, e.g. 15 fps at ~33 KB/frame (about 480x320 MJPEG).
- `HCD DWC: EP MPS (512) exceeds supported limit (408)` (4G modem) -> use the modem's RNDIS mode, another modem, or P4.
- `No ECM interface found for device` -> modem is not in ECM mode. IP obtained but no ping (ECM/RNDIS) -> enable modem auto-dial; check SIM registration.
- P4 host on the FS controller: `usb_host_config_t.peripheral_map = BIT1` (IDF >= v5.4.3 / v5.5.1).
- OTA from a USB stick: `espressif/esp_msc_ota`.

## Other
Source: https://docs.espressif.com/projects/esp-faq/en/latest/software-framework/peripherals/other-peripherals.html

- REF_TICK frequency is fixed. No PCIe.
- P4: JPEG encode/decode in hardware, H.264 encode in hardware, H.264 decode in software only. BitScrambler has its own driver and works with RMT.
