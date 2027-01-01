# ESP-FAQ: Bluetooth, mesh, ESP-NOW, Thread, Zigbee, Matter

Symptom-to-fix notes and limits for BLE, Classic Bluetooth, ESP-NOW, ESP-WIFI-MESH, ESP-BLE-MESH, 802.15.4 and Matter (distilled from espressif/esp-faq, 2026-12-28).

## Contents

- [BLE chip features and range](#ble-chip-features-and-range)
- [BLE connections, MTU, throughput](#ble-connections-mtu-throughput)
- [BLE advertising and scanning](#ble-advertising-and-scanning)
- [BLE security](#ble-security)
- [BLE power, memory, errors](#ble-power-memory-errors)
- [Classic Bluetooth](#classic-bluetooth)
- [ESP-NOW](#esp-now)
- [ESP-WIFI-MESH and Mesh-Lite](#esp-wifi-mesh-and-mesh-lite)
- [ESP-BLE-MESH](#esp-ble-mesh)
- [Thread and Zigbee](#thread-and-zigbee)
- [Matter](#matter)

## BLE chip features and range
Source: https://docs.espressif.com/projects/esp-faq/en/latest/software-framework/bt/ble.html

- Original ESP32 is BLE 4.2 hardware: no 2M PHY, Coded PHY or extended advertising (despite a 5.0 certification). Pick another chip for those.
- AoA/AoD: not on C3, C6, S3.
- Coded PHY long range (125/500 kbps): S3, C3 etc.; about 200 m in practice. Set `primary_phy`/`secondary_phy = ESP_BLE_GAP_PHY_CODED` in `esp_ble_gap_ext_adv_params_t` and raise `tx_power`. NimBLE Coded PHY on C3 needs IDF ≥ 5.0.
- Scan only Coded PHY: `ext_scan_params.cfg_mask = ESP_BLE_GAP_EXT_SCAN_CFG_CODE_MASK`.
- TX power: `esp_ble_tx_power_set()` on ESP32/S3/C3 (ESP32 range -12 to +9 dBm in 3 dB steps); `esp_ble_tx_power_set_enhanced()` on C2/C6/H2. Levels differ per chip; see its `esp_bt.h`.

## BLE connections, MTU, throughput
Source: https://docs.espressif.com/projects/esp-faq/en/latest/software-framework/bt/ble.html

- ESP32: up to 9 connections, about 3 reliably stable; for more use C6/C5/H2. C3: up to 8, shared between central and peripheral roles.
- Extra connections refused (e.g. stops at 4 with controller set to 5): raise both the controller max (`CONFIG_BTDM_CTRL_BLE_MAX_CONN` on ESP32) and the Bluedroid `CONFIG_BT_ACL_CONNECTIONS`.
- Server accepting more clients: call `esp_ble_gap_start_advertising()` again in `ESP_GATTS_CONNECT_EVT`. Multi-central: `gattc_multi_connect`. Server + client together: `gattc_gatts_coex`.
- Random drops with many links: connection events are starving each other; lengthen intervals and supervision timeout, especially with Wi-Fi on.
- MTU default 23, max 517 (`ESP_GATT_MAX_MTU_SIZE`); the smaller side wins. Only the client initiates the exchange (a peripheral must also act as GATT client to start it). Read the result in `ESP_GATTS_MTU_EVT`.
- Data length extension: `esp_ble_gap_set_pkt_data_len()`.
- Throughput ESP32 ≈ 700 kbps; S3 measured 0.73 Mbit/s (1M), 1.35 Mbit/s (2M). Raise MTU, shorten connection interval, use 2M PHY.
- Slow service discovery (seconds): shorter connection interval, larger MTU, discover only the needed service.
- 128-bit UUID service: declaration entry stays `ESP_UUID_LEN_16` (primary service) with the 16-byte UUID as its value; the characteristic value entry uses `ESP_UUID_LEN_128`.
- Keep the mandatory 0x1800/0x1801 services.

## BLE advertising and scanning
Source: https://docs.espressif.com/projects/esp-faq/en/latest/software-framework/bt/ble.html

- `gatt_server` compile error `esp_gap_ble_api.h: No such file`: Bluetooth is off by default; copy the example's `sdkconfig.defaults` and component requirements.
- Phone settings screen does not show the device: iOS/Android system lists filter BLE; test with nRF Connect or LightBlue, and check advertising data is well-formed.
- System Bluetooth sees it but cannot connect (apps can): it needs pairing plus a standard profile (HID, HRP); enable encryption (`gatt_security_server`, `ble_hid_device_demo`).
- iOS shows an old name after `esp_ble_gap_set_device_name()`: put the name in raw advertising data (AD type 0x09, length byte = type + chars). iOS caches names.
- Non-UTF-8 source file garbles non-ASCII names.
- Interval units 0.625 ms; range 0x0020-0x4000 (20 ms to 10.24 s).
- Legacy advertising payload 31 bytes; extended advertising up to 1650 bytes (`esp_ble_gap_config_ext_adv_data_raw()`, C3 etc.).
- Non-connectable: `adv_type = ADV_TYPE_NONCONN_IND`.
- Android EspBleOTA app cannot see `ble_ota` (Bluedroid) while iOS can: app does not scan extended advertising; disable BLE 5.0 features (`CONFIG_BT_BLE_50_FEATURES_SUPPORTED`).
- Do not mix BLE 4.2 and 5.0 GAP APIs in one build, even though menuconfig allows enabling both.
- Continuous scan: legacy `esp_ble_gap_start_scanning(0)`; extended `esp_ble_gap_start_ext_scan(duration, 0)` with period 0.
- RSSI: `esp_ble_gap_read_rssi()` when connected; `scan_rst.rssi` in scan results.
- Channels: peripheral `adv_params.channel_map`; central `esp_gap_ble_set_channels()` (5-byte map).
- Is advertising active: no Bluedroid API; NimBLE legacy advertising has `ble_gap_adv_active()`.
- Filter accept list (whitelist): 12 entries max on ESP32.

## BLE security
Source: https://docs.espressif.com/projects/esp-faq/en/latest/software-framework/bt/ble.html

- Wait for encryption before protected GATT traffic or notifications: NimBLE `BLE_GAP_EVENT_ENC_CHANGE`, Bluedroid `ESP_GAP_BLE_AUTH_CMPL_EVT`.
- Devices pair although the "passkey" is wrong: IO capabilities led to pairing that never compared a passkey (e.g. both display-only). For passkey entry use one side `ESP_IO_CAP_OUT` and the other `ESP_IO_CAP_IN`, and require MITM (`ESP_LE_AUTH_REQ_SC_MITM_BOND`). Examples default to passkey 123456 with no-input/no-output.

## BLE power, memory, errors
Source: https://docs.espressif.com/projects/esp-faq/en/latest/software-framework/bt/ble.html

- ESP32 light sleep while staying connected needs an external 32.768 kHz crystal, plus `CONFIG_PM_ENABLE`, `CONFIG_FREERTOS_USE_TICKLESS_IDLE`, `CONFIG_RTC_CLK_SRC_EXT_CRYS`, controller modem sleep with the 32 kHz crystal as low-power clock, and `esp_pm_configure()` with light sleep on. Without these it never sleeps.
- Auto light sleep starts after 3 idle ticks (30 ms at 100 Hz); raise `CONFIG_FREERTOS_HZ` for shorter naps.
- Approximate ESP32 averages without sleep: advertising 40 ms ≈ 43 mA; connected 20-80 ms interval ≈ 35-43 mA; peaks ≈ 142 mA.
- ESP32 controller RAM: BLE-only 40 KB, BR/EDR-only 65 KB, dual 120 KB. Bluedroid host: about 46-48 KB BLE GATT, about 72 KB A2DP sink. PSRAM (`CONFIG_BT_ALLOCATION_FROM_SPIRAM_FIRST`) saves about 50 KB.
- `A stack overflow in stack BTC_TASK`: raise `CONFIG_BT_BTC_TASK_STACK_SIZE` (default 3072).
- `enable controller failed: ESP_ERR_INVALID_ARG` after switching to dual mode: the example released Classic memory. Remove `esp_bt_controller_mem_release(ESP_BT_MODE_CLASSIC_BT)` and enable with `ESP_BT_MODE_BTDM`.
- Teardown: stop advertising/scan, disconnect, close GATT, then `esp_bluedroid_disable()`, `esp_bluedroid_deinit()`, `esp_bt_controller_disable()`, `esp_bt_controller_deinit()`. NimBLE: `nimble_port_stop()`, then `nimble_port_deinit()` (`nimble_port_freertos_deinit()` from the host task).
- OTA over BLE: `esp-iot-solution/examples/bluetooth/ble_ota`; apps EspressifApps/esp-ble-ota-android and -ios.

## Classic Bluetooth
Source: https://docs.espressif.com/projects/esp-faq/en/latest/software-framework/bt/br-edr.html

- Profiles (ESP32): A2DP, AVRCP, SPP, HFP, HID; PBAP client from IDF v5.4. No HCRP printing, no mesh. AVRCP 1.5 in v5.0.4-v5.3, 1.6 from v5.4. A2DP AAC arrives in IDF v6.1 (SBC before that).
- iOS cannot discover `bt_spp_acceptor`: SPP on iOS needs MFi certification. Use BLE for iOS.
- SPP throughput about 1.4-1.59 Mbit/s bidirectional. Max MTU: SPP 990; A2DP 1008 (996 payload).
- Legacy PIN pairing: disable Secure Simple Pairing. IDF ≤ 5.2: Kconfig; ≥ 5.3: `esp_bluedroid_init_with_cfg()` with `ssp_en = false`. SSP is more secure; keep it unless a peer requires PIN.
- TX power: `esp_bredr_tx_power_set()`.
- A2DP sink gives the SBC stream; audible output still needs decoding plus DAC/codec and amplifier.
- OTA or file transfer: build on `bt_spp_acceptor` / `bt_spp_initiator`.
- A2DP current, 160 MHz: about 103 mA playing; sniff (33.75 ms) about 42 mA, about 20 mA with DFS + light sleep.
- Raw HCI over UART (ESP32 as controller for an external host): example `bluetooth/hci/controller_hci_uart_esp32` (see https://docs.espressif.com/projects/esp-faq/en/latest/software-framework/bt/other-bt.html).

## ESP-NOW
Source: https://docs.espressif.com/projects/esp-faq/en/latest/application-solution/esp-now.html

- Works alongside a Wi-Fi connection only on the AP's channel; once associated the device cannot hop.
- Default rate 1 Mbps (about 214 kbps goodput open air, 555 kbps shielded). Set per peer with `esp_now_set_peer_rate_config()` (IDF ≥ 5.2; after `esp_wifi_start`, `esp_now_init`, `esp_now_add_peer`). `esp_wifi_config_espnow_rate()` is deprecated in 5.x and removed in v6.0.
- Peers: 20 total (`ESP_NOW_MAX_TOTAL_PEER_NUM`). Encrypted peers: 6 fixed before v5.1; from v5.1 `CONFIG_ESP_WIFI_ESPNOW_MAX_ENCRYPT_NUM` default 7, max 17 (C2: default 2, max 4).
- More than 20 nodes: broadcast and address targets inside the payload.
- Payload: v1.0 250 bytes (`ESP_NOW_MAX_DATA_LEN`); v2.0 1470 bytes (`ESP_NOW_MAX_DATA_LEN_V2`) from IDF v5.4 (v5.4 and 5.4.1 used 1490). Check `esp_now_get_version()`.
- Mixed versions: v1.0 receivers truncate or drop frames over 250 bytes, so send ≤ 250.
- `espressif/esp-now` component: 20-byte header (usable 1450, or 230 before v5.4), app-layer encryption costs 12 more; adds fragmentation and broadcast/group control not bound by the peer limits.
- RSSI: IDF ≥ 5.0.1 receive callback gets `esp_now_recv_info_t`, read `info->rx_ctrl->rssi`. Older callbacks have no RSSI (needs promiscuous capture).
- Power save: `esp_now_set_wake_window()` + `esp_wifi_connectionless_module_set_wake_interval()`; without an AP connection also set `CONFIG_ESP_WIFI_STA_DISCONNECTED_PM_ENABLE=y`. Default window keeps RF always on. A smaller window loses frames unless sender and receiver are synchronized by the app.
- Range limiting by RSSI (component): `forward_ttl` / `forward_rssi` in the frame header.

## ESP-WIFI-MESH and Mesh-Lite
Source: https://docs.espressif.com/projects/esp-faq/en/latest/application-solution/wifi-mesh-development-framework.html

- New designs: use ESP-Mesh-Lite (espressif/esp-mesh-lite), not ESP-WIFI-MESH/ESP-MDF (legacy, IDF < 5).
- ESP-WIFI-MESH uses about 60 KB RAM; design ≤ 512 nodes per network (1000 claimed). Max layers 25 (tree) or 1000 (chain), `esp_mesh_set_max_layer()`.
- Private protocol: phones cannot see or join the mesh SoftAP. Only the root talks to the router; in no-router mode nothing reaches outside and separate roots cannot talk.
- `esp_mesh_send()` stays inside the mesh; for a server, send to root and let the root forward over TCP/MQTT.
- Max packet: use `MESH_MPS` from `esp_mesh.h` (FAQ states 1456 bytes). Delivery has ACK but no app-level timeout/retransmit.
- `esp_wifi_scan_start()` is not usable while the mesh self-organizes. To change router: `esp_mesh_set_self_organized(false, false)`, `esp_mesh_set_router()`, `esp_mesh_set_self_organized(true, true)`.
- Manual parent (`esp_mesh_set_parent`): no automatic recovery when self-organization is off; scan and set a new parent on disconnect.
- Root lost: nodes get `MESH_EVENT_PARENT_DISCONNECTED`, rescan and re-elect. A fixed designated root is a single point of failure.
- Nodes can be excluded from root election by fixing them as child type; `esp_mesh_get_type()` reports the role; `esp_mesh_get_tsf_time()` gives time sync within 2 ms.
- OTA: root downloads once and distributes to nodes by MAC.
- Mesh-Lite two nodes both become root: Mesh ID, router SSID and password must match.
- Mesh-Lite still joins the old router after reprovisioning and `esp_restart()`: call `esp_mesh_lite_erase_rtc_store()` first.
- Mesh-Lite without router: enable the "join mesh regardless of router" option; force root with `esp_mesh_lite_set_allow_level(1)`, bar others with `esp_mesh_lite_set_disallow_level(1)`.
- Mesh-Lite children can hold their own MQTT connections; no Wi-Fi power save support (reduce TX power or lengthen beacon interval); supports phones/non-mesh clients on node SoftAPs.

## ESP-BLE-MESH
Source: https://docs.espressif.com/projects/esp-faq/en/latest/application-solution/ble-mesh-development-framework.html

- Node needs reprovisioning after power cycle: enable `CONFIG_BLE_MESH_SETTINGS`. A provisioner must also persist node addresses.
- `BLE_MESH: Failed to init mesh partition, name ble_mesh, err 261` (`ESP_ERR_NOT_FOUND`): specific-NVS-partition option is on but the partition table lacks `ble_mesh`.
- `NO multi-segment message contexts available`: raise `CONFIG_BLE_MESH_TX_SEG_MSG_COUNT`.
- Access payload max 384 bytes; 11 bytes unsegmented.
- Reset node: `esp_ble_mesh_node_local_reset()`. Provisioner removes with `esp_ble_mesh_provisioner_delete_node_with_uuid()` / `_with_addr()`.
- Unprovisioned name: call `esp_ble_mesh_set_unprovisioned_device_name()` after `esp_ble_mesh_init()`, or it stays `ESP-BLE-MESH`.
- Offline detection: periodic Heartbeat or vendor-model publication. Strings travel in vendor model messages.
- Receive ordinary BLE advertisements too: `CONFIG_BLE_MESH_SUPPORT_BLE_SCAN` (and `CONFIG_BLE_MESH_SUPPORT_BLE_ADV` to send), `esp_ble_mesh_register_ble_callback()`, `esp_ble_mesh_start_ble_scanning()`.
- Phone provisioner must send Model App Bind and Publication Set itself; Espressif fast-provisioning examples (100 nodes in 60 s) do it via vendor messages.
- NetKey/IV update cannot be disabled. Test with `onoff_server` + nRF Mesh app.

## Thread and Zigbee
Source: https://docs.espressif.com/projects/esp-faq/en/latest/software-framework/thread.html

- Linux Thread border router: H2 runs `examples/openthread/ot_rcp`, host runs `ot-br-posix` with `spinel+hdlc+uart:///dev/ttyUSBx?uart-baudrate=460800`. A FreeRTOS-based border router also exists.
- AT-style control: OpenThread CLI (`examples/openthread/ot_cli`).

Source: https://docs.espressif.com/projects/esp-faq/en/latest/software-framework/zigbee.html

- H2/C6 Zigbee has no automatic channel agility; implement in the app (monitor channel quality, migrate the whole network).

## Matter
Source: https://docs.espressif.com/projects/esp-faq/en/latest/application-solution/esp-matter.html

- Develop on native Linux or macOS. Native Windows builds are unsupported; VMs break Bluetooth commissioning.
- chip-tool `pairing ble-wifi` / `code-wifi` fails with `CHIP Error 0x00000003: Incorrect state` + `No adapter available for new connection establishment`: the host has no Bluetooth adapter.
- Commissioning of ESP32 Matter examples is over BLE.
- Pre-provisioned DAC lives in the `esp_secure_cert` partition: `esp_secure_cert, 0x3F, , 0xd000, 0x2000,` and never mark it encrypted.
- DAC sources: a PKI provider, your own PKI, or Espressif pre-provisioning (CD maps `dac_origin_vid`/`dac_origin_pid`).
- Mass production: generate per-device factory partitions and QR codes with esp-matter-mfg-tool; record MAC-to-data mapping.
- Certification: CSA membership; transport certification (Wi-Fi or Thread, plus Bluetooth SIG qualification) must be done first.
- Bridging Zigbee into Matter: Wi-Fi SoC plus 802.15.4 SoC; bridging BLE Mesh: Wi-Fi+BLE SoC (or Wi-Fi + BLE pair).
