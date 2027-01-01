"""
Tests for built-in ESP32 tools checker (scripts/check_features.py) and
enhanced silicon-capability / native USB / touch / DAC / peripheral validation
in scripts/platforms/esp32.py.

Expected chip capabilities are pinned independently against espressif/esp-idf
components/soc/<chip>/include/soc/soc_caps.h, io_mux_reg.h, and touch_sensor_channel.h.
"""

import json
import subprocess
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).parent.parent
SCRIPTS_DIR = REPO_ROOT / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import check_features  # noqa: E402
from platforms import get_platform  # noqa: E402


class TestCheckFeaturesSiliconTruth:
    """Verify check_features.py matches Espressif soc_caps.h ground truth across all 12 SoCs."""

    @pytest.mark.parametrize("feature,expected_chips", [
        ("usb_host", ["esp32s2", "esp32s3", "esp32h4", "esp32p4", "esp32s31"]),
        ("usb_device", ["esp32s2", "esp32s3", "esp32h4", "esp32p4", "esp32s31"]),
        ("usb_serial_jtag", ["esp32s3", "esp32c3", "esp32c5", "esp32c6", "esp32c61", "esp32h2", "esp32h4", "esp32p4", "esp32s31"]),
        ("bt_classic_hid", ["esp32", "esp32s31"]),
        ("ble_hid", ["esp32", "esp32s3", "esp32c2", "esp32c3", "esp32c5", "esp32c6", "esp32c61", "esp32h2", "esp32h4", "esp32s31"]),
        ("wifi_5ghz", ["esp32c5"]),
        ("wifi_csi", ["esp32", "esp32s2", "esp32s3", "esp32c3", "esp32c5", "esp32c6", "esp32c61", "esp32s31"]),
        ("wifi_ftm", ["esp32s2", "esp32s3", "esp32c2", "esp32c3", "esp32c5", "esp32c6", "esp32c61", "esp32s31"]),
        ("touch", ["esp32", "esp32s2", "esp32s3", "esp32h4", "esp32p4", "esp32s31"]),
        ("lp_core", ["esp32c5", "esp32c6", "esp32p4", "esp32s31"]),
        ("ulp_or_lp_core", ["esp32", "esp32s2", "esp32s3", "esp32c5", "esp32c6", "esp32p4", "esp32s31"]),
        ("dac", ["esp32", "esp32s2", "esp32s31"]),
        ("pcnt", ["esp32", "esp32s2", "esp32s3", "esp32c5", "esp32c6", "esp32h2", "esp32h4", "esp32p4", "esp32s31"]),
        ("rmt", ["esp32", "esp32s2", "esp32s3", "esp32c3", "esp32c5", "esp32c6", "esp32h2", "esp32h4", "esp32p4", "esp32s31"]),
        ("sdm", ["esp32", "esp32s2", "esp32s3", "esp32c3", "esp32c5", "esp32c6", "esp32h2", "esp32h4", "esp32p4", "esp32s31"]),
        ("ana_cmpr", ["esp32c5", "esp32c61", "esp32h2", "esp32h4", "esp32p4", "esp32s31"]),
        ("can_fd", ["esp32c5", "esp32h4", "esp32s31"]),
        ("temp_sensor", ["esp32s2", "esp32s3", "esp32c2", "esp32c3", "esp32c5", "esp32c6", "esp32c61", "esp32h2", "esp32h4", "esp32p4", "esp32s31"]),
        ("ethernet_mac", ["esp32", "esp32p4", "esp32s31"]),
    ])
    def test_feature_silicon_matrix(self, feature, expected_chips):
        payload, code = check_features.find_chips_requiring([feature])
        assert code == 0
        actual = [m["chip"] for m in payload["matches"]]
        assert actual == expected_chips

    def test_multi_feature_require_and_impossible_combo(self):
        # USB Host + BLE HID + Capacitive Touch -> S3, H4, S31 (S2 & P4 excluded: no BLE)
        payload, code = check_features.find_chips_requiring(["usb_host", "ble_hid", "touch"])
        assert code == 0
        assert [m["chip"] for m in payload["matches"]] == ["esp32s3", "esp32h4", "esp32s31"]
        assert payload["production_chips"] == ["esp32s3", "esp32h4"]
        assert payload["advisory_chips"] == ["esp32s31"]

        # 5 GHz Wi-Fi + USB Host has no single SoC -> exit 1 with P4+C5 esp-hosted hint
        bad_payload, bad_code = check_features.find_chips_requiring(["wifi_5ghz", "usb_host"])
        assert bad_code == 1
        assert bad_payload["match_count"] == 0
        assert "esp-hosted-mcu" in bad_payload["architecture_note"]

        # Advisory-only match (USB Host + Wi-Fi + BT Classic -> S31 only) emits shipping fallback note & no double [advisory]
        adv_payload, adv_code = check_features.find_chips_requiring(["usb_host", "wifi_softap", "bt_classic_hid"])
        assert adv_code == 0
        assert adv_payload["production_chips"] == []
        assert adv_payload["advisory_chips"] == ["esp32s31"]
        assert "BLE HOGP" in adv_payload["architecture_note"]
        txt = check_features.format_text(adv_payload)
        assert txt.count("advisory") == 2  # once in tag [advisory], once in architecture_note
        assert "(advisory) (esp32s31) [advisory]" not in txt

        # Dynamic advisory-only hint: bt_classic_hid + can_fd must recommend ESP32-C5/ESP32-H4 (never ESP32-S3 or drop USB-OTG!)
        can_adv, can_code = check_features.find_chips_requiring(["bt_classic_hid", "can_fd"])
        assert can_code == 0
        assert can_adv["advisory_chips"] == ["esp32s31"]
        assert "ESP32-C5" in can_adv["architecture_note"]
        assert "ESP32-H4" in can_adv["architecture_note"]
        assert "ESP32-S3" not in can_adv["architecture_note"]
        assert "USB-OTG" not in can_adv["architecture_note"]

        # Same advisory-only fallback note must also render in --chip --check --format text
        chk_adv, chk_code = check_features.inspect_chip("esp32-s3", ["usb_host", "wifi_softap", "bt_classic_hid"])
        assert chk_code == 1
        assert chk_adv["alternative_chips_supporting_all"] == ["esp32s31"]
        chk_txt = check_features.format_text(chk_adv)
        assert "Alternative chips supporting all requested features: esp32s31" in chk_txt
        assert "Note: Only advisory next-gen silicon" in chk_txt

    def test_chip_check_incompatible_lists_alternatives(self):
        payload, code = check_features.inspect_chip("esp32-c6", ["usb_host", "espnow", "usb_otg"])
        assert code == 1
        assert payload["compatible"] is False
        assert payload["checked_features"] == ["usb_host", "esp_now"]  # deduplicated
        assert [f["feature"] for f in payload["failed"]] == ["usb_host"]
        assert [p["feature"] for p in payload["passed"]] == ["esp_now"]
        assert payload["alternative_chips_supporting_all"] == ["esp32s2", "esp32s3", "esp32s31"]

    def test_chip_and_feature_aliases_and_modern_api_metadata(self):
        assert check_features.normalize_chip("ESP8684") == "esp32c2"
        assert check_features.normalize_chip("s3") == "esp32s3"
        assert check_features.normalize_chip("esp32-p4") == "esp32p4"
        assert check_features.normalize_feature("espnow") == "esp_now"
        assert check_features.normalize_feature("canfd") == "can_fd"
        assert check_features.normalize_feature("sniffer") == "wifi_promiscuous"
        assert check_features.normalize_feature("1-wire") == "rmt"
        assert check_features.normalize_feature("802.15.4") == "ieee802154"
        assert check_features.normalize_feature("usb-serial/jtag") == "usb_serial_jtag"
        # Ambiguous bare "usb" is not aliased to usb_host (would misclassify USJ chips)
        with pytest.raises(ValueError):
            check_features.normalize_feature("usb")

        # Verify ESP-IDF v5.5/v6.0 API accuracy (B2, I4, I5, M3, v6.0 espressif/usb, H4 KMU)
        assert check_features.FEATURES["etm"]["idf_requires"] == ["esp_hw_support"]
        assert "esp_etm.h" in check_features.FEATURES["etm"]["idf_api"]
        assert "driver/etm.h" not in check_features.FEATURES["etm"]["idf_api"]
        assert "esp_twai.h" in check_features.FEATURES["twai"]["idf_api"]
        assert "ESP_NETIF_CAPTIVEPORTAL_URI" in check_features.FEATURES["captive_portal"]["idf_api"]
        assert "v1/v2/v3" in check_features.FEATURES["touch"]["idf_api"]
        assert "espressif/usb" in check_features.FEATURES["usb_host"]["idf_api"]
        assert "KMU" in check_features.FEATURES["hw_crypto_trng"]["chips"]["esp32h4"]
        assert ", DS," not in check_features.FEATURES["hw_crypto_trng"]["chips"]["esp32h4"]

        # Empty / whitespace / separator-only chip names must raise ValueError (not match "esp32")
        for bad_chip in ("", "   ", "---", "___"):
            with pytest.raises(ValueError):
                check_features.normalize_chip(bad_chip)

    @pytest.mark.parametrize("part_query,expected_feature", [
        ("nrf24l01", "esp_now"),
        ("hc12", "esp_now"),
        ("max3421e", "usb_host"),
        ("mpr121", "touch"),
        ("mpr-121", "touch"),
        ("rn-42", "ble_hid"),
        ("cp2102", "usb_serial_jtag"),
        ("lm393", "ana_cmpr"),
        ("mcp4725", "sdm"),
        ("mcp2515", "twai"),
        ("ls7366r", "pcnt"),
        ("attiny85", "ulp_or_lp_core"),
        ("w5500", "ethernet_mac"),
    ])
    def test_external_part_replacements(self, part_query, expected_feature):
        payload, code = check_features.lookup_replacement(part_query)
        assert code == 0
        assert payload["match_count"] >= 1
        top = payload["matches"][0]
        feat_ids = [r["feature"] for r in top["builtin_replacements"]]
        assert expected_feature in feat_ids

    @pytest.mark.parametrize("noise_query", ["wlan", "plant sensor", "a", "ic"])
    def test_replacement_lookup_rejects_short_substring_false_positives(self, noise_query):
        payload, code = check_features.lookup_replacement(noise_query)
        assert code == 1
        assert payload["match_count"] == 0

    def test_cli_end_to_end_json_text_and_errors(self):
        # JSON mode
        proc = subprocess.run(
            [sys.executable, str(SCRIPTS_DIR / "check_features.py"), "--replaces", "nrf24l01", "--format", "json"],
            text=True, capture_output=True, check=False,
        )
        assert proc.returncode == 0, proc.stderr
        data = json.loads(proc.stdout)
        assert data["matches"][0]["id"] == "short_range_rf_module"

        # Text mode with --chip --check failure -> exit 1
        fail_proc = subprocess.run(
            [sys.executable, str(SCRIPTS_DIR / "check_features.py"), "--chip", "esp32-s3", "--check", "bt_classic_hid", "--format", "text"],
            text=True, capture_output=True, check=False,
        )
        assert fail_proc.returncode == 1
        assert "INCOMPATIBLE" in fail_proc.stdout
        assert "esp32" in fail_proc.stdout

        # --list-features and --list-replacements
        for flag in ("--list-features", "--list-replacements"):
            lp = subprocess.run(
                [sys.executable, str(SCRIPTS_DIR / "check_features.py"), flag, "--format", "text"],
                text=True, capture_output=True, check=False,
            )
            assert lp.returncode == 0, lp.stderr
            assert len(lp.stdout.strip()) > 50

        # Invalid chip -> exit 2
        bad = subprocess.run(
            [sys.executable, str(SCRIPTS_DIR / "check_features.py"), "--chip", "esp32z99"],
            text=True, capture_output=True, check=False,
        )
        assert bad.returncode == 2

        # Empty string arguments to --chip / --replaces / separator-only --chip must exit 2 (not fall through to exit 0)
        for bad_args in (["--chip", ""], ["--chip", "---"], ["--replaces", ""], ["--chip", "", "--check", "usb_host"]):
            bp = subprocess.run(
                [sys.executable, str(SCRIPTS_DIR / "check_features.py"), *bad_args],
                text=True, capture_output=True, check=False,
            )
            assert bp.returncode == 2, f"Expected exit 2 for {bad_args}, got {bp.returncode}: {bp.stdout}"

        # --check without --chip -> exit 2
        bad_combo = subprocess.run(
            [sys.executable, str(SCRIPTS_DIR / "check_features.py"), "--require", "esp_now", "--check", "touch"],
            text=True, capture_output=True, check=False,
        )
        assert bad_combo.returncode == 2


class TestEnhancedPinValidationAndCapabilities:
    """Verify native USB pin checks, fixed touch/DAC/USB-OTG pins, and silicon peripheral guards."""

    @pytest.mark.parametrize("variant,usb_gpio", [
        ("esp32s2", 19),
        ("esp32s3", 20),
        ("esp32c3", 18),
        ("esp32c5", 13),
        ("esp32c6", 12),
        ("esp32c61", 13),
        ("esp32h2", 26),
        ("esp32h4", 21),
        ("esp32p4", 24),
    ])
    def test_native_usb_pin_reuse_warns(self, variant, usb_gpio, helpers):
        plat = get_platform("esp32", variant)
        res = plat.validate({
            "platform": variant,
            "pins": [{"gpio": usb_gpio, "function": "OUTPUT", "protocol_bus": "gpio", "device": "LED"}],
        })
        helpers.assert_valid(res)
        assert "PERIPHERAL_GROUP" in helpers.get_warning_codes(res)
        assert any("USB" in w["message"] for w in res.warnings)

    def test_usb_host_validation_across_variants(self, helpers):
        # C6 lacks USB-OTG -> error (including with whitespace "usb host")
        c6 = get_platform("esp32", "esp32c6")
        for raw_bus in ("usb_host", "usb host"):
            c6_res = c6.validate({
                "platform": "esp32c6",
                "pins": [{"gpio": 12, "function": "USB_DM", "protocol_bus": raw_bus}],
            })
            helpers.assert_invalid(c6_res)
            assert "RESOURCE_CONFLICT" in helpers.get_error_codes(c6_res)

        # S3 usb_device on GPIO19/20 also emits S3 shared-PHY BOOT flashing warning
        s3 = get_platform("esp32", "esp32s3")
        s3_dev = s3.validate({
            "platform": "esp32s3",
            "pins": [
                {"gpio": 19, "function": "USB_DM", "protocol_bus": "usb_device"},
                {"gpio": 20, "function": "USB_DP", "protocol_bus": "usb_device"},
            ],
        })
        helpers.assert_valid(s3_dev)
        assert len([w for w in s3_dev.warnings if "BOOT" in w["message"]]) == 1

        # usb_serial_jtag validated per variant & fixed pins (I2)
        esp = get_platform("esp32", "esp32")
        esp_usj = esp.validate({
            "platform": "esp32",
            "pins": [{"gpio": 18, "function": "USB_DM", "protocol_bus": "usb_serial_jtag"}],
        })
        helpers.assert_invalid(esp_usj)
        assert "RESOURCE_CONFLICT" in helpers.get_error_codes(esp_usj)

        h4_usj_wrong = get_platform("esp32", "esp32h4").validate({
            "platform": "esp32h4",
            "pins": [{"gpio": 21, "function": "USJ_DM", "protocol_bus": "usb_serial_jtag"}],
        })
        helpers.assert_invalid(h4_usj_wrong)
        assert "ALT_FUNCTION" in helpers.get_error_codes(h4_usj_wrong)

        h4_usj_ok = get_platform("esp32", "esp32h4").validate({
            "platform": "esp32h4",
            "pins": [
                {"gpio": 13, "function": "USJ_DM", "protocol_bus": "usb_serial_jtag"},
                {"gpio": 14, "function": "USJ_DP", "protocol_bus": "usb_serial_jtag"},
            ],
        })
        helpers.assert_valid(h4_usj_ok)

        # Slash-normalized "USB-Serial/JTAG" recognized cleanly without reuse warning or gpio_config()
        c6_usj_slash = c6.validate({
            "platform": "esp32c6",
            "pins": [{"gpio": 12, "function": "USJ_DM", "protocol_bus": "USB-Serial/JTAG"}],
        })
        helpers.assert_valid(c6_usj_slash)
        assert not any("Reassigning" in w["message"] for w in c6_usj_slash.warnings)
        c6_usj_idf = c6.generate_code({
            "platform": "esp32c6",
            "pins": [{"gpio": 12, "function": "USJ_DM", "protocol_bus": "USB-Serial/JTAG"}],
        }, "espidf")
        c6_exec = "\n".join(ln for ln in c6_usj_idf.splitlines() if not ln.lstrip().startswith("//"))
        assert "gpio_config(" not in c6_exec
        assert '#include "driver/usb_serial_jtag.h"' in c6_usj_idf

        # Separate OTG-only pins (P4 GPIO26, H4 GPIO21) warn about OTG PHY, NOT USB flashing/debugging loss
        p4_otg_reuse = get_platform("esp32", "esp32p4").validate({
            "platform": "esp32p4",
            "pins": [{"gpio": 26, "function": "OUTPUT", "protocol_bus": "gpio"}],
        })
        helpers.assert_valid(p4_otg_reuse)
        assert any("USB-OTG FS PHY" in w["message"] and "flashing/debugging" not in w["message"] for w in p4_otg_reuse.warnings)

        # ADC pin with "PWM" in function stays in adc (consistent with Check 9), never misclassified as LEDC PWM
        s3_adc_pwm_name = s3.generate_code({
            "platform": "esp32s3",
            "pins": [{"gpio": 4, "function": "PWM_SENSE", "protocol_bus": "adc", "device": "BuckFB"}],
        }, "espidf")
        assert '#include "esp_adc/adc_oneshot.h"' in s3_adc_pwm_name
        assert '#include "driver/ledc.h"' not in s3_adc_pwm_name

        # S3 on wrong GPIO -> ALT_FUNCTION error
        s3_bad = s3.validate({
            "platform": "esp32s3",
            "pins": [{"gpio": 10, "function": "USB_DM", "protocol_bus": "usb_host"}],
        })
        helpers.assert_invalid(s3_bad)
        assert "ALT_FUNCTION" in helpers.get_error_codes(s3_bad)

        # S3 on GPIO19/20 -> valid, ONE VBUS+S3 advisory warning, NO "Reassigning it" reuse warning
        s3_ok = s3.validate({
            "platform": "esp32s3",
            "pins": [
                {"gpio": 19, "function": "USB_DM", "protocol_bus": "usb_host", "device": "Keyboard"},
                {"gpio": 20, "function": "USB_DP", "protocol_bus": "usb_host", "device": "Keyboard"},
            ],
        })
        helpers.assert_valid(s3_ok)
        vbus_warnings = [w for w in s3_ok.warnings if "5V VBUS" in w["message"]]
        assert len(vbus_warnings) == 1
        assert "BOOT" in vbus_warnings[0]["message"]
        assert not any("Reassigning it" in w["message"] for w in s3_ok.warnings)

        # H4 OTG is on GPIO21/22 (not USJ GPIO13/14)
        h4 = get_platform("esp32", "esp32h4")
        h4_ok = h4.validate({
            "platform": "esp32h4",
            "pins": [
                {"gpio": 21, "function": "USB_DM", "protocol_bus": "usb_host"},
                {"gpio": 22, "function": "USB_DP", "protocol_bus": "usb_host"},
            ],
        })
        helpers.assert_valid(h4_ok)
        h4_wrong = h4.validate({
            "platform": "esp32h4",
            "pins": [{"gpio": 13, "function": "USB_DM", "protocol_bus": "usb_host"}],
        })
        helpers.assert_invalid(h4_wrong)
        assert "ALT_FUNCTION" in helpers.get_error_codes(h4_wrong)

    def test_touch_validation_and_p4_h4_pin_maps(self, helpers):
        # P4 touch v3: GPIO2-15 -> TOUCH1-TOUCH14
        p4 = get_platform("esp32", "esp32p4")
        assert p4.get_pin(2).touch_channel == "TOUCH1"
        assert p4.get_pin(15).touch_channel == "TOUCH14"
        assert p4.get_pin(1).touch_channel is None

        p4_ok = p4.validate({
            "platform": "esp32p4",
            "pins": [{"gpio": 2, "function": "TOUCH_PAD", "protocol_bus": "touch", "device": "Key1"}],
        })
        helpers.assert_valid(p4_ok)

        p4_bad_pin = p4.validate({
            "platform": "esp32p4",
            "pins": [{"gpio": 1, "function": "TOUCH_PAD", "protocol_bus": "touch"}],
        })
        helpers.assert_invalid(p4_bad_pin)
        assert "ALT_FUNCTION" in helpers.get_error_codes(p4_bad_pin)

        # H4 touch v3: GPIO0-3 (TOUCH0-3), GPIO29-39 (TOUCH4-14)
        h4 = get_platform("esp32", "esp32h4")
        assert h4.get_pin(0).touch_channel == "TOUCH0"
        assert h4.get_pin(29).touch_channel == "TOUCH4"
        assert h4.get_pin(39).touch_channel == "TOUCH14"
        assert h4.get_pin(10).touch_channel is None

        # C6 has no touch hardware
        c6 = get_platform("esp32", "esp32c6")
        c6_res = c6.validate({
            "platform": "esp32c6",
            "pins": [{"gpio": 4, "function": "TOUCH", "protocol_bus": "touch"}],
        })
        helpers.assert_invalid(c6_res)
        assert "RESOURCE_CONFLICT" in helpers.get_error_codes(c6_res)

        # Grounded / pull-down touch pad warns
        s3 = get_platform("esp32", "esp32s3")
        s3_pd = s3.validate({
            "platform": "esp32s3",
            "pins": [{"gpio": 4, "function": "TOUCH", "protocol_bus": "touch", "pull": "down"}],
        })
        helpers.assert_valid(s3_pd)
        assert any("GND" in w["message"] for w in s3_pd.warnings)

    def test_dac_sdm_pcnt_canfd_anacmpr_parlio_silicon_checks(self, helpers):
        # DAC unsupported on S3 (suggests SDM), fixed to 25/26 on ESP32
        s3 = get_platform("esp32", "esp32s3")
        s3_dac = s3.validate({"platform": "esp32s3", "pins": [{"gpio": 4, "function": "DAC_OUT", "protocol_bus": "dac"}]})
        helpers.assert_invalid(s3_dac)
        assert "sdm" in s3_dac.errors[0]["message"].lower()

        esp = get_platform("esp32", "esp32")
        esp_dac_bad = esp.validate({"platform": "esp32", "pins": [{"gpio": 21, "function": "DAC_OUT", "protocol_bus": "dac"}]})
        helpers.assert_invalid(esp_dac_bad)
        assert "ALT_FUNCTION" in helpers.get_error_codes(esp_dac_bad)
        esp_dac_ok = esp.validate({"platform": "esp32", "pins": [{"gpio": 25, "function": "DAC_OUT", "protocol_bus": "dac"}]})
        helpers.assert_valid(esp_dac_ok)

        # SDM on ESP32 input-only GPIO34 rejected as INPUT_ONLY; rejected on C61 as RESOURCE_CONFLICT
        esp_sdm_in = esp.validate({"platform": "esp32", "pins": [{"gpio": 34, "function": "SDM_OUT", "protocol_bus": "sdm"}]})
        helpers.assert_invalid(esp_sdm_in)
        assert "INPUT_ONLY" in helpers.get_error_codes(esp_sdm_in)

        c61 = get_platform("esp32", "esp32c61")
        for proto in ("pcnt", "rmt", "sdm", "twai", "parlio"):
            r = c61.validate({"platform": "esp32c61", "pins": [{"gpio": 4, "function": proto.upper(), "protocol_bus": proto}]})
            helpers.assert_invalid(r)
            assert "RESOURCE_CONFLICT" in helpers.get_error_codes(r)
        # C61 DOES have analog comparator on fixed pads GPIO8/9 (rejects arbitrary GPIO4)
        c61_cmpr_ok = c61.validate({"platform": "esp32c61", "pins": [{"gpio": 9, "function": "CMPR_IN", "protocol_bus": "ana_cmpr"}]})
        helpers.assert_valid(c61_cmpr_ok)
        c61_cmpr_bad = c61.validate({"platform": "esp32c61", "pins": [{"gpio": 4, "function": "CMPR_IN", "protocol_bus": "ana_cmpr"}]})
        helpers.assert_invalid(c61_cmpr_bad)
        assert "ALT_FUNCTION" in helpers.get_error_codes(c61_cmpr_bad)

        # C6 lacks analog comparator and CAN FD (including spaced "can fd")
        c6 = get_platform("esp32", "esp32c6")
        for proto in ("ana_cmpr", "can_fd", "can fd"):
            r = c6.validate({"platform": "esp32c6", "pins": [{"gpio": 4, "function": proto.upper(), "protocol_bus": proto}]})
            helpers.assert_invalid(r)
            assert "RESOURCE_CONFLICT" in helpers.get_error_codes(r)

        # C5 supports CAN FD and AnaCmpr (fixed pads GPIO8/9); H4 supports CAN FD, AnaCmpr (GPIO0-3), and 8 LEDC channels
        c5 = get_platform("esp32", "esp32c5")
        helpers.assert_valid(c5.validate({
            "platform": "esp32c5",
            "pins": [
                {"gpio": 4, "function": "TWAI_TX", "protocol_bus": "can_fd"},
                {"gpio": 5, "function": "TWAI_RX", "protocol_bus": "can_fd"},
                {"gpio": 9, "function": "CMPR_IN", "protocol_bus": "ana_cmpr"},
            ],
        }))

        # DAC/SDM with function="ANALOG_OUT" and Wi-Fi enabled must NOT falsely trigger ADC2_WIFI (I1)
        esp_dac_wifi = esp.validate({
            "platform": "esp32",
            "wifi_enabled": True,
            "pins": [{"gpio": 25, "function": "ANALOG_OUT", "protocol_bus": "dac"}],
        })
        helpers.assert_valid(esp_dac_wifi)
        assert "ADC2_WIFI" not in helpers.get_error_codes(esp_dac_wifi)
        s3_sdm_wifi = s3.validate({
            "platform": "esp32s3",
            "wifi_enabled": True,
            "pins": [{"gpio": 11, "function": "ANALOG_OUT", "protocol_bus": "sdm"}],
        })
        helpers.assert_valid(s3_sdm_wifi)
        assert "ADC2_WIFI" not in helpers.get_error_codes(s3_sdm_wifi)

        # Normalized protocol_bus checks: padded " i2c " / "1-wire" cannot bypass INPUT_ONLY, DIRECT_CONFLICT, MISSING_PULLUP, or categorization
        esp_i2c_in = esp.validate({"platform": "esp32", "pins": [{"gpio": 34, "function": "I2C_SDA", "protocol_bus": " i2c "}]})
        helpers.assert_invalid(esp_i2c_in)
        assert "INPUT_ONLY" in helpers.get_error_codes(esp_i2c_in)

        esp_ow_in = esp.validate({"platform": "esp32", "pins": [{"gpio": 34, "function": "DQ", "protocol_bus": "1-wire"}]})
        helpers.assert_invalid(esp_ow_in)
        assert "INPUT_ONLY" in helpers.get_error_codes(esp_ow_in)

        # Shared 1-wire bus with hyphenated "1-wire" shares cleanly, warns pull-up, and categorizes as onewire
        ow_shared = esp.validate({
            "platform": "esp32",
            "pins": [
                {"gpio": 4, "function": "DQ", "protocol_bus": "1-wire", "device": "DS18B20_A"},
                {"gpio": 4, "function": "DQ", "protocol_bus": "1wire", "device": "DS18B20_B"},
            ],
        })
        helpers.assert_valid(ow_shared)
        assert "MISSING_PULLUP" in helpers.get_warning_codes(ow_shared)
        ow_ard = esp.generate_code({
            "platform": "esp32",
            "pins": [{"gpio": 4, "function": "DQ", "protocol_bus": "1-wire", "device": "DS18B20"}],
        }, "arduino")
        assert "#include <OneWire.h>" in ow_ard

        # RMT pin named PWM_OUT does NOT count against LEDC channel limit on C3 (max 6)
        c3 = get_platform("esp32", "esp32c3")
        c3_rmt_pwm = c3.validate({
            "platform": "esp32c3",
            "pins": [
                {"gpio": g, "function": f"PWM_{i}", "protocol_bus": " pwm "}
                for i, g in enumerate([0, 1, 2, 3, 4, 6])
            ] + [{"gpio": 7, "function": "PWM_OUT", "protocol_bus": "rmt"}],
        })
        helpers.assert_valid(c3_rmt_pwm)
        assert "RESOURCE_CONFLICT" not in helpers.get_warning_codes(c3_rmt_pwm)

        # Bare protocol_bus="usb" stays consistent (does not emit usb_host.h without VBUS warning; advises explicit usb_host/usb_device)
        s2 = get_platform("esp32", "esp32s2")
        s2_usb_assign = {
            "platform": "esp32s2",
            "pins": [
                {"gpio": 19, "function": "USB_DM", "protocol_bus": "usb"},
                {"gpio": 20, "function": "USB_DP", "protocol_bus": "usb"},
            ],
        }
        s2_usb_cfg = s2.generate_config(s2_usb_assign)
        assert any('protocol_bus="usb_host"' in ln for ln in s2_usb_cfg.config_lines)
        s2_usb_idf = s2.generate_code(s2_usb_assign, "espidf")
        assert '#include "usb/usb_host.h"' not in s2_usb_idf
        assert 'protocol_bus="usb_host"' in s2_usb_idf

        # RMT WS2812/RMT_OUT on input-only ESP32 GPIO34 rejected as INPUT_ONLY (M4)
        for fn in ("WS2812_DATA", "RMT_OUT"):
            r_in = esp.validate({"platform": "esp32", "pins": [{"gpio": 34, "function": fn, "protocol_bus": "rmt"}]})
            helpers.assert_invalid(r_in)
            assert "INPUT_ONLY" in helpers.get_error_codes(r_in)

        h4 = get_platform("esp32", "esp32h4")
        assert h4._get_max_pwm_channels() == 8
        helpers.assert_valid(h4.validate({
            "platform": "esp32h4",
            "pins": [{"gpio": 4, "function": "TWAI_TX", "protocol_bus": "can_fd"}],
        }))

        # C3 lacks PCNT (with knob hint)
        c3_pcnt = c3.validate({"platform": "esp32c3", "pins": [{"gpio": 4, "function": "ENC_A", "protocol_bus": "pcnt"}]})
        helpers.assert_invalid(c3_pcnt)
        assert "espressif/knob" in c3_pcnt.errors[0]["message"]

    def test_generate_config_and_code_protect_peripheral_owned_pins(self, tmp_path):
        s3 = get_platform("esp32", "esp32s3")
        assignment = {
            "platform": "esp32s3",
            "pins": [
                {"gpio": 19, "function": "USB_DM", "protocol_bus": "usb_host", "device": "USB_KB"},
                {"gpio": 20, "function": "USB_DP", "protocol_bus": "usb_host", "device": "USB_KB"},
                {"gpio": 4, "function": "TOUCH_PAD", "protocol_bus": "touch", "device": "Button"},
                {"gpio": 5, "function": "SDM_OUT", "protocol_bus": "sdm", "device": "AnalogOut"},
                {"gpio": 6, "function": "TWAI_TX", "protocol_bus": "twai", "device": "CAN"},
            ],
        }
        cfg = s3.generate_config(assignment)
        req_line = next(line for line in cfg.config_lines if "CMakeLists.txt REQUIRES:" in line)
        for comp in ("usb", "esp_driver_touch_sens", "esp_driver_sdm", "esp_driver_twai"):
            assert comp in req_line
        assert any('idf.py add-dependency "espressif/usb"' in ln for ln in cfg.config_lines)
        notes_blob = "\n".join(cfg.wiring_notes)
        assert "5V VBUS" in notes_blob
        assert "ESD resistor" in notes_blob
        assert "RC low-pass filter" in notes_blob
        assert "CAN transceiver" in notes_blob

        # B1 regression: generate_code() must NEVER emit executable gpio_config()/pinMode()/digitalRead()/digitalWrite()
        # on USB-OTG, Touch, SDM, or TWAI pins, and must emit descriptive symbols + modern IDF headers!
        idf_code = s3.generate_code(assignment, "espidf")
        idf_exec = "\n".join(ln for ln in idf_code.splitlines() if not ln.lstrip().startswith("//"))
        assert "gpio_config(" not in idf_exec
        assert "gpio_set_level(" not in idf_exec
        assert '#include "usb/usb_host.h"' in idf_code
        assert "espressif/usb" in idf_code
        assert '#include "driver/touch_sens.h"' in idf_code
        assert '#include "driver/sdm.h"' in idf_code
        assert '#include "esp_twai.h"' in idf_code
        assert "USB_KB_USB_DM_PIN" in idf_code
        assert "USB_KB_USB_DP_PIN" in idf_code
        assert "CAN_TWAI_TX_PIN" in idf_code

        ard_code = s3.generate_code(assignment, "arduino")
        ard_exec = "\n".join(ln for ln in ard_code.splitlines() if not ln.lstrip().startswith("//"))
        assert "pinMode(" not in ard_exec
        assert "digitalRead(" not in ard_exec
        assert "digitalWrite(" not in ard_exec
        assert "USB_KB_USB_DM_PIN" in ard_code
        assert "USB_KB_USB_DP_PIN" in ard_code

        # M6 regression: UTF-8 JSON file with non-ASCII characters (Ω, —) loads cleanly via CLI
        utf8_file = tmp_path / "utf8_pinmap.json"
        utf8_file.write_text(json.dumps({
            "platform": "esp32s3",
            "pins": [{"gpio": 4, "function": "TOUCH_PAD", "protocol_bus": "touch", "notes": "470Ω ESD — touch pad"}],
        }), encoding="utf-8")
        vp = subprocess.run(
            [sys.executable, str(SCRIPTS_DIR / "validate_pinmap.py"), str(utf8_file)],
            text=True, capture_output=True, check=False,
        )
        assert vp.returncode == 0, vp.stderr
        gp = subprocess.run(
            [sys.executable, str(SCRIPTS_DIR / "generate_config.py"), str(utf8_file), "--framework", "espidf"],
            text=True, capture_output=True, check=False,
        )
        assert gp.returncode == 0, gp.stderr
