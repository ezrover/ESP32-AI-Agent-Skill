"""
Tests for expanded 2026 ESP32 variants (C2, C5, C61, H2, H4, P4),
PSRAM safety checks (ESP32 WROVER/N16R8, S3 Octal PSRAM GPIO33-37, C5 GPIO15, C61 GPIO14),
ESP32-C6 GPIO30 flash protection, ESP32-S3 GPIO46 bidirectional support,
ESP32-C3 GPIO5 ADC2 Errata ADC-183, and modern ESP-IDF v5.5/v6.0 code generation.
"""

import json
import re
import subprocess
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).parent.parent
SCRIPTS_DIR = REPO_ROOT / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from helpers import validate_cpp_braces  # noqa: E402
from platforms import SUPPORTED_VARIANTS, get_platform  # noqa: E402


class TestExpandedVariantSupport:
    """Verify all 11 ESP32 variants instantiate and validate properly."""

    @pytest.mark.parametrize("variant", [
        "esp32", "esp32s2", "esp32s3",
        "esp32c2", "esp32c3", "esp32c5", "esp32c6", "esp32c61",
        "esp32h2", "esp32h4", "esp32p4",
    ])
    def test_all_11_variants_registered(self, variant):
        assert variant in SUPPORTED_VARIANTS
        plat = get_platform("esp32", variant)
        assert plat.variant == variant
        assert len(plat.get_all_pins()) > 0

    @pytest.mark.parametrize("raw,expected", [
        ("esp32-c5", "esp32c5"),
        ("ESP32_P4", "esp32p4"),
        ("esp32-c61", "esp32c61"),
        ("esp32-h4", "esp32h4"),
        ("esp32-h2", "esp32h2"),
        ("esp32-c2", "esp32c2"),
    ])
    def test_hyphen_underscore_normalization(self, raw, expected):
        plat = get_platform(raw)
        assert plat.variant == expected

    @pytest.mark.parametrize("variant,flash_gpio", [
        ("esp32", 6), ("esp32", 11),
        ("esp32s2", 26), ("esp32s2", 32),
        ("esp32s3", 26), ("esp32s3", 32),
        ("esp32c2", 12), ("esp32c2", 17),
        ("esp32c3", 12), ("esp32c3", 17),
        ("esp32c5", 16), ("esp32c5", 22),
        ("esp32c6", 24), ("esp32c6", 30),  # GPIO30 = SPID on C6
        ("esp32c61", 15), ("esp32c61", 21),
        ("esp32h2", 15), ("esp32h2", 21),
    ])
    def test_variant_flash_pin_ranges_blocked(self, variant, flash_gpio, helpers):
        plat = get_platform("esp32", variant)
        assignment = {
            "platform": variant,
            "variant": variant,
            "pins": [{"gpio": flash_gpio, "function": "OUTPUT", "protocol_bus": "gpio"}],
        }
        result = plat.validate(assignment)
        helpers.assert_invalid(result)
        assert "FLASH_PIN" in helpers.get_error_codes(result)

    def test_esp32p4_dedicated_flash_pads_and_55_gpios(self, helpers):
        plat = get_platform("esp32", "esp32p4")
        assert len(plat.get_all_pins()) == 55
        assignment = {
            "platform": "esp32p4",
            "variant": "esp32p4",
            "pins": [
                {"gpio": 6, "function": "OUTPUT", "protocol_bus": "gpio", "device": "LED"},
                {"gpio": 54, "function": "ADC_IN", "protocol_bus": "adc", "device": "Sensor"},
            ],
        }
        result = plat.validate(assignment)
        helpers.assert_valid(result)
        assert "FLASH_PIN" not in helpers.get_error_codes(result)

        # GPIO55 is out of range (valid 0-54)
        bad = {"platform": "esp32p4", "pins": [{"gpio": 55, "function": "OUTPUT"}]}
        bad_res = plat.validate(bad)
        helpers.assert_invalid(bad_res)
        assert "INVALID_GPIO" in helpers.get_error_codes(bad_res)

    @pytest.mark.parametrize("variant,strap_gpio", [
        ("esp32", 15),
        ("esp32s2", 0), ("esp32s2", 45), ("esp32s2", 46),
        ("esp32c2", 8), ("esp32c2", 9),
        ("esp32c3", 2), ("esp32c3", 9),
        ("esp32c5", 2), ("esp32c5", 7), ("esp32c5", 28),
        ("esp32c6", 4), ("esp32c6", 15),
        ("esp32c61", 3), ("esp32c61", 9),
        ("esp32h2", 8), ("esp32h2", 25),
        ("esp32h4", 13), ("esp32h4", 14),
        ("esp32p4", 34), ("esp32p4", 38),
    ])
    def test_new_variant_strapping_warnings(self, variant, strap_gpio, helpers):
        plat = get_platform("esp32", variant)
        assignment = {
            "platform": variant,
            "variant": variant,
            "pins": [{"gpio": strap_gpio, "function": "INPUT", "protocol_bus": "gpio"}],
        }
        result = plat.validate(assignment)
        helpers.assert_valid(result)
        assert "STRAPPING_PIN" in helpers.get_warning_codes(result)

    @pytest.mark.parametrize("variant,expected_count", [("esp32s2", 43), ("esp32s3", 45)])
    @pytest.mark.parametrize("gap_gpio", [22, 23, 24, 25])
    def test_s2_s3_non_existent_gpio_gaps_rejected(self, variant, expected_count, gap_gpio, helpers):
        plat = get_platform("esp32", variant)
        assert len(plat.get_all_pins()) == expected_count
        with pytest.raises(ValueError, match="silicon GPIO gap"):
            plat.get_pin(gap_gpio)
        res = plat.validate({"platform": variant, "pins": [{"gpio": gap_gpio, "function": "OUTPUT"}]})
        helpers.assert_invalid(res)
        assert "INVALID_GPIO" in helpers.get_error_codes(res)

    def test_esp32c2_gpio11_warning_and_esp32h4_advisory_and_s2_dac(self, helpers):
        c2 = get_platform("esp32", "esp32c2")
        assert c2.get_pin(11).usability == "restricted"
        c2_res = c2.validate({"platform": "esp32c2", "pins": [{"gpio": 11, "function": "OUTPUT"}]})
        helpers.assert_valid(c2_res)
        assert "RESERVED_PIN" in helpers.get_warning_codes(c2_res)

        h4 = get_platform("esp32", "esp32h4")
        h4_res = h4.validate({"platform": "esp32h4", "pins": [{"gpio": 2, "function": "OUTPUT"}]})
        helpers.assert_valid(h4_res)
        assert "RESERVED_PIN" in helpers.get_warning_codes(h4_res)

        s2 = get_platform("esp32", "esp32s2")
        assert s2.get_pin(17).dac_channel == "DAC1"
        assert s2.get_pin(18).dac_channel == "DAC2"

    def test_esp32s3_gpio46_bidirectional_vs_s2_input_only(self, helpers):
        # ESP32-S3 GPIO46 is bidirectional (I/O/T) strapping pin — output allowed with strapping warning
        s3 = get_platform("esp32", "esp32s3")
        s3_res = s3.validate({
            "platform": "esp32s3",
            "pins": [{"gpio": 46, "function": "OUTPUT", "protocol_bus": "gpio", "device": "LCD_HSYNC"}],
        })
        helpers.assert_valid(s3_res)
        assert "STRAPPING_PIN" in helpers.get_warning_codes(s3_res)
        assert "INPUT_ONLY" not in helpers.get_error_codes(s3_res)

        # ESP32-S2 GPIO46 is strictly input-only — output rejected
        s2 = get_platform("esp32", "esp32s2")
        s2_res = s2.validate({
            "platform": "esp32s2",
            "pins": [{"gpio": 46, "function": "OUTPUT", "protocol_bus": "gpio"}],
        })
        helpers.assert_invalid(s2_res)
        assert "INPUT_ONLY" in helpers.get_error_codes(s2_res)

    def test_esp32c61_uart0_tx11_rx10_and_disjoint_defaults(self):
        c61 = get_platform("esp32", "esp32c61")
        assert c61.get_peripheral_group("UART0").pins == {"TX": 11, "RX": 10}
        spi_pins = set(c61.get_peripheral_group("SPI2").pins.values())
        i2c_pins = set(c61.get_peripheral_group("I2C").pins.values())
        assert spi_pins.isdisjoint(i2c_pins)

        p4 = get_platform("esp32", "esp32p4")
        p4_spi = set(p4.get_peripheral_group("SPI2").pins.values())
        p4_i2c = set(p4.get_peripheral_group("I2C").pins.values())
        assert p4_spi.isdisjoint(p4_i2c)

    @pytest.mark.parametrize("variant,adc_gpio", [
        ("esp32c2", 2),
        ("esp32c5", 4),
        ("esp32c61", 3),
        ("esp32p4", 20),
    ])
    def test_no_adc2_wifi_conflict_on_modern_riscv_variants(self, variant, adc_gpio, helpers):
        plat = get_platform("esp32", variant)
        assignment = {
            "platform": variant,
            "variant": variant,
            "wifi_enabled": True,
            "pins": [{"gpio": adc_gpio, "function": "ADC_IN", "protocol_bus": "adc"}],
        }
        result = plat.validate(assignment)
        helpers.assert_valid(result)
        assert "ADC2_WIFI" not in helpers.get_error_codes(result)

    @pytest.mark.parametrize("variant", ["esp32h2", "esp32h4"])
    def test_no_wifi_variants_warn_when_wifi_enabled(self, variant, helpers):
        plat = get_platform("esp32", variant)
        assignment = {
            "platform": variant,
            "variant": variant,
            "wifi_enabled": True,
            "pins": [{"gpio": 2, "function": "ADC_IN", "protocol_bus": "adc"}],
        }
        result = plat.validate(assignment)
        helpers.assert_valid(result)
        assert "RESOURCE_CONFLICT" in helpers.get_warning_codes(result)
        cfg = plat.generate_config(assignment)
        assert not any("CONFIG_ESP_WIFI_ENABLED=y" in line for line in cfg.config_lines)

    def test_esp32c3_adc2_gpio5_errata_and_wifi_conflict(self, helpers):
        plat = get_platform("esp32", "esp32c3")
        # With WiFi: error
        bad = {
            "platform": "esp32c3",
            "variant": "esp32c3",
            "wifi_enabled": True,
            "pins": [{"gpio": 5, "function": "ADC_IN", "protocol_bus": "adc"}],
        }
        bad_res = plat.validate(bad)
        helpers.assert_invalid(bad_res)
        assert "ADC2_WIFI" in helpers.get_error_codes(bad_res)

        # Without WiFi: warning + safe codegen (no crashing ADC_UNIT_2 init)
        warn_only = {
            "platform": "esp32c3",
            "variant": "esp32c3",
            "wifi_enabled": False,
            "pins": [{"gpio": 5, "function": "ADC_IN", "protocol_bus": "adc"}],
        }
        warn_res = plat.validate(warn_only)
        helpers.assert_valid(warn_res)
        assert "ADC2_WIFI" in helpers.get_warning_codes(warn_res)
        code = plat.generate_code(warn_only, "espidf")
        assert "ADC_UNIT_2" not in code
        assert "CONFIG_ADC_ONESHOT_FORCE_USE_ADC2_ON_C3" in code

        # GPIO4 = ADC1_CH4 is safe with WiFi
        good = {
            "platform": "esp32c3",
            "variant": "esp32c3",
            "wifi_enabled": True,
            "pins": [{"gpio": 4, "function": "ADC_IN", "protocol_bus": "adc"}],
        }
        good_res = plat.validate(good)
        helpers.assert_valid(good_res)
        assert "ADC2_WIFI" not in helpers.get_error_codes(good_res)


class TestPsramProtection:
    """Verify PSRAM pin protection across ESP32, S3, C5, and C61."""

    @pytest.mark.parametrize("gpio", range(33, 38))
    @pytest.mark.parametrize("module_alias,expect_blocked", [
        ("N4R8", True), ("N8R8", True), ("N16R8", True), ("OCTAL_PSRAM", True),
        ("WROOM", False), ("N8R2", False), ("N16R2", False), ("QUAD_PSRAM", False),
    ])
    def test_s3_psram_gpio33_37_policy(self, gpio, module_alias, expect_blocked, helpers):
        plat = get_platform("esp32s3", "esp32s3", module_alias)
        assignment = {
            "platform": "esp32s3",
            "variant": "esp32s3",
            "module": module_alias,
            "pins": [{"gpio": gpio, "function": "OUTPUT", "protocol_bus": "gpio", "device": "LED"}],
        }
        result = plat.validate(assignment)
        if expect_blocked:
            helpers.assert_invalid(result)
            assert "PSRAM_PIN" in helpers.get_error_codes(result)
        else:
            helpers.assert_valid(result)
            assert "PSRAM_PIN" not in helpers.get_error_codes(result)

    def test_derived_psram_wiring_notes(self):
        for variant, module, expected_pins in [
            ("esp32s3", "N16R8", ["GPIO33", "GPIO34", "GPIO35", "GPIO36", "GPIO37"]),
            ("esp32c5", "N8R2", ["GPIO15"]),
            ("esp32c61", "N8R2", ["GPIO14"]),
        ]:
            plat = get_platform(variant, variant, module)
            cfg = plat.generate_config({
                "platform": variant, "module": module,
                "pins": [{"gpio": 4, "function": "OUTPUT", "protocol_bus": "gpio"}],
            })
            psram_notes = [note for note in cfg.wiring_notes if "reserved for PSRAM" in note]
            assert psram_notes, f"Expected PSRAM wiring note for {variant} {module}"
            for expected_pin in expected_pins:
                assert any(expected_pin in note for note in psram_notes)

        # WROOM modules must NOT claim PSRAM pins are reserved
        for variant in ("esp32s3", "esp32c5", "esp32c61"):
            plat = get_platform(variant, variant, "WROOM")
            cfg = plat.generate_config({
                "platform": variant, "module": "WROOM",
                "pins": [{"gpio": 4, "function": "OUTPUT", "protocol_bus": "gpio"}],
            })
            assert not any("reserved for PSRAM" in note for note in cfg.wiring_notes)

    @pytest.mark.parametrize("module_alias", ["N8R2", "N8R4", "N16R4", "N16R8", "WROVER"])
    def test_c5_any_psram_alias_blocks_gpio15(self, module_alias, helpers):
        plat = get_platform("esp32c5", "esp32c5", module_alias)
        assignment = {
            "platform": "esp32c5",
            "variant": "esp32c5",
            "module": module_alias,
            "pins": [{"gpio": 15, "function": "OUTPUT", "protocol_bus": "gpio"}],
        }
        result = plat.validate(assignment)
        helpers.assert_invalid(result)
        assert "PSRAM_PIN" in helpers.get_error_codes(result)

    def test_c61_psram_blocks_gpio14(self, helpers):
        plat = get_platform("esp32c61", "esp32c61", "N8R2")
        assignment = {
            "platform": "esp32c61",
            "variant": "esp32c61",
            "module": "N8R2",
            "pins": [{"gpio": 14, "function": "OUTPUT", "protocol_bus": "gpio"}],
        }
        result = plat.validate(assignment)
        helpers.assert_invalid(result)
        assert "PSRAM_PIN" in helpers.get_error_codes(result)

    @pytest.mark.parametrize("variant,gpio", [
        ("esp32c5", 15),
        ("esp32c61", 14),
    ])
    def test_c5_and_c61_wroom_allows_psram_pin(self, variant, gpio, helpers):
        plat = get_platform(variant, variant, "WROOM")
        result = plat.validate({
            "platform": variant,
            "variant": variant,
            "module": "WROOM",
            "pins": [{"gpio": gpio, "function": "OUTPUT", "protocol_bus": "gpio"}],
        })
        helpers.assert_valid(result)
        assert "PSRAM_PIN" not in helpers.get_error_codes(result)

    def test_base_esp32_n16r8_blocks_psram_and_unbonded_pins(self, helpers):
        plat = get_platform("esp32", "esp32", "N16R8")
        # GPIO16/17 PSRAM blocked
        psram_res = plat.validate({
            "platform": "esp32",
            "module": "N16R8",
            "pins": [{"gpio": 16, "function": "OUTPUT", "protocol_bus": "gpio"}],
        })
        helpers.assert_invalid(psram_res)
        assert "PSRAM_PIN" in helpers.get_error_codes(psram_res)

        # Unbonded GPIO20/37 still blocked
        unbonded_res = plat.validate({
            "platform": "esp32",
            "module": "N16R8",
            "pins": [{"gpio": 20, "function": "OUTPUT", "protocol_bus": "gpio"}],
        })
        helpers.assert_invalid(unbonded_res)
        assert "RESERVED_PIN" in helpers.get_error_codes(unbonded_res)


class TestModernEspIdf6Codegen:
    """Verify ESP-IDF generated code uses valid modern v5.5/v6.0 APIs."""

    def test_espidf_i2c_and_adc_use_valid_v6_drivers(self):
        plat = get_platform("esp32", "esp32s3", "N16R8")
        assignment = {
            "platform": "esp32s3",
            "variant": "esp32s3",
            "module": "N16R8",
            "wifi_enabled": True,
            "pins": [
                {"gpio": 8, "function": "I2C_SDA", "protocol_bus": "i2c", "device": "BME280", "pull": "external_up", "speed_hz": 400000},
                {"gpio": 9, "function": "I2C_SCL", "protocol_bus": "i2c", "device": "BME280", "pull": "external_up", "speed_hz": 400000},
                {"gpio": 4, "function": "ADC_IN", "protocol_bus": "adc", "device": "Battery"},
            ],
        }
        code = plat.generate_code(assignment, "espidf")
        assert validate_cpp_braces(code)

        # Modern v5.5/v6.0 headers, exact types, and device speed wiring
        assert '#include "freertos/FreeRTOS.h"' in code
        assert '#include "freertos/task.h"' in code
        assert '#include "driver/i2c_master.h"' in code
        assert "i2c_new_master_bus(" in code
        assert "static i2c_master_dev_handle_t dev_bme280_handle = NULL;" in code
        assert "i2c_master_bus_add_device(" in code
        assert "#define I2C_MASTER_FREQ   400000" in code
        assert ".scl_speed_hz = I2C_MASTER_FREQ" in code
        assert '#include "esp_adc/adc_oneshot.h"' in code
        assert "adc_oneshot_unit_init_cfg_t" in code
        assert "adc_oneshot_unit_init_config_t" not in code
        assert "ADC_RTC_CLK_SRC_DEFAULT" not in code
        assert "adc_oneshot_new_unit(" in code
        assert "adc_oneshot_config_channel(" in code
        assert "ADC_ATTEN_DB_12" in code

        # Legacy drivers must NOT be emitted
        assert '#include "driver/i2c.h"' not in code
        assert "i2c_param_config(" not in code
        assert '#include "driver/adc.h"' not in code
        assert "adc1_config_width(" not in code
        assert "ADC_ATTEN_DB_11" not in code

        # Exact CMakeLists.txt REQUIRES line assertion
        cfg = plat.generate_config(assignment)
        req_lines = [line for line in cfg.config_lines if "CMakeLists.txt REQUIRES:" in line]
        assert len(req_lines) == 1
        req_tokens = req_lines[0].split("REQUIRES:")[1].split()
        assert "esp_driver_gpio" in req_tokens
        assert "esp_driver_i2c" in req_tokens
        assert "esp_adc" in req_tokens

    @pytest.mark.parametrize("variant,sda,scl,adc_pin", [
        ("esp32c2", 6, 7, 1),
        ("esp32c3", 6, 7, 2),
        ("esp32c5", 4, 5, 2),
        ("esp32c6", 21, 22, 2),
        ("esp32c61", 22, 23, 1),
        ("esp32h2", 10, 11, 2),
        ("esp32h4", 10, 11, 2),
        ("esp32p4", 7, 8, 16),
    ])
    def test_riscv_variants_generate_valid_arduino_and_espidf(self, variant, sda, scl, adc_pin):
        plat = get_platform("esp32", variant)
        assignment = {
            "platform": variant,
            "variant": variant,
            "pins": [
                {"gpio": sda, "function": "I2C_SDA", "protocol_bus": "i2c", "device": "Sensor", "pull": "external_up"},
                {"gpio": scl, "function": "I2C_SCL", "protocol_bus": "i2c", "device": "Sensor", "pull": "external_up"},
                {"gpio": adc_pin, "function": "ADC_IN", "protocol_bus": "adc", "device": "Pot"},
            ],
        }
        arduino_code = plat.generate_code(assignment, "arduino")
        espidf_code = plat.generate_code(assignment, "espidf")
        assert validate_cpp_braces(arduino_code)
        assert validate_cpp_braces(espidf_code)
        assert "Wire.begin(" in arduino_code
        assert "i2c_new_master_bus(" in espidf_code
        if variant == "esp32h4":
            assert "verify ADC channel mapping" in espidf_code
        else:
            assert "adc_oneshot_unit_init_cfg_t" in espidf_code
            assert "adc_oneshot_new_unit(" in espidf_code

    def test_espidf_and_arduino_i2c_multi_device_speeds_dedup_and_sanitization(self):
        plat = get_platform("esp32", "esp32s3")
        # Multi-device with distinct speeds (RTC=50kHz != 100kHz fallback), speedless device,
        # case-insensitive duplicate name, and comment-injection attempts (**//, newline, trailing \)
        multi = {
            "platform": "esp32s3",
            "pins": [
                {"gpio": 8, "function": "I2C_SDA", "protocol_bus": "i2c", "device": "BME280", "speed_hz": 400000, "pull": "external_up"},
                {"gpio": 9, "function": "I2C_SCL", "protocol_bus": "i2c", "device": "bme280", "speed_hz": 400000, "pull": "external_up"},
                {"gpio": 8, "function": "I2C_SDA", "protocol_bus": "i2c", "device": "RTC", "speed_hz": 50000, "pull": "external_up"},
                {"gpio": 9, "function": "I2C_SCL", "protocol_bus": "i2c", "device": "RTC", "speed_hz": 50000, "pull": "external_up"},
                {"gpio": 8, "function": "I2C_SDA", "protocol_bus": "i2c", "device": "EEPROM**//\n// injected\\", "pull": "external_up"},
            ],
        }
        code = plat.generate_code(multi, "espidf")
        assert validate_cpp_braces(code)
        assert code.count("static i2c_master_dev_handle_t dev_bme280_handle") == 1
        assert code.count("#define BME280_I2C_SDA_PIN GPIO_NUM_8") == 1
        assert re.search(r"dev_bme280_cfg = \{[^}]*\.scl_speed_hz = 400000,", code)
        assert re.search(r"dev_rtc_cfg = \{[^}]*\.scl_speed_hz = 50000,", code)
        # Speedless device next to 400kHz device stays at safe 100kHz default
        assert re.search(r"dev_eeprom_injected_cfg = \{[^}]*\.scl_speed_hz = 100000,", code)
        # No premature block-comment close, newline injection, or trailing line-splice backslash
        header_end = code.index(" */")
        assert "*/" not in code[:header_end]
        assert "\n// injected" not in code
        assert not any(line.rstrip().endswith("\\") for line in code.splitlines())

        # Arduino shared-bus pin definitions, _ADDR dedup, and minimum bus clock speed
        ard = plat.generate_code(multi, "arduino")
        assert validate_cpp_braces(ard)
        pin_defs = re.findall(r"const int (\w+_PIN) =", ard)
        assert len(pin_defs) == len(set(pin_defs))
        assert ard.count("const uint8_t BME280_ADDR =") == 1
        assert "Wire.setClock(50000);" in ard
        assert "\n// injected" not in ard
        assert not any(line.rstrip().endswith("\\") for line in ard.splitlines())

        # Arduino multi-device bus with 400kHz + speedless second device must cap at 100kHz
        mixed_speedless = {
            "platform": "esp32s3",
            "pins": [
                {"gpio": 8, "function": "I2C_SDA", "protocol_bus": "i2c", "device": "BME280", "speed_hz": 400000, "pull": "external_up"},
                {"gpio": 9, "function": "I2C_SCL", "protocol_bus": "i2c", "device": "BME280", "speed_hz": 400000, "pull": "external_up"},
                {"gpio": 8, "function": "I2C_SDA", "protocol_bus": "i2c", "device": "EEPROM", "pull": "external_up"},
            ],
        }
        assert "Wire.setClock(100000);" in plat.generate_code(mixed_speedless, "arduino")

        # Same device with SDA=400kHz and SCL=100kHz uses lowest speed (100kHz) in both frameworks
        split_dev_speed = {
            "platform": "esp32s3",
            "pins": [
                {"gpio": 8, "function": "I2C_SDA", "protocol_bus": "i2c", "device": "Sensor", "speed_hz": 400000, "pull": "external_up"},
                {"gpio": 9, "function": "I2C_SCL", "protocol_bus": "i2c", "device": "Sensor", "speed_hz": 100000, "pull": "external_up"},
            ],
        }
        assert re.search(r"dev_sensor_cfg = \{[^}]*\.scl_speed_hz = 100000,", plat.generate_code(split_dev_speed, "espidf"))
        assert "Wire.setClock(100000);" in plat.generate_code(split_dev_speed, "arduino")

        # Single-device I2C: device speed (50kHz != 100kHz fallback) overrides earlier device-less pin speed
        single_override = {
            "platform": "esp32s3",
            "pins": [
                {"gpio": 8, "function": "I2C_SDA", "protocol_bus": "i2c", "speed_hz": 400000, "pull": "external_up"},
                {"gpio": 9, "function": "I2C_SCL", "protocol_bus": "i2c", "device": "Sensor", "speed_hz": 50000, "pull": "external_up"},
            ],
        }
        so_code = plat.generate_code(single_override, "espidf")
        assert re.search(r"dev_sensor_cfg = \{[^}]*\.scl_speed_hz = 50000,", so_code)

        # Single-device I2C: speedless named device inherits bus I2C_MASTER_FREQ from device-less pin
        single_inherit = {
            "platform": "esp32s3",
            "pins": [
                {"gpio": 8, "function": "I2C_SDA", "protocol_bus": "i2c", "device": "BME280", "pull": "external_up"},
                {"gpio": 9, "function": "I2C_SCL", "protocol_bus": "i2c", "speed_hz": 400000, "pull": "external_up"},
            ],
        }
        si_code = plat.generate_code(single_inherit, "espidf")
        assert "#define I2C_MASTER_FREQ   400000" in si_code
        assert re.search(r"dev_bme280_cfg = \{[^}]*\.scl_speed_hz = I2C_MASTER_FREQ,", si_code)

        # Device-less I2C emits guidance referencing I2C_MASTER_FREQ
        deviceless = {
            "platform": "esp32s3",
            "pins": [
                {"gpio": 8, "function": "I2C_SDA", "protocol_bus": "i2c", "speed_hz": 400000, "pull": "external_up"},
                {"gpio": 9, "function": "I2C_SCL", "protocol_bus": "i2c", "speed_hz": 400000, "pull": "external_up"},
            ],
        }
        dl_code = plat.generate_code(deviceless, "espidf")
        assert validate_cpp_braces(dl_code)
        assert "#define I2C_MASTER_FREQ   400000" in dl_code
        assert "i2c_master_bus_add_device() using .scl_speed_hz = I2C_MASTER_FREQ" in dl_code

    def test_null_fields_symbol_collision_and_shared_onewire_codegen(self):
        plat = get_platform("esp32", "esp32s3")
        # Explicit None in device/notes must not crash or emit literal "None"
        null_assign = {
            "platform": "esp32s3",
            "pins": [{"gpio": 4, "function": "OUTPUT", "protocol_bus": "gpio", "device": None, "notes": None}],
        }
        null_ard = plat.generate_code(null_assign, "arduino")
        null_idf = plat.generate_code(null_assign, "espidf")
        assert validate_cpp_braces(null_ard)
        assert validate_cpp_braces(null_idf)
        assert "None" not in null_ard
        assert "None" not in null_idf

        # Symbol collision: 'LED 5' on GPIO2, 'LED' on GPIO4, 'LED' on GPIO5 must emit all 3 GPIOs distinctly
        collision = {
            "platform": "esp32s3",
            "pins": [
                {"gpio": 2, "function": "OUTPUT", "protocol_bus": "gpio", "device": "LED 5"},
                {"gpio": 4, "function": "OUTPUT", "protocol_bus": "gpio", "device": "LED"},
                {"gpio": 5, "function": "OUTPUT", "protocol_bus": "gpio", "device": "LED"},
            ],
        }
        col_ard = plat.generate_code(collision, "arduino")
        col_idf = plat.generate_code(collision, "espidf")
        ard_defs = re.findall(r"const int (\w+_PIN) = (\d+);", col_ard)
        idf_defs = re.findall(r"#define (\w+_PIN) GPIO_NUM_(\d+)", col_idf)
        assert {int(g) for _, g in ard_defs} == {2, 4, 5}
        assert len({n for n, _ in ard_defs}) == 3
        assert {int(g) for _, g in idf_defs} == {2, 4, 5}
        assert len({n for n, _ in idf_defs}) == 3

        # Shared 1-Wire bus: two sensors on GPIO4 emit one OneWire object and one sensors.begin()
        shared_ow = {
            "platform": "esp32s3",
            "pins": [
                {"gpio": 4, "function": "1WIRE", "protocol_bus": "1wire", "device": "DS18B20_A", "pull": "external_up"},
                {"gpio": 4, "function": "1WIRE", "protocol_bus": "1wire", "device": "DS18B20_B", "pull": "external_up"},
            ],
        }
        ow_ard = plat.generate_code(shared_ow, "arduino")
        assert validate_cpp_braces(ow_ard)
        assert ow_ard.count("OneWire ") == 1
        assert ow_ard.count("sensors.begin();") == 1

        ow_idf = plat.generate_code(shared_ow, "espidf")
        assert validate_cpp_braces(ow_idf)
        assert ow_idf.count("gpio_reset_pin(") == 1

    def test_esp32p4_adc2_only_initializes_unit2_without_unused_unit1(self):
        plat = get_platform("esp32", "esp32p4")
        assignment = {
            "platform": "esp32p4",
            "variant": "esp32p4",
            "pins": [
                {"gpio": 49, "function": "ADC_IN", "protocol_bus": "adc", "device": "VoltageSense"},
            ],
        }
        code = plat.generate_code(assignment, "espidf")
        assert validate_cpp_braces(code)
        assert "ADC_UNIT_2" in code
        assert "adc2_handle" in code
        assert "ADC_UNIT_1" not in code
        assert "conflicts with active WiFi" not in code

    def test_esp32_10_pwm_channels_uses_high_speed_mode_not_channel_8(self):
        plat = get_platform("esp32", "esp32")
        gpios = [4, 13, 14, 16, 17, 18, 19, 21, 22, 23]
        assignment = {
            "platform": "esp32",
            "pins": [
                {"gpio": g, "function": f"PWM_{i}", "protocol_bus": "pwm", "device": f"Ch{i}"}
                for i, g in enumerate(gpios)
            ],
        }
        code = plat.generate_code(assignment, "espidf")
        assert validate_cpp_braces(code)
        assert "LEDC_CHANNEL_8" not in code
        assert "ledc_timer_config(&ledc_hs_timer);" in code
        assert "LEDC_HIGH_SPEED_MODE" in code
        assert "LEDC_LOW_SPEED_MODE" in code


class TestCliScriptsEndToEnd:
    """Smoke-test validate_pinmap.py and generate_config.py CLIs directly."""

    def test_cli_validate_and_generate_esp32p4_json_and_text(self):
        payload = json.dumps({
            "platform": "esp32-p4",
            "pins": [
                {"gpio": 7, "function": "I2C_SDA", "protocol_bus": "i2c", "device": "GT911", "pull": "external_up"},
                {"gpio": 8, "function": "I2C_SCL", "protocol_bus": "i2c", "device": "GT911", "pull": "external_up"},
            ],
        })
        val_proc = subprocess.run(
            [sys.executable, str(SCRIPTS_DIR / "validate_pinmap.py"), "--format", "json"],
            input=payload, text=True, capture_output=True, check=False,
        )
        assert val_proc.returncode == 0, val_proc.stderr
        val_data = json.loads(val_proc.stdout)
        assert val_data["valid"] is True

        gen_proc = subprocess.run(
            [sys.executable, str(SCRIPTS_DIR / "generate_config.py"), "--framework", "espidf", "--format", "json"],
            input=payload, text=True, capture_output=True, check=False,
        )
        assert gen_proc.returncode == 0, gen_proc.stderr
        gen_data = json.loads(gen_proc.stdout)
        assert "i2c_new_master_bus(" in gen_data["init_code"]

        # Text format also prints Configuration Notes including CMakeLists.txt REQUIRES
        text_proc = subprocess.run(
            [sys.executable, str(SCRIPTS_DIR / "generate_config.py"), "--framework", "espidf", "--format", "text"],
            input=payload, text=True, capture_output=True, check=False,
        )
        assert text_proc.returncode == 0, text_proc.stderr
        assert "--- Configuration Notes ---" in text_proc.stdout
        assert "CMakeLists.txt REQUIRES:" in text_proc.stdout

    def test_cli_validate_rejects_s3_n16r8_gpio35(self):
        payload = json.dumps({
            "platform": "esp32-s3",
            "module": "N16R8",
            "pins": [{"gpio": 35, "function": "OUTPUT", "protocol_bus": "gpio"}],
        })
        val_proc = subprocess.run(
            [sys.executable, str(SCRIPTS_DIR / "validate_pinmap.py"), "--format", "json"],
            input=payload, text=True, capture_output=True, check=False,
        )
        assert val_proc.returncode == 1
        val_data = json.loads(val_proc.stdout)
        assert val_data["valid"] is False
        assert any(e["code"] == "PSRAM_PIN" for e in val_data["errors"])

    def test_cli_generate_json_includes_validation_warnings_for_esp32h4(self):
        payload = json.dumps({
            "platform": "esp32h4",
            "pins": [{"gpio": 2, "function": "OUTPUT", "protocol_bus": "gpio"}],
        })
        gen_proc = subprocess.run(
            [sys.executable, str(SCRIPTS_DIR / "generate_config.py"), "--framework", "espidf", "--format", "json"],
            input=payload, text=True, capture_output=True, check=False,
        )
        assert gen_proc.returncode == 0, gen_proc.stderr
        gen_data = json.loads(gen_proc.stdout)
        assert any(w.get("code") == "RESERVED_PIN" for w in gen_data.get("validation_warnings", []))

        text_proc = subprocess.run(
            [sys.executable, str(SCRIPTS_DIR / "generate_config.py"), "--framework", "espidf", "--format", "text"],
            input=payload, text=True, capture_output=True, check=False,
        )
        assert text_proc.returncode == 0, text_proc.stderr
        assert "--- Validation Warnings ---" in text_proc.stdout
        assert "ESP32-H4 flash SPI" in text_proc.stdout
