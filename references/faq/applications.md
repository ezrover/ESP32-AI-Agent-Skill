# ESP-FAQ: Applications (Camera, Audio, Edge AI, Cloud)

Limits and failure signatures for camera, audio/voice, ESP-DL/ESP-SR and cloud integration, distilled from ESP-FAQ (2026-12-28).

## Contents
- [Camera: choosing driver and interface](#camera-choosing-driver-and-interface)
- [Camera: failures and log messages](#camera-failures-and-log-messages)
- [Camera: capture behaviour and images](#camera-capture-behaviour-and-images)
- [ESP32-P4 imaging](#esp32-p4-imaging)
- [Audio](#audio)
- [Speech and edge AI](#speech-and-edge-ai)
- [Cloud services and AT](#cloud-services-and-at)

## Camera: choosing driver and interface
Source: https://docs.espressif.com/projects/esp-faq/en/latest/application-solution/camera-application.html

- `esp32-camera`: ESP32, S2, S3 only, DVP only, 8-bit data (a 10-bit sensor works by wiring the top 8 bits; no 12-bit).
- `esp-video` / `esp_cam_sensor`: P4, S3, S31 and C-series; SPI, DVP, USB, MIPI-CSI. MIPI is P4 only.
- PCLK upper limits: ESP32 8 MHz, S2 32 MHz, S3 40 MHz. Too high gives jitter/tearing.
- XCLK: ESP32 driving a GC0308 is stable only to 20 MHz. On S3 XCLK is divided from 80 MHz: use an integer divisor.
- Multiple cameras: S3 cannot run two DVP cameras (two SPI cameras at about 240x320 work). P4: one DVP + one MIPI-CSI, multiple USB/SPI.
- USB: S2/S3 full speed (12 Mbps); P4 also high speed.
- Global shutter supported: SC031GS, SC035HGS, OV9281. Wide angle: BF3005, OV5640.
- 720p DVP over RTSP reached 20 FPS (FAQ figure).
- H.264: no hardware encoder on S3; use the `espressif/esp_h264` component (software encoder; hardware on P4). H.265 is not available in hardware.
- Streaming protocols offered: RTSP and SIP (no MMS); GB28181 is app work.

## Camera: failures and log messages
Source: https://docs.espressif.com/projects/esp-faq/en/latest/application-solution/camera-application.html

- Sensor not detected -> wrong XCLK/SIOC/SIOD pins, XCLK too low, bad power, or another device on the SCCB bus answering the probe (pin the sensor address).
- Detected but no picture -> check MCLK is present, data pins toggle, register setup.
- Wrong colours/garbage -> output format (RGB/YUV/JPEG) differs from what the consumer expects; lower PCLK.
- `cam_hal: EV-EOF-OVF` (e.g. GC2145 above 1024x768) -> lower sensor PCLK (smaller XCLK / sensor PLL).
- `cam_hal: EV-VSYNC-OVF` -> VSYNC too frequent: resolution too small or XCLK too high for it. Verify hardware with the `esp-iot-solution` `pic_server` example.
- `cam_hal: FB-OVF` -> frames arrive too fast -> lower XCLK; in JPEG mode raise "Custom JPEG mode frame size (bytes)".
- No data after power-on/restart -> sensor power-up sequence violated -> follow the sensor datasheet; prefer an external oscillator, or if a GPIO provides XCLK also control PWDN from a GPIO.
- First frames green/miscoloured -> ISP statistics not settled -> discard the first few frames (ambient light sensor or AOV sensor shortens it).
- Slow first picture (S2, ~5 s) -> trim delays in `esp_camera_init()`; set SCCB clock to 400 kHz in menuconfig.

## Camera: capture behaviour and images
Source: https://docs.espressif.com/projects/esp-faq/en/latest/application-solution/camera-application.html

- Capture runs continuously; `esp_camera_fb_get()` only hands you a buffer. `CAMERA_GRAB_WHEN_EMPTY`: fills free buffers, drops frames when all full (you may get stale frames). `CAMERA_GRAB_LATEST`: the app can hold `fb_count - 1` buffers while the driver keeps refreshing one.
- Fresh or skipped frame: `esp_camera_fb_return(esp_camera_fb_get());` then get again.
- Sensor without JPEG: software-encode RGB565/YUV422 (`pic_server` example). 320x240 YUV422 is 153.6 KB vs about 10 KB JPEG.
- Smaller output: set `frame_size`. Custom size such as 640x240: crop a VGA frame, or add the resolution to `sensor.h`/`sensor.c` if the sensor driver supports it.
- Poke sensor registers: `sensor_t *s = esp_camera_sensor_get(); s->set_reg(s, reg, mask, value);` after init.
- Scaling: JPEG via `esp_new_jpeg` (scale while decoding); RGB/YUV via PPA (P4) or `esp_image_effects`.
- Camera + SD pin clashes on ESP32: copy the ESP-WROVER-KIT pin map.

## ESP32-P4 imaging
Source: https://docs.espressif.com/projects/esp-faq/en/latest/application-solution/camera-application.html

- RAW-only sensors need the ISP; tuning needs light sources, colorimeter and a colour chart.
- ISP is linear only (no HDR); for HDR use a sensor with built-in ISP (e.g. SC121AT).
- Encode rate drops when PPA and codec run together -> memory bandwidth: use full flash/PSRAM line width, `CONFIG_SPIRAM_SPEED_250M` (needs chip rev v3.x or later), `CONFIG_CACHE_L2_CACHE_LINE_128B`, and `esp_capture` async processing.

## Audio
Source: https://docs.espressif.com/projects/esp-faq/en/latest/application-solution/audio-development-framework.html

- Poor echo cancellation or wake-up -> verify hardware first: flash ESP-ADF `adf_examples/checks/esp_audio_analyzer_app` and inspect with the ESP Audio Analyzer web tool (distortion, noise, echo reference).
- "Hardware AEC" = reference signal captured by a codec/ADC (ES8311/ES7210); "software AEC" = the MCU copies its own playback. ADF board flag `RECORD_HARDWARE_AEC`.
- Microphones: digital on I2S; analog via external ADC/codec preferred over the internal ADC.
- Output: I2S + codec recommended; DAC/PWM (classic ESP32 DAC) for prompts only.
- One I2S peripheral can play and record simultaneously.
- Bluetooth headset/speaker volume (AVRCP) needs Classic BT: ESP32 or S31 only.
- 32-bit I2S output from 16-bit source in ADF: `i2s_stream_cfg_t.need_expand = true`, `expand_src_bits = 16`.
- New voice designs: ESP32-S3 (e.g. ESP32-S3-Korvo-2). Dev-board PA NS4150, about 3 W.
- VoIP is SIP + RTP; the SIP stack ships as a closed library.
- VAD: software (`esp-sr`) on most chips; ESP32-P4 has hardware VAD via LP I2S.
- ESP-DSP FFT up to 32768 points: `CONFIG_DSP_MAX_FFT_SIZE`. FFT coexists with Wi-Fi.
- `audio_type_def.h: No such file` -> ADF submodules missing: `git submodule update --init --recursive`; check ADF's supported IDF versions.
- Alexa built-in (host-side) voice interface was disabled by Amazon in late 2024; use ACK or Matter.

## Speech and edge AI
Source: https://docs.espressif.com/projects/esp-faq/en/latest/application-solution/artificial-intelligence.html
Source: https://docs.espressif.com/projects/esp-faq/en/latest/application-solution/audio-development-framework.html

- ESP-DL: quantise with ESP-PPQ from ONNX (convert PyTorch/TensorFlow to ONNX first); every operator must be in `operator_support_state.md`. 16-bit = more accurate, 8-bit = smaller.
- YOLO11 too slow -> smaller input resolution, or `esp-detection` models.
- esp-skainet: Chinese and English only; models may live on SD card. Custom wake words are not self-service (use "Hi, ESP"/provided words or contact Espressif).
- English commands on S3: MultiNet6 uses `commands_en.txt`; MultiNet5 needs phonemes from `multinet_g2p.py`.
- Reduce speech model footprint by disabling AEC/VAD and other AFE stages; set microphone and playback channel counts in the AFE config.
- Debug what the model hears by recording to SD card.
- Writing PIE SIMD code: `esp-dl/tools/agents/skills/esp32s3-pie-simd` and `esp32p4-pie-simd`.

## Cloud services and AT
Source: https://docs.espressif.com/projects/esp-faq/en/latest/application-solution/third-party-cloud-service.html
Source: https://docs.espressif.com/projects/esp-faq/en/latest/application-solution/at-application.html

- Alibaba Cloud: `esp-aliyun` (IoT Platform) or `esp-ali-smartliving` (Smart Living); over Ethernet just swap the Wi-Fi init for Ethernet init.
- RainMaker issues: GitHub `espressif/esp-rainmaker`.
- ESP-AT questions: https://docs.espressif.com/projects/esp-at/en/latest/faq.html
