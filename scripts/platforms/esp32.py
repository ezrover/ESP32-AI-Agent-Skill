"""
ESP32 platform implementation for GPIO configuration.

This module provides the concrete Esp32Platform class that implements the
Platform ABC for ESP32 GPIO validation and code generation.

Supports variants (11):
    esp32, esp32s2, esp32s3, esp32c2, esp32c3, esp32c5,
    esp32c6, esp32c61, esp32h2, esp32h4, esp32p4
Supports modules:
    WROOM (flash / quad PSRAM), WROVER (ESP32 PSRAM), OCTAL_PSRAM (ESP32-S3 N8R8/N16R8)

Generated ESP-IDF code targets modern ESP-IDF v5.5 LTS & v6.0 driver APIs
(driver/i2c_master.h, esp_adc/adc_oneshot.h, explicit CMake component hints).

Python 3.9+ compatible. Uses only standard library modules.
"""

import re
from typing import Any, Dict, List, Optional, Set

from .base import (
    ConflictType,
    GenerationResult,
    PeripheralGroup,
    Pin,
    Platform,
    ValidationResult,
)


# Flash SPI pins per variant (see _get_flash_pins())
_FLASH_PINS_ESP32: Set[int] = {6, 7, 8, 9, 10, 11}
_FLASH_PINS_ESP32S2: Set[int] = {26, 27, 28, 29, 30, 31, 32}
_FLASH_PINS_ESP32S3: Set[int] = {26, 27, 28, 29, 30, 31, 32}
_FLASH_PINS_ESP32C2: Set[int] = {12, 13, 14, 15, 16, 17}
_FLASH_PINS_ESP32C3: Set[int] = {12, 13, 14, 15, 16, 17}
_FLASH_PINS_ESP32C5: Set[int] = {16, 17, 18, 19, 20, 21, 22}
_FLASH_PINS_ESP32C6: Set[int] = {24, 25, 26, 27, 28, 29, 30}
_FLASH_PINS_ESP32C61: Set[int] = {15, 16, 17, 18, 19, 20, 21}
_FLASH_PINS_ESP32H2: Set[int] = {15, 16, 17, 18, 19, 20, 21}
_FLASH_PINS_ESP32H4: Set[int] = set()   # SiP-dependent; consult module datasheet
_FLASH_PINS_ESP32P4: Set[int] = set()   # Uses dedicated package flash pads

_FLASH_PINS_BY_VARIANT: Dict[str, Set[int]] = {
    "esp32": _FLASH_PINS_ESP32,
    "esp32s2": _FLASH_PINS_ESP32S2,
    "esp32s3": _FLASH_PINS_ESP32S3,
    "esp32c2": _FLASH_PINS_ESP32C2,
    "esp32c3": _FLASH_PINS_ESP32C3,
    "esp32c5": _FLASH_PINS_ESP32C5,
    "esp32c6": _FLASH_PINS_ESP32C6,
    "esp32c61": _FLASH_PINS_ESP32C61,
    "esp32h2": _FLASH_PINS_ESP32H2,
    "esp32h4": _FLASH_PINS_ESP32H4,
    "esp32p4": _FLASH_PINS_ESP32P4,
}

# Per-variant GPIO count (max GPIO number + 1)
_GPIO_COUNT: Dict[str, int] = {
    "esp32": 40,      # GPIO0-39
    "esp32s2": 47,    # GPIO0-46 (excluding silicon gap 22-25)
    "esp32s3": 49,    # GPIO0-48 (excluding silicon gap 22-25)
    "esp32c2": 21,    # GPIO0-20
    "esp32c3": 22,    # GPIO0-21
    "esp32c5": 29,    # GPIO0-28
    "esp32c6": 31,    # GPIO0-30
    "esp32c61": 30,   # GPIO0-29
    "esp32h2": 28,    # GPIO0-27
    "esp32h4": 40,    # GPIO0-39
    "esp32p4": 55,    # GPIO0-54
}

# Per-variant silicon GPIO gaps (numbers within 0..max_gpio that do not exist)
_NON_EXISTENT_GPIOS: Dict[str, Set[int]] = {
    "esp32s2": {22, 23, 24, 25},
    "esp32s3": {22, 23, 24, 25},
}

# Per-variant LEDC PWM channel limits (verified against espressif/esp-idf soc_caps.h)
_MAX_PWM_CHANNELS: Dict[str, int] = {
    "esp32": 16,      # 8 high-speed + 8 low-speed
    "esp32s2": 8,     # 8 low-speed
    "esp32s3": 8,     # 8 low-speed
    "esp32c2": 6,     # 6 low-speed
    "esp32c3": 6,     # 6 low-speed
    "esp32c5": 6,     # 6 low-speed
    "esp32c6": 6,     # 6 low-speed
    "esp32c61": 6,    # 6 low-speed
    "esp32h2": 6,     # 6 low-speed
    "esp32h4": 8,     # 8 low-speed (SOC_LEDC_CHANNEL_NUM = 8)
    "esp32p4": 8,     # 8 low-speed
}

# Native USB D-/D+ GPIOs per variant (verified from espressif/esp-idf usb_pins.h / io_mux_reg.h)
_USB_PINS: Dict[str, Dict[int, str]] = {
    "esp32s2": {19: "USB-OTG D-", 20: "USB-OTG D+"},
    "esp32s3": {19: "USB-OTG / USB-Serial/JTAG D-", 20: "USB-OTG / USB-Serial/JTAG D+"},
    "esp32c3": {18: "USB-Serial/JTAG D-", 19: "USB-Serial/JTAG D+"},
    "esp32c5": {13: "USB-Serial/JTAG D-", 14: "USB-Serial/JTAG D+"},
    "esp32c6": {12: "USB-Serial/JTAG D-", 13: "USB-Serial/JTAG D+"},
    "esp32c61": {12: "USB-Serial/JTAG D-", 13: "USB-Serial/JTAG D+"},
    "esp32h2": {26: "USB-Serial/JTAG D-", 27: "USB-Serial/JTAG D+"},
    "esp32h4": {
        13: "USB-Serial/JTAG D-", 14: "USB-Serial/JTAG D+",
        21: "USB-OTG D-", 22: "USB-OTG D+",
    },
    "esp32p4": {
        24: "USB-Serial/JTAG D-", 25: "USB-Serial/JTAG D+",
        26: "USB-OTG FS D-", 27: "USB-OTG FS D+",
    },
}

# Fixed USB-OTG D-/D+ GPIO pins per OTG-capable variant (P4 HS OTG uses dedicated package pads)
_USB_OTG_PINS: Dict[str, Set[int]] = {
    "esp32s2": {19, 20},
    "esp32s3": {19, 20},
    "esp32h4": {21, 22},
    "esp32p4": {26, 27},
}

# Fixed USB-Serial/JTAG D-/D+ GPIO pins per USJ-capable variant
_USB_SERIAL_JTAG_PINS: Dict[str, Set[int]] = {
    "esp32s3": {19, 20},
    "esp32c3": {18, 19},
    "esp32c5": {13, 14},
    "esp32c6": {12, 13},
    "esp32c61": {12, 13},
    "esp32h2": {26, 27},
    "esp32h4": {13, 14},
    "esp32p4": {24, 25},
}

# Fixed Analog Comparator analog IO pads per variant (from esp_hal_ana_cmpr/<chip>/ana_cmpr_periph.c)
_ANA_CMPR_PINS: Dict[str, Set[int]] = {
    "esp32c5": {8, 9},             # GPIO9 src, GPIO8 ext_ref
    "esp32c61": {8, 9},            # GPIO9 src, GPIO8 ext_ref
    "esp32h2": {10, 11},           # GPIO11 src, GPIO10 ext_ref
    "esp32h4": {0, 1, 2, 3},       # pad_gpios 0-3
    "esp32p4": {51, 52, 53, 54},   # Unit0 GPIO52/51, Unit1 GPIO54/53
}

# Silicon peripheral availability sets (verified from espressif/esp-idf soc_caps.h)
_USB_OTG_VARIANTS: Set[str] = {"esp32s2", "esp32s3", "esp32h4", "esp32p4"}
_TOUCH_VARIANTS: Set[str] = {"esp32", "esp32s2", "esp32s3", "esp32h4", "esp32p4"}
_DAC_VARIANTS: Set[str] = {"esp32", "esp32s2"}
_PCNT_VARIANTS: Set[str] = {"esp32", "esp32s2", "esp32s3", "esp32c5", "esp32c6", "esp32h2", "esp32h4", "esp32p4"}
_RMT_VARIANTS: Set[str] = {"esp32", "esp32s2", "esp32s3", "esp32c3", "esp32c5", "esp32c6", "esp32h2", "esp32h4", "esp32p4"}
_SDM_VARIANTS: Set[str] = {"esp32", "esp32s2", "esp32s3", "esp32c3", "esp32c5", "esp32c6", "esp32h2", "esp32h4", "esp32p4"}
_TWAI_VARIANTS: Set[str] = {"esp32", "esp32s2", "esp32s3", "esp32c3", "esp32c5", "esp32c6", "esp32h2", "esp32h4", "esp32p4"}
_CAN_FD_VARIANTS: Set[str] = {"esp32c5", "esp32h4"}
_ANA_CMPR_VARIANTS: Set[str] = {"esp32c5", "esp32c61", "esp32h2", "esp32h4", "esp32p4"}
_PARLIO_VARIANTS: Set[str] = {"esp32c5", "esp32c6", "esp32h2", "esp32h4", "esp32p4"}

# Dedicated hardware-owned peripheral protocol_bus names (must NOT be initialized as plain GPIO in codegen)
_DEDICATED_PERIPHERAL_BUSES: Set[str] = {
    "usb", "usb_host", "usb_otg", "usb_device", "usb_serial_jtag", "usj",
    "touch", "dac", "sdm", "twai", "can", "can_fd", "canfd",
    "rmt", "pcnt", "ana_cmpr", "comparator", "parlio",
}


def _normalize_protocol(protocol_bus: Any) -> str:
    """Normalize protocol_bus strings ('USB-Serial/JTAG', 'USB Host', 'can-fd', '  i2c ') -> canonical snake_case."""
    return re.sub(r"[\s\-/]+", "_", str(protocol_bus or "").lower().strip()).strip("_")


def _is_adc_pin_assignment(function: str, protocol_bus: str) -> bool:
    """Determine if a pin assignment is an ADC analog input without misclassifying DAC/SDM/AnaCmpr."""
    proto = _normalize_protocol(protocol_bus)
    if proto == "adc":
        return True
    if proto not in ("", "gpio"):
        return False
    fl = str(function or "").lower()
    if "analog_out" in fl:
        return False
    return "adc" in fl or "analog" in fl

# Per-variant ADC2 GPIOs (conflict with WiFi — ESP32/S2/S3 plus ESP32-C3 GPIO5 [Errata ADC-183])
_ADC2_GPIOS: Dict[str, Set[int]] = {
    "esp32": {0, 2, 4, 12, 13, 14, 15, 25, 26, 27},
    "esp32s2": {11, 12, 13, 14, 15, 16, 17, 18, 19, 20},
    "esp32s3": {11, 12, 13, 14, 15, 16, 17, 18, 19, 20},
    "esp32c2": set(),   # Single ADC1 unit, no WiFi conflict
    "esp32c3": {5},     # GPIO5 is ADC2_CH0 (WiFi conflict + Silicon Errata ADC-183)
    "esp32c5": set(),   # Single ADC1 unit, no WiFi conflict
    "esp32c6": set(),   # Single ADC1 unit, no WiFi conflict
    "esp32c61": set(),  # Single ADC1 unit, no WiFi conflict
    "esp32h2": set(),   # Single ADC1 unit, no WiFi
    "esp32h4": set(),   # No WiFi
    "esp32p4": set(),   # No onboard wireless radio (ADC2 on GPIO49-54 is WiFi-free)
}

# Per-variant PSRAM pins (when PSRAM module type applies)
# - esp32 + WROVER/QUAD_PSRAM/OCTAL_PSRAM: GPIO16-17
# - esp32s3 + OCTAL_PSRAM (N4R8/N8R8/N16R8/N32R8): GPIO33-37 (DQ4-DQ7, DQS/DM)
# - esp32c5 + any PSRAM (R2/R4/R8/WROVER): GPIO15 (SPICS1)
# - esp32c61 + any PSRAM (SiP PSRAM): GPIO14
_PSRAM_PINS: Dict[str, Set[int]] = {
    "esp32": {16, 17},
    "esp32s2": set(),
    "esp32s3": {33, 34, 35, 36, 37},
    "esp32c2": set(),
    "esp32c3": set(),
    "esp32c5": {15},
    "esp32c6": set(),
    "esp32c61": {14},
    "esp32h2": set(),
    "esp32h4": set(),
    "esp32p4": set(),   # Dedicated in-package Hex/Octal PSRAM pads
}

# Per-variant input-only pins (no output, no internal pulls)
# Note: GPIO46 is input-only on ESP32-S2, but bidirectional (I/O/T strapping) on ESP32-S3.
_INPUT_ONLY_PINS: Dict[str, Set[int]] = {
    "esp32": {34, 35, 36, 37, 38, 39},
    "esp32s2": {46},    # GPIO46 is input-only on S2
    "esp32s3": set(),   # GPIO46 is bidirectional (I/O/T) strapping pin on S3
    "esp32c2": set(),
    "esp32c3": set(),
    "esp32c5": set(),
    "esp32c6": set(),
    "esp32c61": set(),
    "esp32h2": set(),
    "esp32h4": set(),
    "esp32p4": set(),
}

# Per-module non-exposed pins (exist in silicon or unbonded on WROOM/WROVER-32 modules)
_NON_EXPOSED_PINS: Dict[str, Set[int]] = {
    "WROOM": {20, 24, 28, 29, 30, 31, 37, 38},
    "WROVER": {20, 24, 28, 29, 30, 31, 37, 38},
}

# Authoritative module alias normalization map (imported by platforms/__init__.py)
_MODULE_ALIASES: Dict[str, str] = {
    "WROOM": "WROOM",
    "WROOM32": "WROOM",
    "WROOM-32": "WROOM",
    "WROOM1": "WROOM",
    "WROOM-1": "WROOM",
    "N4": "WROOM",
    "N8": "WROOM",
    "N16": "WROOM",
    "N32": "WROOM",
    "WROVER": "WROVER",
    "WROVER32": "WROVER",
    "WROVER-32": "WROVER",
    "WROVER-B": "WROVER",
    "WROVER-E": "WROVER",
    "QUAD_PSRAM": "QUAD_PSRAM",
    "QUAD-PSRAM": "QUAD_PSRAM",
    "N4R2": "QUAD_PSRAM",
    "N8R2": "QUAD_PSRAM",
    "N16R2": "QUAD_PSRAM",
    "N8R4": "QUAD_PSRAM",
    "N16R4": "QUAD_PSRAM",
    "R2": "QUAD_PSRAM",
    "R4": "QUAD_PSRAM",
    "OCTAL_PSRAM": "OCTAL_PSRAM",
    "OCTAL-PSRAM": "OCTAL_PSRAM",
    "OCTAL": "OCTAL_PSRAM",
    "N4R8": "OCTAL_PSRAM",
    "N8R8": "OCTAL_PSRAM",
    "N16R8": "OCTAL_PSRAM",
    "N32R8": "OCTAL_PSRAM",
    "R8": "OCTAL_PSRAM",
}

_NO_WIFI_VARIANTS: Set[str] = {"esp32h2", "esp32h4"}


class Esp32Platform(Platform):
    """
    Concrete Platform implementation for ESP32 GPIO.

    Provides the GPIO pin database for the selected variant (count per
    _GPIO_COUNT minus _NON_EXISTENT_GPIOS), peripheral group definitions for
    SPI, I2C, and UART, and validation logic for detecting conflicts,
    reserved pins, and electrical constraints.

    Supports all 11 ESP32 variants: esp32, esp32s2, esp32s3, esp32c2,
    esp32c3, esp32c5, esp32c6, esp32c61, esp32h2, esp32h4, and esp32p4.
    Supports WROOM, WROVER, QUAD_PSRAM (N8R2/N8R4), and OCTAL_PSRAM (N8R8/N16R8) modules.

    Key ESP32-specific constraints:
    - Flash SPI pins (variant-specific) - NEVER use
    - PSRAM pins: GPIO16-17 (ESP32 WROVER/PSRAM), GPIO33-37 (ESP32-S3 OCTAL_PSRAM),
      GPIO15 (ESP32-C5 PSRAM), GPIO14 (ESP32-C61 PSRAM)
    - Input-only pins: GPIO34-39 (ESP32), GPIO46 (ESP32-S2)
    - Strapping pins (variant-specific) - restricted with warnings
    - ADC2/WiFi conflicts on ESP32, S2, S3, and C3 GPIO5 (Errata ADC-183)

    Attributes:
        name: Always "esp32" for ESP32 family.
        variant: One of the 11 supported ESP32 variant identifiers.
        module: One of "WROOM", "WROVER", "QUAD_PSRAM", or "OCTAL_PSRAM".

    Example:
        >>> platform = Esp32Platform("esp32", "esp32", "WROOM")
        >>> pin = platform.get_pin(21)
        >>> print(pin.usability)
        free
        >>> result = platform.validate(assignment_dict)
        >>> print(result.valid)
        True
    """

    def __init__(
        self,
        name: str,
        variant: str,
        module: Optional[str] = None
    ) -> None:
        """
        Initialize the ESP32 platform.

        Args:
            name: Platform identifier, should be "esp32".
            variant: One of the 11 supported ESP32 variants.
            module: Module type - "WROOM", "WROVER", "QUAD_PSRAM", or "OCTAL_PSRAM". Defaults to "WROOM".
        """
        if module is None:
            module = "WROOM"
        super().__init__(name, variant, module)
        self._groups = self._build_peripheral_groups()
        self._pins = self._build_pins()

    def _build_pins(self) -> Dict[int, Pin]:
        """Build the complete pin database for the current ESP32 variant."""
        pins = {}
        gpio_count = _GPIO_COUNT.get(self.variant, 40)
        non_existent = self._get_non_existent_gpios()

        for gpio_num in range(gpio_count):
            if gpio_num in non_existent:
                continue
            pins[gpio_num] = self._create_pin(gpio_num)

        return pins

    def _get_non_existent_gpios(self) -> Set[int]:
        """Get silicon GPIO gap numbers that do not exist on this variant."""
        return _NON_EXISTENT_GPIOS.get(self.variant, set())

    def _get_input_only_pins(self) -> Set[int]:
        """Get input-only pins for the current variant."""
        return _INPUT_ONLY_PINS.get(self.variant, _INPUT_ONLY_PINS["esp32"])

    def _get_psram_pins(self) -> Set[int]:
        """Get PSRAM-reserved pins for the current variant."""
        return _PSRAM_PINS.get(self.variant, set())

    def _is_psram_reserved(self, gpio_num: int, module: Optional[str] = None) -> bool:
        """Check whether a GPIO is reserved by PSRAM for the current variant and module."""
        mod = (module or self.module or "WROOM").upper().strip()
        mod = _MODULE_ALIASES.get(mod, mod)
        psram_pins = self._get_psram_pins()
        if gpio_num not in psram_pins:
            return False
        if self.variant == "esp32":
            return mod in ("WROVER", "QUAD_PSRAM", "OCTAL_PSRAM")
        if self.variant == "esp32s3":
            return mod == "OCTAL_PSRAM"
        if self.variant in ("esp32c5", "esp32c61"):
            return mod in ("WROVER", "QUAD_PSRAM", "OCTAL_PSRAM")
        return False

    def _get_max_pwm_channels(self) -> int:
        """Get the maximum hardware LEDC PWM channel count for this variant."""
        return _MAX_PWM_CHANNELS.get(self.variant, 6)

    def _get_adc2_gpios(self) -> Set[int]:
        """Get ADC2 GPIOs for the current variant."""
        return _ADC2_GPIOS.get(self.variant, set())

    def _get_gpio_count(self) -> int:
        """Get the number of GPIOs for the current variant."""
        return _GPIO_COUNT.get(self.variant, 40)

    def _get_non_exposed_pins(self) -> Set[int]:
        """Get pins not bonded out on the current module (base ESP32 only)."""
        if self.variant == "esp32":
            return _NON_EXPOSED_PINS.get(self.module or "WROOM", _NON_EXPOSED_PINS["WROOM"])
        return set()

    def _create_pin(self, gpio_num: int) -> Pin:
        """Create a Pin object for a specific GPIO number."""
        # Determine usability and reason
        usability, usability_reason = self._determine_usability(gpio_num)

        # Determine capabilities based on pin type
        input_only_pins = self._get_input_only_pins()
        non_exposed = self._get_non_exposed_pins()
        is_input_only = gpio_num in input_only_pins
        flash_pins = self._get_flash_pins()
        is_reserved = (gpio_num in flash_pins
                       or self._is_psram_reserved(gpio_num)
                       or gpio_num in non_exposed)
        can_output = not is_input_only and not is_reserved
        can_input = not is_reserved

        # Internal pulls - input-only pins have no internal pull resistors
        if is_input_only:
            internal_pulls = ["none"]
        else:
            internal_pulls = ["up", "down"]

        # Default state
        default_state = self._get_default_state(gpio_num)

        # ADC channel
        adc_channel = self._get_adc_channel(gpio_num)

        # DAC channel (ESP32 GPIO25/26, ESP32-S2 GPIO17/18)
        dac_channel = self._get_dac_channel(gpio_num)

        # Touch channel
        touch_channel = self._get_touch_channel(gpio_num)

        # PWM - all output-capable pins can do PWM via LEDC
        pwm_capable = can_output

        # Alternate functions (ESP32 uses GPIO matrix, so these are conventions)
        alternate_functions = self._get_alternate_functions(gpio_num)

        # Notes
        notes = self._get_notes(gpio_num)

        # Conflicts - base conflicts for pin type
        conflicts = self._get_base_conflicts(gpio_num)

        return Pin(
            gpio_num=gpio_num,
            name=f"GPIO{gpio_num}",
            physical_pin=None,  # ESP32 modules vary in pinout
            voltage=3.3,
            max_current_ma=40.0,  # Absolute max, 20mA recommended
            internal_pulls=internal_pulls,
            default_state=default_state,
            alternate_functions=alternate_functions,
            can_input=can_input,
            can_output=can_output,
            adc_channel=adc_channel,
            dac_channel=dac_channel,
            touch_channel=touch_channel,
            pwm_capable=pwm_capable,
            usability=usability,
            usability_reason=usability_reason,
            conflicts=conflicts,
            notes=notes
        )

    def _determine_usability(self, gpio_num: int) -> tuple:
        """Determine usability status and reason for a GPIO."""
        # Non-exposed pins - not bonded out on this module
        non_exposed = self._get_non_exposed_pins()
        if gpio_num in non_exposed:
            return ("unusable", f"GPIO{gpio_num} is not exposed on {self.module} module")

        # Flash pins - reserved (system use) - variant-specific
        flash_pins = self._get_flash_pins()
        if gpio_num in flash_pins:
            return ("reserved", "Flash SPI bus - never use")

        # PSRAM pins - reserved when module uses PSRAM on this variant
        if self._is_psram_reserved(gpio_num):
            if self.variant == "esp32s3":
                return ("reserved", "Octal PSRAM (DQ4-DQ7/DQS) on N4R8/N8R8/N16R8 modules")
            if self.variant == "esp32c5":
                return ("reserved", "External PSRAM SPICS1 on ESP32-C5")
            if self.variant == "esp32c61":
                return ("reserved", "In-package SiP PSRAM pin on ESP32-C61")
            return ("reserved", "PSRAM SPI on WROVER/PSRAM modules")

        # ESP32-C2 GPIO11 is typically unbonded on SiP flash variants
        if self.variant == "esp32c2" and gpio_num == 11:
            return ("restricted", "Typically unbonded on SiP flash variants")

        # Input-only pins - restricted (limited capability)
        input_only_pins = self._get_input_only_pins()
        if gpio_num in input_only_pins:
            return ("restricted", "Input-only - no output, no internal pulls")

        # Strapping pins - restricted with boot-mode implications (variant-specific)
        strapping_pins = self._get_strapping_pins()
        if gpio_num in strapping_pins:
            msg = strapping_pins.get(gpio_num, "Strapping pin with boot implications")
            return ("restricted", f"Strapping pin - {msg}")

        # All other pins are free
        return ("free", None)

    def _get_default_state(self, gpio_num: int) -> str:
        """Get the default boot state for a GPIO (variant-aware)."""
        strapping_pins = self._get_strapping_pin_set()

        # Only apply boot-state overrides for actual strapping pins on this variant.
        # Values conform to the Pin.default_state enum: "input_pullup", "input_pulldown",
        # "input_floating", "output_low".
        if gpio_num in strapping_pins:
            variant_lower = self.variant.lower()
            if variant_lower == "esp32":
                boot_states = {0: "input_pullup", 2: "input_pulldown", 5: "input_pullup",
                              12: "input_pulldown", 15: "input_pullup"}
            elif "s2" in variant_lower:
                boot_states = {0: "input_pullup", 45: "input_pulldown", 46: "input_pulldown"}
            elif "s3" in variant_lower:
                boot_states = {0: "input_pullup", 3: "input_pullup", 45: "input_pulldown", 46: "input_pulldown"}
            elif variant_lower == "esp32c2":
                boot_states = {8: "input_floating", 9: "input_pullup"}
            elif variant_lower == "esp32c3":
                boot_states = {2: "input_pullup", 8: "input_pulldown", 9: "input_pullup"}
            elif variant_lower == "esp32c5":
                boot_states = {2: "input_floating", 3: "input_floating", 7: "input_floating",
                              25: "input_floating", 26: "input_floating",
                              27: "input_pullup", 28: "input_pullup"}
            elif variant_lower == "esp32c6":
                boot_states = {4: "input_pulldown", 5: "input_pulldown", 8: "input_pulldown",
                              9: "input_pullup", 15: "input_pulldown"}
            elif variant_lower == "esp32c61":
                boot_states = {3: "input_floating", 4: "input_floating", 7: "input_floating",
                              8: "input_floating", 9: "input_pullup"}
            elif variant_lower == "esp32h2":
                boot_states = {2: "input_floating", 3: "input_floating", 8: "input_floating",
                              9: "input_pullup", 25: "input_floating"}
            elif variant_lower == "esp32h4":
                boot_states = {13: "input_floating", 14: "input_pullup"}
            elif variant_lower == "esp32p4":
                boot_states = {34: "input_floating", 35: "input_pullup", 36: "input_floating",
                              37: "input_floating", 38: "input_floating"}
            else:
                boot_states = {}
            if gpio_num in boot_states:
                return boot_states[gpio_num]

        return "input_floating"

    def _get_adc_channel(self, gpio_num: int) -> Optional[str]:
        """Get ADC channel for a GPIO if available (variant-aware)."""
        return self._get_adc_info(gpio_num)

    def _get_dac_channel(self, gpio_num: int) -> Optional[str]:
        """Get DAC channel for a GPIO if available."""
        # Original ESP32 (GPIO25/26) and ESP32-S2 (GPIO17/18) have built-in 8-bit DACs
        if self.variant == "esp32":
            if gpio_num == 25:
                return "DAC1"
            if gpio_num == 26:
                return "DAC2"
        elif self.variant == "esp32s2":
            if gpio_num == 17:
                return "DAC1"
            if gpio_num == 18:
                return "DAC2"
        return None

    def _get_touch_channel(self, gpio_num: int) -> Optional[str]:
        """Get touch channel for a GPIO if available (variant-aware, from esp-idf touch_sensor_channel.h)."""
        variant_lower = self.variant.lower()
        if variant_lower == "esp32":
            touch_map = {
                4: "TOUCH0", 0: "TOUCH1", 2: "TOUCH2", 15: "TOUCH3",
                13: "TOUCH4", 12: "TOUCH5", 14: "TOUCH6", 27: "TOUCH7",
                33: "TOUCH8", 32: "TOUCH9",
            }
        elif "s2" in variant_lower or "s3" in variant_lower:
            # ESP32-S2/S3 (v2): Touch on GPIO1-14
            touch_map = {i: f"TOUCH{i}" for i in range(1, 15)}
        elif variant_lower == "esp32p4":
            # ESP32-P4 (v3): TOUCH1-TOUCH14 on GPIO2-15 (TOUCH0 is internal)
            touch_map = {g: f"TOUCH{g - 1}" for g in range(2, 16)}
        elif variant_lower == "esp32h4":
            # ESP32-H4 (v3): TOUCH0-3 on GPIO0-3, TOUCH4-14 on GPIO29-39
            touch_map = {0: "TOUCH0", 1: "TOUCH1", 2: "TOUCH2", 3: "TOUCH3"}
            for g in range(29, 40):
                touch_map[g] = f"TOUCH{g - 25}"
        else:
            # C2/C3/C5/C6/C61/H2 lack capacitive touch hardware
            touch_map = {}
        return touch_map.get(gpio_num)

    def _get_alternate_functions(self, gpio_num: int) -> Dict[str, str]:
        """Get conventional alternate functions for a GPIO (variant-aware)."""
        alt_funcs = {}

        # Get peripheral groups for this variant and map pin -> function
        for group in self._groups.values():
            for signal_name, pin_num in group.pins.items():
                if pin_num == gpio_num:
                    alt_funcs[f"{group.name}_{signal_name}"] = f"{group.name} {signal_name}"

        return alt_funcs

    def _get_notes(self, gpio_num: int) -> str:
        """Get notes for a GPIO."""
        notes = []

        flash_pins = self._get_flash_pins()
        if gpio_num in flash_pins:
            notes.append("Flash SPI - DO NOT USE")

        if self._is_psram_reserved(gpio_num):
            if self.variant == "esp32s3":
                notes.append("Octal PSRAM (N8R8/N16R8) - DO NOT USE")
            else:
                notes.append("PSRAM SPI - DO NOT USE")

        if self.variant == "esp32c2" and gpio_num == 11:
            notes.append("Typically unbonded on SiP flash variants")

        input_only_pins = self._get_input_only_pins()
        if gpio_num in input_only_pins:
            notes.append("Input-only, no internal pulls")

        strapping_pins = self._get_strapping_pins()
        if gpio_num in strapping_pins:
            notes.append(f"Strapping pin - {strapping_pins[gpio_num]}")

        adc2_gpios = self._get_adc2_gpios()
        if gpio_num in adc2_gpios:
            notes.append("ADC2 - unavailable when WiFi active")

        uart0_group = self._groups.get("UART0")
        if uart0_group and gpio_num in uart0_group.pins.values():
            signal = [k for k, v in uart0_group.pins.items() if v == gpio_num][0]
            notes.append(f"UART0 {signal} - connected to USB serial")

        usb_pins = _USB_PINS.get(self.variant, {})
        if gpio_num in usb_pins:
            notes.append(f"{usb_pins[gpio_num]} - native USB pin")

        return "; ".join(notes) if notes else ""

    def _get_base_conflicts(self, gpio_num: int) -> List[str]:
        """Get base conflicts for a GPIO."""
        conflicts = []

        flash_pins = self._get_flash_pins()
        if gpio_num in flash_pins:
            conflicts.append("FLASH_SPI")

        if self._is_psram_reserved(gpio_num):
            conflicts.append("PSRAM_SPI")

        uart0_group = self._groups.get("UART0")
        if uart0_group and gpio_num in uart0_group.pins.values():
            conflicts.append("UART0_USB")

        return conflicts

    def _build_peripheral_groups(self) -> Dict[str, PeripheralGroup]:
        """Build the peripheral group definitions (variant-aware)."""
        groups = {}
        variant_lower = self.variant.lower()

        if variant_lower == "esp32":
            # Base ESP32 peripheral groups
            groups["VSPI"] = PeripheralGroup(
                name="VSPI", protocol="spi",
                pins={"MOSI": 23, "MISO": 19, "SCLK": 18, "CS0": 5},
                is_fixed=False, enabled_by=None,
                notes="Recommended SPI bus. CS0 is strapping pin."
            )
            groups["HSPI"] = PeripheralGroup(
                name="HSPI", protocol="spi",
                pins={"MOSI": 13, "MISO": 12, "SCLK": 14, "CS0": 15},
                is_fixed=False, enabled_by=None,
                notes="GPIO12/15 are strapping pins - use with caution"
            )
            groups["I2C"] = PeripheralGroup(
                name="I2C", protocol="i2c",
                pins={"SDA": 21, "SCL": 22},
                is_fixed=False, enabled_by=None,
                notes="Conventional pins; any GPIO works via GPIO matrix"
            )
            groups["UART2"] = PeripheralGroup(
                name="UART2", protocol="uart",
                pins={"TX": 17, "RX": 16},
                is_fixed=False, enabled_by=None,
                notes="GPIO16/17 unavailable on WROVER (PSRAM)"
            )
        elif "s3" in variant_lower or "s2" in variant_lower:
            # ESP32-S2/S3 use SPI2/SPI3 naming
            groups["SPI2"] = PeripheralGroup(
                name="SPI2", protocol="spi",
                pins={"MOSI": 11, "MISO": 13, "SCLK": 12, "CS0": 10},
                is_fixed=False, enabled_by=None,
                notes="Default SPI2 pins on S2/S3. All remappable via GPIO matrix."
            )
            groups["I2C"] = PeripheralGroup(
                name="I2C", protocol="i2c",
                pins={"SDA": 8, "SCL": 9},
                is_fixed=False, enabled_by=None,
                notes="Conventional pins on S2/S3; any GPIO works via GPIO matrix"
            )
        elif variant_lower in ("esp32c2", "esp32c3"):
            # ESP32-C2 (GPIO0-20) / ESP32-C3 (GPIO0-21)
            groups["SPI2"] = PeripheralGroup(
                name="SPI2", protocol="spi",
                pins={"MOSI": 7, "MISO": 2, "SCLK": 6, "CS0": 10},
                is_fixed=False, enabled_by=None,
                notes=f"Default SPI2 pins on {self.variant}. All remappable."
            )
            groups["I2C"] = PeripheralGroup(
                name="I2C", protocol="i2c",
                pins={"SDA": 8, "SCL": 9},
                is_fixed=False, enabled_by=None,
                notes=f"Conventional pins on {self.variant}; any usable GPIO works via GPIO matrix"
            )
        elif variant_lower == "esp32c5":
            # ESP32-C5 (GPIO0-28)
            groups["SPI2"] = PeripheralGroup(
                name="SPI2", protocol="spi",
                pins={"MOSI": 7, "MISO": 2, "SCLK": 6, "CS0": 10},
                is_fixed=False, enabled_by=None,
                notes="Default SPI2 pins on C5. All remappable."
            )
            groups["I2C"] = PeripheralGroup(
                name="I2C", protocol="i2c",
                pins={"SDA": 4, "SCL": 5},
                is_fixed=False, enabled_by=None,
                notes="Conventional I2C pins on C5; any usable GPIO works via GPIO matrix"
            )
        elif variant_lower == "esp32c6":
            # ESP32-C6 (GPIO0-30)
            groups["SPI2"] = PeripheralGroup(
                name="SPI2", protocol="spi",
                pins={"MOSI": 7, "MISO": 2, "SCLK": 6, "CS0": 10},
                is_fixed=False, enabled_by=None,
                notes="Default SPI2 pins on C6. All remappable."
            )
            groups["I2C"] = PeripheralGroup(
                name="I2C", protocol="i2c",
                pins={"SDA": 21, "SCL": 22},
                is_fixed=False, enabled_by=None,
                notes="Conventional pins on C6; any GPIO works via GPIO matrix"
            )
        elif variant_lower == "esp32c61":
            # ESP32-C61 (GPIO0-29) — disjoint SPI2 and I2C defaults
            groups["SPI2"] = PeripheralGroup(
                name="SPI2", protocol="spi",
                pins={"MOSI": 7, "MISO": 2, "SCLK": 6, "CS0": 8},
                is_fixed=False, enabled_by=None,
                notes="Default SPI2 pins on C61. All remappable."
            )
            groups["I2C"] = PeripheralGroup(
                name="I2C", protocol="i2c",
                pins={"SDA": 22, "SCL": 23},
                is_fixed=False, enabled_by=None,
                notes="Non-overlapping I2C pins on C61; any usable GPIO works via GPIO matrix"
            )
        elif variant_lower in ("esp32h2", "esp32h4"):
            # ESP32-H2 (GPIO0-27) / ESP32-H4 (GPIO0-39)
            groups["SPI2"] = PeripheralGroup(
                name="SPI2", protocol="spi",
                pins={"MOSI": 5, "MISO": 0, "SCLK": 4, "CS0": 1},
                is_fixed=False, enabled_by=None,
                notes=f"Default SPI2 pins on {self.variant}. All remappable."
            )
            groups["I2C"] = PeripheralGroup(
                name="I2C", protocol="i2c",
                pins={"SDA": 10, "SCL": 11},
                is_fixed=False, enabled_by=None,
                notes=f"Conventional I2C pins on {self.variant}; any usable GPIO works via GPIO matrix"
            )
        elif variant_lower == "esp32p4":
            # ESP32-P4 (GPIO0-54) — disjoint SPI2 and I2C defaults
            groups["SPI2"] = PeripheralGroup(
                name="SPI2", protocol="spi",
                pins={"MOSI": 11, "MISO": 12, "SCLK": 13, "CS0": 14},
                is_fixed=False, enabled_by=None,
                notes="Remappable SPI2 pins on ESP32-P4 via GPIO matrix."
            )
            groups["I2C"] = PeripheralGroup(
                name="I2C", protocol="i2c",
                pins={"SDA": 7, "SCL": 8},
                is_fixed=False, enabled_by=None,
                notes="Conventional I2C pins on ESP32-P4; any GPIO works via GPIO matrix (also has I3C)"
            )

        # UART0 - variant-specific USB serial / default console pins
        # Note: esp32h4 UART0 IOMUX defaults are configurable / SiP-dependent and omitted.
        uart0_map = {
            "esp32": {"TX": 1, "RX": 3},
            "esp32s2": {"TX": 43, "RX": 44},
            "esp32s3": {"TX": 43, "RX": 44},
            "esp32c2": {"TX": 20, "RX": 19},
            "esp32c3": {"TX": 21, "RX": 20},
            "esp32c5": {"TX": 11, "RX": 12},
            "esp32c6": {"TX": 16, "RX": 17},
            "esp32c61": {"TX": 11, "RX": 10},
            "esp32h2": {"TX": 24, "RX": 23},
            "esp32p4": {"TX": 37, "RX": 38},
        }
        if variant_lower in uart0_map:
            groups["UART0"] = PeripheralGroup(
                name="UART0", protocol="uart",
                pins=uart0_map[variant_lower],
                is_fixed=True, enabled_by=None,
                notes="Connected to USB serial - avoid for peripherals"
            )

        return groups

    def get_pin(self, gpio_num: int) -> Pin:
        """
        Retrieve a specific pin by its GPIO number.

        Args:
            gpio_num: GPIO number (range depends on variant: 0-39 for ESP32,
                0-48 for ESP32-S3, 0-21 for ESP32-C3, etc.).

        Returns:
            Pin object for the requested GPIO.

        Raises:
            ValueError: If gpio_num is not in the valid range for this variant.
        """
        if gpio_num not in self._pins:
            if gpio_num in self._get_non_existent_gpios():
                raise ValueError(
                    f"GPIO{gpio_num} does not exist on {self.variant} (silicon GPIO gap)."
                )
            max_gpio = self._get_gpio_count() - 1
            raise ValueError(
                f"Invalid GPIO number {gpio_num} for {self.variant}. "
                f"Valid range: 0-{max_gpio}."
            )
        return self._pins[gpio_num]

    def get_all_pins(self) -> List[Pin]:
        """
        Retrieve all GPIO pins for this variant, sorted by GPIO number.

        Returns:
            List of all Pin objects, ordered by gpio_num ascending.
            Count varies by variant (ESP32: 40, S2: 43, S3: 45, C3: 22, C6: 31, P4: 55).
        """
        return [self._pins[i] for i in sorted(self._pins.keys())]

    def get_peripheral_group(self, name: str) -> PeripheralGroup:
        """
        Retrieve a peripheral group by name.

        Args:
            name: Peripheral group name (case-insensitive).

        Returns:
            PeripheralGroup object.

        Raises:
            ValueError: If no group with the given name exists.
        """
        name_upper = name.upper()
        if name_upper not in self._groups:
            available = ", ".join(sorted(self._groups.keys()))
            raise ValueError(
                f"Unknown peripheral group '{name}'. "
                f"Available groups: {available}."
            )
        return self._groups[name_upper]

    def get_all_peripheral_groups(self) -> List[PeripheralGroup]:
        """
        Retrieve all peripheral groups.

        Returns:
            List of all PeripheralGroup objects.
        """
        return list(self._groups.values())

    def get_groups_for_protocol(self, protocol: str) -> List[PeripheralGroup]:
        """
        Retrieve all peripheral groups that use a specific protocol.

        Args:
            protocol: Protocol identifier (e.g., "spi", "i2c", "uart").

        Returns:
            List of PeripheralGroup objects matching the protocol.
        """
        protocol_lower = protocol.lower()
        return [g for g in self._groups.values() if g.protocol == protocol_lower]

    def validate(self, assignment: Dict[str, Any]) -> ValidationResult:
        """
        Validate a proposed GPIO pin assignment configuration.

        Runs validation checks in order:
        0. GPIO range, silicon gaps (_NON_EXISTENT_GPIOS), and non-exposed pins
        1. FLASH_PIN - variant-specific flash SPI pins (_FLASH_PINS_BY_VARIANT; always error)
        1b. RESERVED_PIN advisories - ESP32-C2 GPIO11 SiP warning and ESP32-H4 datasheet check
        2. DIRECT_CONFLICT - Same GPIO assigned multiple times (excluding shared buses)
        3. INPUT_ONLY - Output/bidirectional requested on variant input-only pins (_INPUT_ONLY_PINS)
        4. ADC2_WIFI - ADC2 pin used when WiFi enabled (and C3 GPIO5 Errata ADC-183 warning)
        5. STRAPPING_PIN - Variant-specific strapping pin used (warning)
        6. PSRAM_PIN - Variant/module-specific PSRAM pins (_PSRAM_PINS: ESP32 16-17, S3 Octal 33-37, C5 15, C61 14)
        7. BOOT_STATE - Flash-voltage strapping pin HIGH at boot warning (ESP32 GPIO12, S2/S3 GPIO45)
        8. MISSING_PULLUP - I2C/1-Wire needs external pull-ups
        9. ELECTRICAL_CURRENT - Total current draw check

        Args:
            assignment: Pin assignment dict with keys: platform, variant,
                module, wifi_enabled, pins (list of pin assignments).

        Returns:
            ValidationResult with valid flag, errors, warnings, and summary.
        """
        errors = []  # type: List[Dict[str, Any]]
        warnings = []  # type: List[Dict[str, Any]]
        pins_list = assignment.get("pins", [])
        wifi_enabled = assignment.get("wifi_enabled", False)
        module = assignment.get("module", self.module)

        # Normalize module name
        if module is not None:
            module_upper = str(module).upper().strip()
            if module_upper in _MODULE_ALIASES:
                module = _MODULE_ALIASES[module_upper]
            else:
                warnings.append({
                    "gpio": -1,
                    "code": ConflictType.INVALID_GPIO.value,
                    "message": f"Unknown module '{module_upper}'. Defaulting to WROOM. "
                               f"Supported modules: WROOM, WROVER, QUAD_PSRAM (N8R2/N8R4), OCTAL_PSRAM (N4R8/N8R8/N16R8).",
                    "severity": "warning"
                })
                module = "WROOM"

        # Check Wi-Fi availability on Wi-Fi-less variants (H2, H4)
        if wifi_enabled and self.variant in _NO_WIFI_VARIANTS:
            warnings.append({
                "gpio": -1,
                "code": ConflictType.RESOURCE_CONFLICT.value,
                "message": f"{self.variant} has no Wi-Fi radio (BLE + 802.15.4 only). "
                           f"Set wifi_enabled=false or choose a Wi-Fi variant (e.g. esp32c6/esp32c5).",
                "severity": "warning"
            })

        # Track seen GPIOs for conflict detection: gpio -> (function, protocol_bus)
        seen_gpios = {}  # type: Dict[int, tuple]
        usb_host_advisory_emitted = False
        s3_otg_boot_advisory_emitted = False
        usb_pins_map = _USB_PINS.get(self.variant, {})

        # Get variant-specific pin sets
        flash_pins = self._get_flash_pins()
        input_only_pins = self._get_input_only_pins()
        adc2_gpios = self._get_adc2_gpios()
        non_exposed = self._get_non_exposed_pins()
        non_existent = self._get_non_existent_gpios()
        strapping_pin_set = self._get_strapping_pin_set()
        strapping_msgs = self._get_strapping_pins()
        max_gpio = self._get_gpio_count() - 1

        # ESP32-H4 advisory: SiP flash SPI and UART0 pins are package-dependent
        if self.variant == "esp32h4" and pins_list:
            warnings.append({
                "gpio": -1,
                "code": ConflictType.RESERVED_PIN.value,
                "message": "ESP32-H4 flash SPI and default UART0 pins are SiP/package-dependent and "
                           "not modeled per-pin. Verify your specific module datasheet before wiring.",
                "severity": "warning"
            })

        for pin_assignment in pins_list:
            if not isinstance(pin_assignment, dict):
                errors.append({
                    "gpio": -1,
                    "code": ConflictType.INVALID_GPIO.value,
                    "message": "Pin assignment must be a JSON object, "
                               f"got {type(pin_assignment).__name__}.",
                    "severity": "error"
                })
                continue
            raw_gpio = pin_assignment.get("gpio")
            # Coerce to int and validate
            if raw_gpio is None:
                errors.append({
                    "gpio": -1,
                    "code": ConflictType.INVALID_GPIO.value,
                    "message": "Pin assignment missing required 'gpio' field.",
                    "severity": "error"
                })
                continue
            if isinstance(raw_gpio, bool):
                errors.append({
                    "gpio": -1,
                    "code": ConflictType.INVALID_GPIO.value,
                    "message": f"Invalid gpio value '{raw_gpio}': must be an integer, not boolean.",
                    "severity": "error"
                })
                continue
            # Reject floats with fractional parts
            if isinstance(raw_gpio, float) and raw_gpio != int(raw_gpio):
                errors.append({
                    "gpio": -1,
                    "code": ConflictType.INVALID_GPIO.value,
                    "message": f"Invalid gpio value '{raw_gpio}': must be an integer, not float.",
                    "severity": "error"
                })
                continue
            try:
                gpio = int(raw_gpio)
            except (TypeError, ValueError):
                errors.append({
                    "gpio": -1,
                    "code": ConflictType.INVALID_GPIO.value,
                    "message": f"Invalid gpio value '{raw_gpio}': must be an integer.",
                    "severity": "error"
                })
                continue

            # Check 0: GPIO range and silicon gaps
            if gpio < 0 or gpio > max_gpio:
                errors.append({
                    "gpio": gpio,
                    "code": ConflictType.INVALID_GPIO.value,
                    "message": f"GPIO{gpio} is out of range for {self.variant}. "
                               f"Valid range: 0-{max_gpio}.",
                    "severity": "error"
                })
                continue

            if gpio in non_existent:
                errors.append({
                    "gpio": gpio,
                    "code": ConflictType.INVALID_GPIO.value,
                    "message": f"GPIO{gpio} does not exist on {self.variant} (silicon GPIO gap).",
                    "severity": "error"
                })
                continue

            # Check 0b: Non-exposed pins (error - physically unbonded)
            if gpio in non_exposed:
                errors.append({
                    "gpio": gpio,
                    "code": ConflictType.RESERVED_PIN.value,
                    "message": f"GPIO{gpio} is not exposed on {self.module} module "
                               f"and cannot be physically wired.",
                    "severity": "error"
                })
                continue

            function = str(pin_assignment.get("function") or "")
            protocol_bus = str(pin_assignment.get("protocol_bus") or "")
            direction = str(pin_assignment.get("direction") or "")
            pull = str(pin_assignment.get("pull") or "none")

            # Check 1: FLASH_PIN (error - variant-specific)
            if gpio in flash_pins:
                errors.append({
                    "gpio": gpio,
                    "code": ConflictType.FLASH_PIN.value,
                    "message": f"GPIO{gpio} is a flash SPI pin on {self.variant}. "
                               f"Cannot assign user functions.",
                    "severity": "error"
                })
                continue

            # Check 1b: ESP32-C2 GPIO11 SiP warning
            if self.variant == "esp32c2" and gpio == 11:
                warnings.append({
                    "gpio": gpio,
                    "code": ConflictType.RESERVED_PIN.value,
                    "message": "GPIO11 on ESP32-C2 is typically unbonded/reserved on in-package (SiP) flash variants. "
                               "Verify your specific module datasheet before using GPIO11.",
                    "severity": "warning"
                })

            # Normalize protocol_bus once for all checks below (handles whitespace, hyphens, mixed case)
            proto_lower = _normalize_protocol(protocol_bus)

            # Check 2: DIRECT_CONFLICT (bus protocols like I2C/SPI/1-Wire share pins)
            if gpio in seen_gpios:
                prev_func, prev_proto = seen_gpios[gpio]
                bus_protocols = ("i2c", "spi", "1wire", "1_wire", "onewire")
                is_bus_share = (
                    proto_lower in bus_protocols
                    and prev_proto in bus_protocols
                    and prev_func.lower() == function.lower()
                )
                if not is_bus_share:
                    errors.append({
                        "gpio": gpio,
                        "code": ConflictType.DIRECT_CONFLICT.value,
                        "message": f"GPIO{gpio} is assigned multiple times: "
                                   f"'{prev_func}' and '{function}'.",
                        "severity": "error"
                    })
            else:
                seen_gpios[gpio] = (function, proto_lower)

            # Check 3: INPUT_ONLY
            if gpio in input_only_pins:
                if self._is_output_function(function, protocol_bus, direction):
                    errors.append({
                        "gpio": gpio,
                        "code": ConflictType.INPUT_ONLY.value,
                        "message": f"GPIO{gpio} is input-only on {self.variant}. Cannot use for "
                                   f"output function '{function}'.",
                        "severity": "error"
                    })
                # Bidirectional buses (I2C SDA, 1-Wire) require open-drain drive
                bidirectional_protocols = ("i2c", "onewire", "1wire", "1_wire")
                if proto_lower in bidirectional_protocols:
                    errors.append({
                        "gpio": gpio,
                        "code": ConflictType.INPUT_ONLY.value,
                        "message": f"GPIO{gpio} is input-only on {self.variant}. "
                                   f"{protocol_bus.strip().upper()} requires bidirectional (open-drain) drive "
                                   f"which input-only pins cannot provide.",
                        "severity": "error"
                    })
                if pull in ("internal_up", "up", "internal_down", "down"):
                    warnings.append({
                        "gpio": gpio,
                        "code": ConflictType.INPUT_ONLY.value,
                        "message": f"GPIO{gpio} is input-only and has no internal pull resistors. "
                                   f"Use an external pull resistor instead of '{pull}'.",
                        "severity": "warning"
                    })

            # Check 4: ADC2_WIFI (and ESP32-C3 GPIO5 Errata ADC-183 even without WiFi)
            is_adc_use = _is_adc_pin_assignment(function, protocol_bus)
            if gpio in adc2_gpios and is_adc_use:
                if wifi_enabled:
                    errors.append({
                        "gpio": gpio,
                        "code": ConflictType.ADC2_WIFI.value,
                        "message": f"GPIO{gpio} (ADC2) is unavailable on {self.variant} when WiFi "
                                   f"is active. Use ADC1 pins instead.",
                        "severity": "error"
                    })
                elif self.variant == "esp32c3" and gpio == 5:
                    warnings.append({
                        "gpio": gpio,
                        "code": ConflictType.ADC2_WIFI.value,
                        "message": "GPIO5 (ADC2_CH0) on ESP32-C3 is affected by Silicon Errata ADC-183 "
                                   "and disabled in ESP-IDF oneshot by default (requires "
                                   "CONFIG_ADC_ONESHOT_FORCE_USE_ADC2_ON_C3). Use ADC1 (GPIO0-4) instead.",
                        "severity": "warning"
                    })

            # Check 5: STRAPPING_PIN (warning - variant-specific)
            if gpio in strapping_pin_set:
                msg = strapping_msgs.get(
                    gpio,
                    f"Strapping pin on {self.variant} with boot implications."
                )
                warnings.append({
                    "gpio": gpio,
                    "code": ConflictType.STRAPPING_PIN.value,
                    "message": f"GPIO{gpio} is a strapping pin. {msg}",
                    "severity": "warning"
                })

            # Check 5b: UART0 USB serial pin warning
            uart0_group = self._groups.get("UART0")
            if uart0_group and gpio in uart0_group.pins.values():
                signal = [k for k, v in uart0_group.pins.items() if v == gpio][0]
                warnings.append({
                    "gpio": gpio,
                    "code": ConflictType.PERIPHERAL_GROUP.value,
                    "message": f"GPIO{gpio} is the UART0 {signal} pin (USB serial) on {self.variant}. "
                               f"Using it for peripherals may interfere with flashing and serial monitor.",
                    "severity": "warning"
                })

            # Check 5c: Native USB D-/D+ pin reuse warning (when used for non-USB peripherals)
            is_usb_bus = proto_lower in ("usb", "usb_host", "usb_otg", "usb_device", "usb_serial_jtag", "usj")
            if gpio in usb_pins_map and not is_usb_bus:
                if gpio in _USB_SERIAL_JTAG_PINS.get(self.variant, set()) or self.variant == "esp32s2":
                    impact = "Reassigning it disables native USB flashing/debugging (wire BOOT button for recovery)."
                else:
                    impact = "Reassigning it makes the native USB-OTG FS PHY on this pin pair unavailable."
                warnings.append({
                    "gpio": gpio,
                    "code": ConflictType.PERIPHERAL_GROUP.value,
                    "message": f"GPIO{gpio} is {usb_pins_map[gpio]} on {self.variant}. {impact}",
                    "severity": "warning"
                })

            # Check 5d: Silicon capability validation for built-in ESP32 tools
            if proto_lower in ("usb_host", "usb_otg", "usb_device", "usb"):
                if self.variant not in _USB_OTG_VARIANTS:
                    errors.append({
                        "gpio": gpio,
                        "code": ConflictType.RESOURCE_CONFLICT.value,
                        "message": f"{self.variant} has no USB-OTG hardware controller (USB-Serial/JTAG-only or no USB). "
                                   f"Use ESP32-S2, ESP32-S3, ESP32-H4, or ESP32-P4 for USB Host/Device OTG.",
                        "severity": "error"
                    })
                else:
                    valid_otg_gpios = _USB_OTG_PINS[self.variant]
                    if gpio not in valid_otg_gpios:
                        pin_str = "/".join(f"GPIO{p}" for p in sorted(valid_otg_gpios))
                        extra = " (or dedicated HS OTG package pads)" if self.variant == "esp32p4" else ""
                        errors.append({
                            "gpio": gpio,
                            "code": ConflictType.ALT_FUNCTION.value,
                            "message": f"GPIO{gpio} cannot carry USB-OTG D-/D+ on {self.variant}. "
                                       f"USB-OTG PHY pins are fixed at {pin_str}{extra}.",
                            "severity": "error"
                        })
                    else:
                        if proto_lower in ("usb_host", "usb_otg") and not usb_host_advisory_emitted:
                            usb_host_advisory_emitted = True
                            s3_note = (
                                " On ESP32-S3, OTG shares the PHY with USB-Serial/JTAG so auto-reset flashing stops working (hold BOOT to flash)."
                                if self.variant == "esp32s3" else ""
                            )
                            if self.variant == "esp32s3":
                                s3_otg_boot_advisory_emitted = True
                            p4_note = (
                                " On ESP32-P4 FS OTG (GPIO26/27), set usb_host_config_t.peripheral_map = BIT1; use dedicated HS pads for 480 Mbps."
                                if self.variant == "esp32p4" else ""
                            )
                            warnings.append({
                                "gpio": gpio,
                                "code": ConflictType.PERIPHERAL_GROUP.value,
                                "message": f"USB Host/OTG mode on {self.variant} requires an external 5V VBUS supply/boost + "
                                           f"current-limiting load switch (~500mA) and bulk cap when acting as host.{s3_note}{p4_note}",
                                "severity": "warning"
                            })
                        elif self.variant == "esp32s3" and not s3_otg_boot_advisory_emitted:
                            s3_otg_boot_advisory_emitted = True
                            warnings.append({
                                "gpio": gpio,
                                "code": ConflictType.PERIPHERAL_GROUP.value,
                                "message": "On ESP32-S3, USB-OTG Device/Host shares the PHY (GPIO19/20) with USB-Serial/JTAG, "
                                           "so auto-reset flashing stops working while OTG is active (hold BOOT and tap RESET to flash).",
                                "severity": "warning"
                            })
            elif proto_lower in ("usb_serial_jtag", "usj"):
                if self.variant not in _USB_SERIAL_JTAG_PINS:
                    errors.append({
                        "gpio": gpio,
                        "code": ConflictType.RESOURCE_CONFLICT.value,
                        "message": f"{self.variant} has no built-in USB-Serial/JTAG controller "
                                   f"(available on S3, C3, C5, C6, C61, H2, H4, P4, S31).",
                        "severity": "error"
                    })
                elif gpio not in _USB_SERIAL_JTAG_PINS[self.variant]:
                    pin_str = "/".join(f"GPIO{p}" for p in sorted(_USB_SERIAL_JTAG_PINS[self.variant]))
                    errors.append({
                        "gpio": gpio,
                        "code": ConflictType.ALT_FUNCTION.value,
                        "message": f"GPIO{gpio} cannot carry USB-Serial/JTAG D-/D+ on {self.variant}. "
                                   f"Fixed USB-Serial/JTAG pins: {pin_str}.",
                        "severity": "error"
                    })
            elif proto_lower == "touch":
                if self.variant not in _TOUCH_VARIANTS:
                    errors.append({
                        "gpio": gpio,
                        "code": ConflictType.RESOURCE_CONFLICT.value,
                        "message": f"{self.variant} has no built-in capacitive touch hardware. "
                                   f"Use ESP32, ESP32-S2, ESP32-S3, ESP32-H4, or ESP32-P4 (or an external touch IC).",
                        "severity": "error"
                    })
                elif self._get_touch_channel(gpio) is None:
                    errors.append({
                        "gpio": gpio,
                        "code": ConflictType.ALT_FUNCTION.value,
                        "message": f"GPIO{gpio} is not a capacitive touch pad on {self.variant} "
                                   f"(touch channels are hardware-fixed and cannot be routed via the GPIO matrix).",
                        "severity": "error"
                    })
                elif pull in ("down", "internal_down", "external_down"):
                    warnings.append({
                        "gpio": gpio,
                        "code": ConflictType.RESOURCE_CONFLICT.value,
                        "message": f"GPIO{gpio} (touch): never pull down or tie a capacitive touch pad to GND "
                                   f"(readings lock to a stuck constant).",
                        "severity": "warning"
                    })
            elif proto_lower == "dac":
                if self.variant not in _DAC_VARIANTS:
                    sdm_hint = " Use Sigma-Delta Modulation (protocol_bus='sdm') + passive RC filter instead." if self.variant in _SDM_VARIANTS else ""
                    errors.append({
                        "gpio": gpio,
                        "code": ConflictType.RESOURCE_CONFLICT.value,
                        "message": f"{self.variant} has no built-in 8-bit DAC (only ESP32 and ESP32-S2 among modeled variants).{sdm_hint}",
                        "severity": "error"
                    })
                elif self._get_dac_channel(gpio) is None:
                    dac_pins = "GPIO25/GPIO26" if self.variant == "esp32" else "GPIO17/GPIO18"
                    errors.append({
                        "gpio": gpio,
                        "code": ConflictType.ALT_FUNCTION.value,
                        "message": f"GPIO{gpio} is not a DAC pin on {self.variant}. Fixed DAC pins: {dac_pins}.",
                        "severity": "error"
                    })
            elif proto_lower == "pcnt" and self.variant not in _PCNT_VARIANTS:
                c3_hint = " On ESP32-C3, use the espressif/knob software decoder for rotary encoders." if self.variant == "esp32c3" else ""
                errors.append({
                    "gpio": gpio,
                    "code": ConflictType.RESOURCE_CONFLICT.value,
                    "message": f"{self.variant} has no hardware PCNT pulse counter.{c3_hint}",
                    "severity": "error"
                })
            elif proto_lower == "rmt" and self.variant not in _RMT_VARIANTS:
                errors.append({
                    "gpio": gpio,
                    "code": ConflictType.RESOURCE_CONFLICT.value,
                    "message": f"{self.variant} has no RMT peripheral (absent on ESP32-C2 and ESP32-C61).",
                    "severity": "error"
                })
            elif proto_lower == "sdm" and self.variant not in _SDM_VARIANTS:
                errors.append({
                    "gpio": gpio,
                    "code": ConflictType.RESOURCE_CONFLICT.value,
                    "message": f"{self.variant} has no Sigma-Delta Modulator (SDM) peripheral (absent on ESP32-C2 and ESP32-C61).",
                    "severity": "error"
                })
            elif proto_lower in ("twai", "can") and self.variant not in _TWAI_VARIANTS:
                errors.append({
                    "gpio": gpio,
                    "code": ConflictType.RESOURCE_CONFLICT.value,
                    "message": f"{self.variant} has no built-in TWAI/CAN controller (absent on ESP32-C2 and ESP32-C61).",
                    "severity": "error"
                })
            elif proto_lower in ("can_fd", "canfd") and self.variant not in _CAN_FD_VARIANTS:
                errors.append({
                    "gpio": gpio,
                    "code": ConflictType.RESOURCE_CONFLICT.value,
                    "message": f"{self.variant} does not support CAN FD in hardware. Use ESP32-C5, ESP32-H4, or ESP32-S31 (or external MCP2518FD).",
                    "severity": "error"
                })
            elif proto_lower in ("ana_cmpr", "comparator"):
                if self.variant not in _ANA_CMPR_VARIANTS:
                    errors.append({
                        "gpio": gpio,
                        "code": ConflictType.RESOURCE_CONFLICT.value,
                        "message": f"{self.variant} has no built-in Analog Comparator (supported on C5, C61, H2, H4, P4, S31).",
                        "severity": "error"
                    })
                elif gpio not in _ANA_CMPR_PINS[self.variant]:
                    pin_str = "/".join(f"GPIO{p}" for p in sorted(_ANA_CMPR_PINS[self.variant]))
                    errors.append({
                        "gpio": gpio,
                        "code": ConflictType.ALT_FUNCTION.value,
                        "message": f"GPIO{gpio} is not a fixed Analog Comparator pad on {self.variant} "
                                   f"(not GPIO-matrix routable). Fixed ana_cmpr pads: {pin_str}.",
                        "severity": "error"
                    })
            elif proto_lower == "parlio" and self.variant not in _PARLIO_VARIANTS:
                errors.append({
                    "gpio": gpio,
                    "code": ConflictType.RESOURCE_CONFLICT.value,
                    "message": f"{self.variant} has no PARLIO peripheral (supported on C5, C6, H2, H4, P4, S31).",
                    "severity": "error"
                })

            # Check 6: PSRAM_PIN
            if self._is_psram_reserved(gpio, module):
                if self.variant == "esp32s3":
                    psram_msg = (
                        f"GPIO{gpio} is hardwired to Octal PSRAM (DQ4-DQ7/DQS) on ESP32-S3 "
                        f"N4R8/N8R8/N16R8 (OCTAL_PSRAM) modules. Cannot assign user functions."
                    )
                elif self.variant == "esp32c5":
                    psram_msg = (
                        f"GPIO{gpio} (SPICS1) is reserved for external PSRAM on ESP32-C5 "
                        f"{module} modules. Cannot assign user functions."
                    )
                elif self.variant == "esp32c61":
                    psram_msg = (
                        f"GPIO{gpio} is reserved for in-package SiP PSRAM on ESP32-C61 "
                        f"{module} modules. Cannot assign user functions."
                    )
                else:
                    psram_msg = (
                        f"GPIO{gpio} is used for PSRAM on ESP32 {module} modules. "
                        f"Cannot assign user functions."
                    )
                errors.append({
                    "gpio": gpio,
                    "code": ConflictType.PSRAM_PIN.value,
                    "message": psram_msg,
                    "severity": "error"
                })

            # Check 7: BOOT_STATE - flash voltage pins with elevated risk
            # GPIO12 on base ESP32, GPIO45 on S2/S3
            variant_lower = self.variant.lower()
            flash_voltage_pin = None
            if variant_lower == "esp32" and gpio == 12:
                flash_voltage_pin = 12
            elif ("s2" in variant_lower or "s3" in variant_lower) and gpio == 45:
                flash_voltage_pin = 45

            if flash_voltage_pin is not None:
                if pull in ("up", "external_up", "internal_up") or "high" in function.lower():
                    warnings.append({
                        "gpio": gpio,
                        "code": ConflictType.STRAPPING_PIN.value,
                        "message": f"GPIO{gpio} with pull-up or HIGH output at boot "
                                   f"can set wrong flash voltage and damage the module. "
                                   f"Ensure external circuitry keeps it LOW at boot.",
                        "severity": "warning"
                    })

            # Check 8: MISSING_PULLUP
            if proto_lower in ("i2c", "onewire", "1wire", "1_wire"):
                if pull != "external_up":
                    warnings.append({
                        "gpio": gpio,
                        "code": ConflictType.MISSING_PULLUP.value,
                        "message": f"GPIO{gpio} ({protocol_bus.strip()}) requires external "
                                   f"pull-up (4.7k recommended). Internal ~45k is "
                                   f"too weak.",
                        "severity": "warning"
                    })

        # Check 9: PWM channel count (variant-aware, consistent with _categorize_pins)
        # Guard: only count dict entries — non-dicts were rejected with 'continue' above
        non_pwm_buses = {"i2c", "spi", "uart", "1wire", "1_wire", "onewire", "adc"} | _DEDICATED_PERIPHERAL_BUSES
        pwm_count = sum(
            1 for p in pins_list
            if isinstance(p, dict)
            and (
                _normalize_protocol(p.get("protocol_bus")) == "pwm"
                or (
                    _normalize_protocol(p.get("protocol_bus")) not in non_pwm_buses
                    and "PWM" in str(p.get("function") or "").upper()
                )
            )
        )
        max_pwm = self._get_max_pwm_channels()
        if pwm_count > max_pwm:
            warnings.append({
                "gpio": -1,
                "code": ConflictType.RESOURCE_CONFLICT.value,
                "message": f"{pwm_count} PWM pins requested but {self.variant} supports "
                           f"max {max_pwm} LEDC channels. Only the first {max_pwm} will be configured.",
                "severity": "warning"
            })

        # Check 10: Current estimation
        estimated_current = self._estimate_current(pins_list)

        if estimated_current > 200:
            errors.append({
                "gpio": -1,
                "code": ConflictType.ELECTRICAL_CURRENT.value,
                "message": f"Estimated total GPIO current {estimated_current}mA "
                           f"exceeds ESP32 safe limit of 200mA.",
                "severity": "error"
            })
        elif estimated_current > 160:
            warnings.append({
                "gpio": -1,
                "code": ConflictType.ELECTRICAL_CURRENT.value,
                "message": f"Estimated GPIO current {estimated_current}mA is "
                           f"approaching the 200mA limit.",
                "severity": "warning"
            })

        return ValidationResult(
            valid=len(errors) == 0,
            errors=errors,
            warnings=warnings,
            summary={
                "total_pins": len(pins_list),
                "errors": len(errors),
                "warnings": len(warnings),
                "current_draw_ma": estimated_current
            }
        )

    def _is_output_function(
        self, function: str, protocol_bus: str, direction: str = ""
    ) -> bool:
        """Check if a function implies output capability.

        Uses explicit ``direction`` field first when available, then falls
        back to keyword heuristics on ``function`` and ``protocol_bus``.
        """
        # 1. Honour explicit direction when provided
        dir_lower = (direction or "").lower().strip()
        if dir_lower in ("output", "out", "inout"):
            return True
        if dir_lower in ("input", "in"):
            return False

        # 2. Heuristic fallback
        func_lower = (function or "").lower()
        proto_lower = (protocol_bus or "").lower()

        # Tokenize on non-alphanumeric boundaries for word-level matching
        tokens = set(re.split(r'[^a-z0-9]+', func_lower))

        # Long keywords safe for substring matching
        output_substr = ["output", "led", "relay", "motor", "mosi", "sclk",
                        "dout", "reset", "enable", "ws2812", "neopixel"]
        input_substr = ["miso", "din", "input", "analog_in"]

        # Short keywords require exact token match to avoid false positives
        # (e.g., "rx" in "matrix", "en" in "screen", "cs" in "physics")
        output_tokens = {"tx", "cs", "ss", "en", "rst", "clk", "pwm", "out"}
        input_tokens = {"rx", "adc"}

        # Check input signals first
        for keyword in input_substr:
            if keyword in func_lower:
                return False
        if tokens & input_tokens:
            return False

        # Check output signals
        for keyword in output_substr:
            if keyword in func_lower:
                return True
        if tokens & output_tokens:
            return True

        # Protocol-based detection
        proto_norm = _normalize_protocol(proto_lower)
        if proto_norm in ("pwm", "dac", "sdm"):
            return True
        if proto_norm == "gpio" and "out" in func_lower:
            return True

        return False

    def _estimate_current(self, pins_list: List[Dict[str, Any]]) -> float:
        """
        Estimate total current draw from pin assignments.

        Uses 5mA per output pin as default estimate for ESP32.
        Non-dict entries are skipped (they are rejected during validation).
        """
        total = 0.0
        for pin_assignment in pins_list:
            if not isinstance(pin_assignment, dict):
                continue
            function = str(pin_assignment.get("function") or "")
            protocol_bus = str(pin_assignment.get("protocol_bus") or "")
            direction = str(pin_assignment.get("direction") or "")

            if self._is_output_function(function, protocol_bus, direction):
                total += 5.0  # mA estimated draw per output pin (ESP32 default)

        return total

    # ESP32 strapping pins with boot behavior descriptions
    _STRAPPING_MSGS_ESP32 = {
        0: "Must be HIGH at boot (default pull-up). Ensure external circuit does not pull LOW during reset.",
        2: "Must be LOW at boot for download mode. Avoid external pull-ups that conflict.",
        5: "Controls SDIO timing. Default pull-up. Usually safe for general use.",
        12: "Sets flash voltage (LOW=3.3V, HIGH=1.8V). CRITICAL: Ensure LOW at boot via 10kΩ pull-down if using 3.3V flash.",
        15: "Controls UART boot log output. Default pull-up. Usually safe for general use.",
    }

    # ESP32-S2 strapping pins
    _STRAPPING_MSGS_ESP32S2 = {
        0: "Must be HIGH for normal boot (default pull-up).",
        45: "VDD_SPI voltage select. CRITICAL: If HIGH at boot, selects 1.8V which can damage 3.3V flash.",
        46: "Controls boot mode. Must be LOW for SPI boot.",
    }

    # ESP32-S3 strapping pins
    _STRAPPING_MSGS_ESP32S3 = {
        0: "Must be HIGH for normal boot (default pull-up).",
        3: "JTAG signal source select. Default pull-up.",
        45: "VDD_SPI voltage select. CRITICAL: If HIGH at boot, selects 1.8V which can damage 3.3V flash.",
        46: "Controls boot mode and ROM log output. Must be LOW for SPI boot.",
    }

    # ESP32-C2 strapping pins
    _STRAPPING_MSGS_ESP32C2 = {
        8: "Controls boot mode and ROM log output.",
        9: "Primary boot mode select (HIGH=SPI boot, LOW=Download mode). Typically tied to BOOT button.",
    }

    # ESP32-C3 strapping pins
    _STRAPPING_MSGS_ESP32C3 = {
        2: "Controls boot mode. Must be HIGH for normal boot.",
        8: "Controls boot mode and ROM log output.",
        9: "Controls boot mode. Must be HIGH for normal boot.",
    }

    # ESP32-C5 strapping pins
    _STRAPPING_MSGS_ESP32C5 = {
        2: "MTMS - JTAG / strapping signal.",
        3: "MTDI - JTAG / strapping signal.",
        7: "JTAG signal source select (floating at reset).",
        25: "Strapping pin sampled at reset.",
        26: "Strapping pin sampled at reset.",
        27: "Boot mode strapping pin.",
        28: "Primary boot mode select (typically tied to BOOT button). Must be HIGH for normal SPI boot.",
    }

    # ESP32-C6 strapping pins
    _STRAPPING_MSGS_ESP32C6 = {
        4: "MTMS - JTAG signal.",
        5: "MTDI - JTAG signal.",
        8: "Controls boot mode.",
        9: "Controls boot mode. Must be HIGH for normal boot.",
        15: "Controls boot mode.",
    }

    # ESP32-C61 strapping pins
    _STRAPPING_MSGS_ESP32C61 = {
        3: "Strapping pin sampled at reset.",
        4: "Strapping pin sampled at reset.",
        7: "Strapping pin sampled at reset.",
        8: "Controls boot mode.",
        9: "Primary boot mode select. Keep HIGH for normal SPI boot; avoid heavy capacitive load.",
    }

    # ESP32-H2 strapping pins
    _STRAPPING_MSGS_ESP32H2 = {
        2: "Strapping pin sampled at reset.",
        3: "Strapping pin sampled at reset.",
        8: "Controls boot mode and ROM log output.",
        9: "Primary boot mode select (HIGH=SPI boot, LOW=Download mode).",
        25: "Strapping pin sampled at reset.",
    }

    # ESP32-H4 strapping pins
    _STRAPPING_MSGS_ESP32H4 = {
        13: "Works with GPIO14 for boot mode configuration.",
        14: "Primary boot mode select (internal weak pull-up; LOW at reset enters Serial Download mode).",
    }

    # ESP32-P4 strapping pins
    _STRAPPING_MSGS_ESP32P4 = {
        34: "Controls JTAG signal source selection.",
        35: "Boot mode select (internal weak pull-up). Sampled at reset.",
        36: "Boot mode select and ROM log printing control.",
        37: "Boot mode select (also default UART0 TXD).",
        38: "Boot mode select (also default UART0 RXD).",
    }

    # ESP32 ADC1 channels (always available)
    _ADC1_CHANNELS_ESP32 = {
        36: 0, 37: 1, 38: 2, 39: 3, 32: 4, 33: 5, 34: 6, 35: 7
    }

    # ESP32 ADC2 channels (unavailable during WiFi)
    _ADC2_CHANNELS_ESP32 = {
        4: 0, 0: 1, 2: 2, 15: 3, 13: 4, 12: 5, 14: 6, 27: 7, 25: 8, 26: 9
    }

    # ESP32-C61 ADC1 channels
    _ADC1_CHANNELS_ESP32C61 = {
        1: 0, 3: 1, 4: 2, 5: 3
    }

    def _get_flash_pins(self) -> Set[int]:
        """
        Get the flash SPI pins for the current variant.

        Each ESP32 variant reserves different GPIO ranges for flash SPI.
        """
        return _FLASH_PINS_BY_VARIANT.get(self.variant.lower(), _FLASH_PINS_ESP32)

    def _get_strapping_pin_set(self) -> Set[int]:
        """Get the set of strapping pin numbers for the current variant."""
        return set(self._get_strapping_pins().keys())

    def _get_strapping_pins(self) -> Dict[int, str]:
        """Get the strapping pins with messages for the current variant."""
        variant_map = {
            "esp32": self._STRAPPING_MSGS_ESP32,
            "esp32s2": self._STRAPPING_MSGS_ESP32S2,
            "esp32s3": self._STRAPPING_MSGS_ESP32S3,
            "esp32c2": self._STRAPPING_MSGS_ESP32C2,
            "esp32c3": self._STRAPPING_MSGS_ESP32C3,
            "esp32c5": self._STRAPPING_MSGS_ESP32C5,
            "esp32c6": self._STRAPPING_MSGS_ESP32C6,
            "esp32c61": self._STRAPPING_MSGS_ESP32C61,
            "esp32h2": self._STRAPPING_MSGS_ESP32H2,
            "esp32h4": self._STRAPPING_MSGS_ESP32H4,
            "esp32p4": self._STRAPPING_MSGS_ESP32P4,
        }
        return variant_map.get(self.variant.lower(), self._STRAPPING_MSGS_ESP32)

    def _get_adc_info(self, gpio: int) -> Optional[str]:
        """Get ADC channel info for a GPIO pin (variant-aware)."""
        variant_lower = self.variant.lower()
        if variant_lower in ("esp32s2", "esp32s3"):
            # ESP32-S2/S3: GPIO1-10 = ADC1, GPIO11-20 = ADC2
            if 1 <= gpio <= 10:
                return f"ADC1_CH{gpio - 1}"
            elif 11 <= gpio <= 20:
                return f"ADC2_CH{gpio - 11}"
            return None
        elif variant_lower == "esp32c2":
            # ESP32-C2: GPIO0-4 = ADC1 (CH0-CH4)
            if 0 <= gpio <= 4:
                return f"ADC1_CH{gpio}"
            return None
        elif variant_lower == "esp32c3":
            # ESP32-C3: GPIO0-4 = ADC1 (CH0-CH4), GPIO5 = ADC2_CH0 (Errata ADC-183 / WiFi conflict)
            if 0 <= gpio <= 4:
                return f"ADC1_CH{gpio}"
            if gpio == 5:
                return "ADC2_CH0"
            return None
        elif variant_lower == "esp32c5":
            # ESP32-C5: GPIO1-6 = ADC1 (CH0-CH5)
            if 1 <= gpio <= 6:
                return f"ADC1_CH{gpio - 1}"
            return None
        elif variant_lower == "esp32c6":
            # ESP32-C6: GPIO0-6 = ADC1 (CH0-CH6)
            if 0 <= gpio <= 6:
                return f"ADC1_CH{gpio}"
            return None
        elif variant_lower == "esp32c61":
            if gpio in self._ADC1_CHANNELS_ESP32C61:
                return f"ADC1_CH{self._ADC1_CHANNELS_ESP32C61[gpio]}"
            return None
        elif variant_lower == "esp32h2":
            # ESP32-H2: GPIO1-5 = ADC1 (CH0-CH4)
            if 1 <= gpio <= 5:
                return f"ADC1_CH{gpio - 1}"
            return None
        elif variant_lower == "esp32p4":
            # ESP32-P4: GPIO16-23 = ADC1, GPIO49-54 = ADC2 (no wireless radio)
            if 16 <= gpio <= 23:
                return f"ADC1_CH{gpio - 16}"
            elif 49 <= gpio <= 54:
                return f"ADC2_CH{gpio - 49}"
            return None
        elif variant_lower == "esp32h4":
            # ESP32-H4 ADC1 pin mapping depends on target soc/adc_channel.h; return None to emit verify comment
            return None
        else:
            # Original ESP32
            if gpio in self._ADC1_CHANNELS_ESP32:
                return f"ADC1_CH{self._ADC1_CHANNELS_ESP32[gpio]}"
            elif gpio in self._ADC2_CHANNELS_ESP32:
                return f"ADC2_CH{self._ADC2_CHANNELS_ESP32[gpio]}"
            return None

    def _is_adc2_pin(self, gpio: int) -> bool:
        """Check if a GPIO is an ADC2 pin (variant-aware)."""
        return gpio in self._get_adc2_gpios()

    def _normalize_pins(self, pins_list: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Normalize pin dicts to ensure all string fields are non-None."""
        normalized = []
        for pin in pins_list:
            if not isinstance(pin, dict):
                continue
            p = dict(pin)
            for field in ("function", "protocol_bus", "device", "notes", "pull", "direction"):
                p[field] = str(p.get(field) or "")
            # Coerce gpio to int — reject non-numeric and fractional values
            raw_gpio = p.get("gpio", 0)
            if isinstance(raw_gpio, bool):
                raise ValueError(f"Invalid gpio value '{raw_gpio}': must be an integer, not boolean")
            if isinstance(raw_gpio, float) and raw_gpio != int(raw_gpio):
                raise ValueError(f"Invalid gpio value '{raw_gpio}': must be an integer, not float")
            try:
                p["gpio"] = int(raw_gpio if raw_gpio is not None else 0)
            except (TypeError, ValueError):
                raise ValueError(f"Invalid gpio value '{raw_gpio}': must be an integer")
            # Coerce speed_hz to int — reject non-numeric values
            raw_speed = p.get("speed_hz", 0)
            try:
                p["speed_hz"] = int(raw_speed if raw_speed is not None else 0)
            except (TypeError, ValueError):
                raise ValueError(f"Invalid speed_hz value '{raw_speed}': must be an integer")
            normalized.append(p)
        return normalized

    @staticmethod
    def _sanitize_comment(text: Any) -> str:
        """Sanitize a string for safe inclusion in C/C++ comments.

        Removes block comment delimiters, newlines, and trailing backslashes
        that could break block comments or splice the next line into a // comment.
        """
        cleaned = str(text or "")
        while "*/" in cleaned or "/*" in cleaned:
            cleaned = cleaned.replace("*/", "").replace("/*", "")
        cleaned = cleaned.replace("\n", " ").replace("\r", " ")
        while cleaned.rstrip().endswith("\\"):
            cleaned = cleaned.rstrip().rstrip("\\")
        return cleaned

    def _sanitize_var_name(self, name: str, gpio: int, function: str, uppercase: bool = False) -> str:
        """
        Convert a device name to a valid C identifier.

        Args:
            name: Device name (may be empty).
            gpio: GPIO number (used if name is empty).
            function: Function name (used if name is empty).
            uppercase: If True, return UPPER_CASE for constants.

        Returns:
            Valid C identifier.
        """
        if not name or not name.strip():
            name = f"{function}_{gpio}"

        # Replace non-alphanumeric with underscore
        result = ""
        for char in name:
            if char.isalnum():
                result += char
            elif char in (" ", "-", "_"):
                result += "_"

        # Remove consecutive underscores
        while "__" in result:
            result = result.replace("__", "_")

        # Remove leading/trailing underscores
        result = result.strip("_")

        # Ensure it doesn't start with a digit
        if result and result[0].isdigit():
            result = "dev_" + result

        if not result:
            result = f"gpio_{gpio}"

        if uppercase:
            return result.upper()
        return result.lower()

    def _categorize_pins(
        self, pins_list: List[Dict[str, Any]]
    ) -> Dict[str, List[Dict[str, Any]]]:
        """Categorize pins by protocol/function."""
        categories = {
            "i2c": [],
            "spi": [],
            "uart": [],
            "pwm": [],
            "onewire": [],
            "adc": [],
            "peripheral": [],
            "gpio_output": [],
            "gpio_input": [],
        }

        for pin in pins_list:
            protocol = _normalize_protocol(pin.get("protocol_bus"))
            function = (pin.get("function") or "").upper()

            if protocol == "i2c":
                categories["i2c"].append(pin)
            elif protocol == "spi":
                categories["spi"].append(pin)
            elif protocol == "uart":
                categories["uart"].append(pin)
            elif protocol in _DEDICATED_PERIPHERAL_BUSES:
                categories["peripheral"].append(pin)
            elif protocol == "pwm" or (protocol not in ("1wire", "1_wire", "onewire", "adc") and "PWM" in function):
                categories["pwm"].append(pin)
            elif protocol in ("1wire", "1_wire", "onewire") or "1-WIRE" in function:
                categories["onewire"].append(pin)
            elif _is_adc_pin_assignment(pin.get("function", ""), pin.get("protocol_bus", "")):
                categories["adc"].append(pin)
            elif self._is_output_function(
                pin.get("function", ""), pin.get("protocol_bus", ""),
                pin.get("direction", "")
            ):
                categories["gpio_output"].append(pin)
            else:
                # Default: treat as input (includes INPUT, unknown functions, empty protocol)
                categories["gpio_input"].append(pin)

        return categories

    def _build_wiring_note(
        self,
        gpio: int,
        function: str,
        protocol: str,
        device: str,
        pull: str,
        notes: str
    ) -> str:
        """Build a wiring note for a single ESP32 pin."""
        func_upper = function.upper()
        device_str = device if device else "device"

        # Determine context based on protocol and function
        if protocol == "i2c":
            if "sda" in function.lower():
                context = "SDA"
            elif "scl" in function.lower():
                context = "SCL"
            else:
                context = function
        elif protocol == "spi":
            context = function  # MOSI, MISO, SCLK, CS
        elif protocol == "uart":
            context = f"{function} (cross TX↔RX with device)"
        elif protocol == "adc" or "ADC" in func_upper:
            adc_info = self._get_adc_info(gpio)
            if adc_info:
                context = f"analog input ({adc_info})"
            else:
                context = "analog input"
        elif func_upper == "OUTPUT":
            context = "anode via 330Ω resistor" if "led" in device.lower() else "output"
        elif func_upper == "INPUT":
            if pull in ("internal_up", "up"):
                context = "input with internal pull-up"
            elif pull in ("internal_down", "down"):
                context = "input with internal pull-down"
            elif pull == "external_up":
                context = "input with external pull-up"
            elif pull == "external_down":
                context = "input with external pull-down"
            else:
                context = "input"
        else:
            context = function

        note = f"Connect {device_str} {context} to GPIO{gpio}"

        if notes:
            note += f". {notes}"

        # Add strapping pin warning if applicable
        strapping_pins = self._get_strapping_pins()
        if gpio in strapping_pins:
            note += f". ⚠ STRAPPING PIN: {strapping_pins[gpio]}"

        return note

    def generate_config(self, assignment: Dict[str, Any]) -> GenerationResult:
        """
        Generate platform configuration for an ESP32 pin assignment.

        Produces sdkconfig hints (as comments), wiring notes, and warnings
        for the given assignment. ESP32 configures everything in code,
        so config_lines are informational.

        Args:
            assignment: Pin assignment dict with keys: platform, variant,
                module, wifi_enabled, pins (list of pin assignments).

        Returns:
            GenerationResult with config_lines, wiring_notes, warnings,
            and empty init_code (code is produced by generate_code()).
        """
        pins_list = self._normalize_pins(assignment.get("pins", []))
        module = assignment.get("module", self.module)
        wifi_enabled = assignment.get("wifi_enabled", False)

        # Normalize module
        if module:
            module_upper = str(module).upper().strip()
            module = _MODULE_ALIASES.get(module_upper, module_upper)

        config_lines = []  # type: List[str]
        wiring_notes = []  # type: List[str]
        warnings = []  # type: List[str]

        # Categorize pins
        categories = self._categorize_pins(pins_list)

        # Build config_lines (informational comments for ESP-IDF v5.5/v6.0)
        config_lines.append(f"# ESP32 Configuration Notes ({self.variant}, module={module})")
        config_lines.append(f"# Target: idf.py set-target {self.variant}")
        config_lines.append("")

        cmake_requires = ["esp_driver_gpio"]
        if categories["i2c"]:
            cmake_requires.append("esp_driver_i2c")
        if categories["spi"]:
            cmake_requires.append("esp_driver_spi")
        if categories["uart"]:
            cmake_requires.append("esp_driver_uart")
        if categories["pwm"]:
            cmake_requires.append("esp_driver_ledc")
        if categories["adc"]:
            cmake_requires.append("esp_adc")
        extra_protos = {_normalize_protocol(p.get("protocol_bus")) for p in pins_list}
        proto_to_cmake = [
            ({"touch"}, "esp_driver_touch_sens"),
            ({"dac"}, "esp_driver_dac"),
            ({"sdm"}, "esp_driver_sdm"),
            ({"rmt"}, "esp_driver_rmt"),
            ({"pcnt"}, "esp_driver_pcnt"),
            ({"twai", "can", "can_fd", "canfd"}, "esp_driver_twai"),
            ({"ana_cmpr", "comparator"}, "esp_driver_ana_cmpr"),
            ({"parlio"}, "esp_driver_parlio"),
            ({"usb_host", "usb_otg"}, "usb"),
            ({"usb_device"}, "esp_tinyusb"),
            ({"usb_serial_jtag", "usj"}, "esp_driver_usb_serial_jtag"),
        ]
        for keys, comp in proto_to_cmake:
            if extra_protos & keys and comp not in cmake_requires:
                cmake_requires.append(comp)
        config_lines.append(f"# ESP-IDF v6.0 CMakeLists.txt REQUIRES: {' '.join(cmake_requires)}")
        if extra_protos & {"usb_host", "usb_otg"}:
            config_lines.append('# ESP-IDF v6.0+ managed component: idf.py add-dependency "espressif/usb"')
        if "usb_device" in extra_protos:
            config_lines.append('# Managed component: idf.py add-dependency "espressif/esp_tinyusb"')
        if "usb" in extra_protos:
            config_lines.append('# Specify protocol_bus="usb_host" (espressif/usb) or "usb_device" (espressif/esp_tinyusb)')

        if wifi_enabled:
            if self.variant in _NO_WIFI_VARIANTS:
                warnings.append(
                    f"{self.variant} does not have a Wi-Fi radio (BLE + 802.15.4 only)."
                )
            elif self.variant == "esp32p4":
                config_lines.append("# Note: ESP32-P4 has no onboard Wi-Fi; use ESP-Hosted-MCU (ESP32-C6/C5) for Wi-Fi")
            else:
                config_lines.append("# sdkconfig: CONFIG_ESP_WIFI_ENABLED=y")
                if self._get_adc2_gpios():
                    config_lines.append("# Note: ADC2 pins unavailable during WiFi operation")

        if categories["i2c"]:
            config_lines.append("# I2C configured via modern driver/i2c_master.h (ESP-IDF v5.2+/v6.0)")

        if categories["spi"]:
            config_lines.append("# SPI configured via driver/spi_master.h")

        if categories["uart"]:
            config_lines.append("# UART configured via driver/uart.h")

        if categories["pwm"]:
            config_lines.append("# LEDC PWM configured via driver/ledc.h")

        if categories["adc"]:
            config_lines.append("# ADC configured via modern esp_adc/adc_oneshot.h (ESP-IDF v5.0+/v6.0)")

        if categories["onewire"]:
            config_lines.append("# 1-Wire configured in code")

        config_lines.append("")

        # Add pin documentation
        for pin in pins_list:
            gpio = pin.get("gpio", 0)
            function = pin.get("function", "")
            device = pin.get("device", "")
            config_lines.append(f"# GPIO{gpio}: {device} ({function})")

        # Build wiring notes for each pin
        strapping_pins = self._get_strapping_pins()
        strapping_gpios_used = []

        for pin in pins_list:
            gpio = pin.get("gpio", 0)
            function = pin.get("function", "")
            protocol = _normalize_protocol(pin.get("protocol_bus"))
            device = pin.get("device", "")
            pull = pin.get("pull", "none")
            notes = pin.get("notes", "")

            wiring_note = self._build_wiring_note(
                gpio, function, protocol, device, pull, notes
            )
            wiring_notes.append(wiring_note)

            # Track strapping pins for warnings
            if gpio in strapping_pins:
                strapping_gpios_used.append(gpio)

        # Add protocol-level wiring notes
        if categories["i2c"]:
            all_have_external_pullup = all(
                (p.get("pull") or "") == "external_up" for p in categories["i2c"]
            )
            if not all_have_external_pullup:
                wiring_notes.append(
                    "Add 4.7kΩ pull-up resistors on SDA and SCL to 3.3V"
                )

        if categories["onewire"]:
            wiring_notes.append(
                "Add 4.7kΩ pull-up resistor on 1-Wire data line to 3.3V"
            )

        if extra_protos & {"usb_host", "usb_otg"}:
            wiring_notes.append(
                "USB Host/OTG: provide external 5V VBUS supply/boost + 500mA current-limit load switch + 100-150uF VBUS bulk cap when acting as host"
            )
        if "touch" in extra_protos:
            wiring_notes.append(
                "Capacitive Touch: add 470Ω-1kΩ series ESD resistor near MCU pin; never tie pad to GND"
            )
        if "sdm" in extra_protos:
            wiring_notes.append(
                "Sigma-Delta (SDM): add passive RC low-pass filter (e.g. 1kΩ + 100nF) to smooth analog output"
            )
        if extra_protos & {"twai", "can", "can_fd", "canfd"}:
            wiring_notes.append(
                "TWAI/CAN: connect external 3.3V CAN transceiver (e.g. SN65HVD230 or TJA1051T/3) with 120Ω bus termination"
            )

        # Add module-specific PSRAM wiring note (derived from _is_psram_reserved)
        reserved_psram = sorted(
            p for p in self._get_psram_pins() if self._is_psram_reserved(p, module)
        )
        if reserved_psram:
            pin_list = ", ".join(f"GPIO{p}" for p in reserved_psram)
            wiring_notes.append(
                f"Note: {pin_list} reserved for PSRAM on {self.variant} {module} modules and cannot be used."
            )

        # Add power note
        wiring_notes.append(
            "Power: ESP32 operates at 3.3V logic. Do not apply 5V to GPIO pins."
        )

        # Generate warnings
        # Strapping pin warnings - variant-aware (always use normalized self.variant)
        variant_lower = self.variant.lower()
        # Determine which GPIO has flash voltage risk for this variant
        flash_voltage_gpio = None
        if variant_lower == "esp32":
            flash_voltage_gpio = 12
        elif "s2" in variant_lower or "s3" in variant_lower:
            flash_voltage_gpio = 45

        for gpio in strapping_gpios_used:
            if gpio == flash_voltage_gpio:
                # Elevated severity for flash voltage pins
                warnings.append(
                    f"GPIO{gpio} is a strapping pin that sets flash voltage. "
                    f"CRITICAL: If pulled HIGH at boot, it selects 1.8V flash which can damage "
                    f"3.3V flash chips. Ensure GPIO{gpio} is LOW at boot via 10kΩ pull-down resistor."
                )
            else:
                warnings.append(
                    f"GPIO{gpio} is a strapping pin: {strapping_pins[gpio]}"
                )

        # ADC2 + WiFi warnings
        if wifi_enabled:
            for pin in pins_list:
                gpio = pin.get("gpio", 0)
                is_adc_use = _is_adc_pin_assignment(
                    pin.get("function", ""), pin.get("protocol_bus", "")
                )
                if is_adc_use and self._is_adc2_pin(gpio):
                    warnings.append(
                        f"GPIO{gpio} uses ADC2 which is unavailable during WiFi. "
                        f"Consider ADC1 pins instead."
                    )

        # PSRAM module pin conflict warning
        for pin in pins_list:
            gpio = pin.get("gpio", 0)
            if self._is_psram_reserved(gpio, module):
                warnings.append(
                    f"GPIO{gpio} is unavailable on {self.variant} {module} modules (PSRAM conflict)"
                )

        return GenerationResult(
            config_lines=config_lines,
            init_code="",
            wiring_notes=wiring_notes,
            warnings=warnings,
            alternatives=[]
        )

    def generate_code(self, assignment: Dict[str, Any], framework: str) -> str:
        """
        Generate initialization code for an ESP32 pin assignment.

        Produces complete, syntactically valid source code for the specified
        framework (Arduino C++ or ESP-IDF C).

        Args:
            assignment: Pin assignment dict (same format as validate() input).
            framework: Target framework - "arduino" or "espidf".

        Returns:
            Complete source file as a string.

        Raises:
            ValueError: If the framework is not supported.
        """
        framework = framework.lower()
        if framework not in ("arduino", "espidf"):
            raise ValueError(
                f"Unsupported ESP32 framework: {framework}. "
                f"Use 'arduino' or 'espidf'."
            )

        if framework == "arduino":
            return self._generate_arduino_code(assignment)
        else:
            return self._generate_espidf_code(assignment)

    def _build_header_comment(
        self,
        assignment: Dict[str, Any],
        framework: str,
        pins_list: Optional[List[Dict[str, Any]]] = None,
    ) -> str:
        """Build the header comment for generated code."""
        if pins_list is None:
            pins_list = self._normalize_pins(assignment.get("pins", []))
        variant = self._sanitize_comment(assignment.get("variant") or self.variant)

        lines = ["/**"]
        lines.append(f" * GPIO initialization for ESP32 ({variant})")
        lines.append(f" * Framework: {framework}")
        lines.append(" *")
        lines.append(" * Pin assignments:")

        for pin in pins_list:
            gpio = pin.get("gpio", 0)
            protocol = self._sanitize_comment(pin.get("protocol_bus"))
            function = self._sanitize_comment(pin.get("function"))
            device = self._sanitize_comment(pin.get("device"))
            lines.append(f" *   GPIO{gpio} - {protocol} {function} ({device})")

        lines.append(" *")
        lines.append(f" * Board: ESP32 {variant}")
        lines.append(" */")
        return "\n".join(lines)

    @staticmethod
    def _unique_onewire_pins(categories: Dict[str, List[Dict[str, Any]]]) -> List[Dict[str, Any]]:
        """Deduplicate 1-Wire pins by GPIO so shared buses instantiate one OneWire object."""
        seen_gpios = set()  # type: Set[int]
        unique = []
        for pin in categories["onewire"]:
            gpio = pin.get("gpio", 0)
            if gpio not in seen_gpios:
                seen_gpios.add(gpio)
                unique.append(pin)
        return unique

    def _unique_i2c_devices(
        self, categories: Dict[str, List[Dict[str, Any]]]
    ) -> List[tuple]:
        """Collect unique I2C devices as (const_name, safe_device, speed_hz) tuples."""
        devices: List[tuple] = []
        index_by_const: Dict[str, int] = {}
        for pin in categories["i2c"]:
            device = str(pin.get("device") or "")
            if not device:
                continue
            const_name = self._sanitize_var_name(device, 0, "i2c", uppercase=True)
            speed = pin.get("speed_hz", 0)
            dev_speed = speed if (speed and speed > 0) else None
            if const_name not in index_by_const:
                index_by_const[const_name] = len(devices)
                devices.append((const_name, self._sanitize_comment(device), dev_speed))
            elif dev_speed is not None:
                idx = index_by_const[const_name]
                existing_const, existing_safe, existing_speed = devices[idx]
                if existing_speed is None or dev_speed < existing_speed:
                    devices[idx] = (existing_const, existing_safe, dev_speed)
        return devices

    @staticmethod
    def _get_i2c_bus_freq(categories: Dict[str, List[Dict[str, Any]]]) -> int:
        """Return first positive speed_hz on the I2C bus, defaulting to 100000 Hz."""
        for pin in categories["i2c"]:
            speed = pin.get("speed_hz", 0)
            if speed and speed > 0:
                return speed
        return 100000

    def _iter_pin_definitions(
        self, pins_list: List[Dict[str, Any]], symbol_map: Dict[int, str]
    ) -> List[tuple]:
        """Yield unique (gpio, const_name, comment) entries deduplicated by GPIO."""
        entries = []
        emitted_gpios = set()  # type: Set[int]

        for pin in pins_list:
            gpio = pin.get("gpio", 0)
            if gpio in emitted_gpios:
                continue
            emitted_gpios.add(gpio)
            device = self._sanitize_comment(pin.get("device"))
            notes = self._sanitize_comment(pin.get("notes"))
            const_name = symbol_map.get(gpio, f"GPIO{gpio}")

            comment = f"  // {device}" if device else ""
            if notes:
                comment = f"  // {notes}" if not comment else f"{comment} - {notes}"

            entries.append((gpio, const_name, comment))

        return entries

    def _generate_arduino_code(self, assignment: Dict[str, Any]) -> str:
        """Generate Arduino framework code for ESP32."""
        pins_list = self._normalize_pins(assignment.get("pins", []))
        categories = self._categorize_pins(pins_list)

        lines = []

        # Header comment
        lines.append(self._build_header_comment(assignment, "Arduino", pins_list=pins_list))
        lines.append("")

        # Includes
        includes = self._build_arduino_includes(categories)
        lines.extend(includes)
        lines.append("")

        # Build canonical symbol map once, reuse everywhere
        symbol_map = self._build_pin_symbol_map(pins_list)

        # Pin definitions
        pin_defs = self._build_arduino_pin_definitions(pins_list, symbol_map)
        if pin_defs:
            lines.append("// Pin definitions")
            lines.extend(pin_defs)
            lines.append("")

        # I2C address constants
        i2c_addrs = self._build_i2c_address_constants(categories)
        if i2c_addrs:
            lines.extend(i2c_addrs)
            lines.append("")

        # 1-Wire objects
        onewire_objs = self._build_arduino_onewire_objects(categories, symbol_map)
        if onewire_objs:
            lines.extend(onewire_objs)
            lines.append("")

        # PWM channel tracking
        pwm_channels = self._build_arduino_pwm_channels(categories, symbol_map)
        if pwm_channels:
            lines.extend(pwm_channels)
            lines.append("")

        # Setup function
        lines.append("void setup() {")
        lines.append("    Serial.begin(115200);")
        lines.append("")

        # I2C initialization
        if categories["i2c"]:
            i2c_init = self._build_arduino_i2c_init(categories, symbol_map)
            lines.extend(i2c_init)
            lines.append("")

        # SPI initialization
        if categories["spi"]:
            spi_init = self._build_arduino_spi_init(categories, symbol_map)
            lines.extend(spi_init)
            lines.append("")

        # UART initialization
        if categories["uart"]:
            uart_init = self._build_arduino_uart_init(categories, symbol_map)
            lines.extend(uart_init)
            lines.append("")

        # GPIO outputs
        if categories["gpio_output"]:
            lines.append("    // GPIO outputs")
            for pin in categories["gpio_output"]:
                gpio = pin.get("gpio", 0)
                const_name = symbol_map.get(gpio, f"GPIO{gpio}")
                lines.append(f"    pinMode({const_name}_PIN, OUTPUT);")
                lines.append(f"    digitalWrite({const_name}_PIN, LOW);")
            lines.append("")

        # GPIO inputs
        if categories["gpio_input"]:
            input_only_pins = self._get_input_only_pins()
            lines.append("    // GPIO inputs")
            for pin in categories["gpio_input"]:
                gpio = pin.get("gpio", 0)
                pull = pin.get("pull", "none")
                const_name = symbol_map.get(gpio, f"GPIO{gpio}")
                # Input-only pins have no internal pulls — always use plain INPUT
                if gpio in input_only_pins:
                    lines.append(f"    pinMode({const_name}_PIN, INPUT);  // input-only, use external pull")
                elif pull in ("internal_up", "up"):
                    lines.append(f"    pinMode({const_name}_PIN, INPUT_PULLUP);")
                elif pull in ("internal_down", "down"):
                    lines.append(f"    pinMode({const_name}_PIN, INPUT_PULLDOWN);")
                else:
                    lines.append(f"    pinMode({const_name}_PIN, INPUT);")
            lines.append("")

        # PWM setup
        if categories["pwm"]:
            pwm_setup = self._build_arduino_pwm_setup(categories, symbol_map)
            lines.extend(pwm_setup)
            lines.append("")

        # ADC setup
        if categories["adc"]:
            lines.append("    // ADC setup")
            lines.append("    analogReadResolution(12);  // 12-bit (0-4095)")
            lines.append("    // analogSetAttenuation(ADC_11db);  // Full range 0-3.3V")
            lines.append("")

        # 1-Wire setup
        unique_onewire = self._unique_onewire_pins(categories)
        if unique_onewire:
            lines.append("    // 1-Wire setup")
            for i, _pin in enumerate(unique_onewire):
                suffix = f"_{i}" if len(unique_onewire) > 1 else ""
                lines.append(f"    sensors{suffix}.begin();")
            lines.append("")

        # Dedicated hardware peripheral pins (do NOT call pinMode on USB/Touch/DAC/SDM/TWAI/RMT/PCNT/AnaCmpr/PARLIO)
        if categories["peripheral"]:
            lines.append("    // Peripheral-owned pins (initialized by their dedicated driver — do NOT call pinMode())")
            for pin in categories["peripheral"]:
                gpio = pin.get("gpio", 0)
                proto = self._sanitize_comment(_normalize_protocol(pin.get("protocol_bus")))
                const_name = symbol_map.get(gpio, f"GPIO{gpio}")
                lines.append(f"    // {const_name}_PIN (GPIO{gpio}): owned by {proto} peripheral driver")
            lines.append("")

        lines.append('    Serial.println("GPIO initialized");')
        lines.append("}")
        lines.append("")

        # Loop function
        lines.append("void loop() {")
        loop_body = self._build_arduino_loop(categories, symbol_map)
        lines.extend(loop_body)
        lines.append("}")
        lines.append("")

        return "\n".join(lines)

    def _build_arduino_includes(
        self, categories: Dict[str, List[Dict[str, Any]]]
    ) -> List[str]:
        """Build Arduino include statements."""
        lines = []

        if categories["i2c"]:
            lines.append("#include <Wire.h>")

        if categories["spi"]:
            lines.append("#include <SPI.h>")

        if categories["onewire"]:
            lines.append("#include <OneWire.h>")
            lines.append("#include <DallasTemperature.h>")

        if not lines:
            lines.append("// No additional includes needed")

        return lines

    def _build_pin_symbol_map(
        self, pins_list: List[Dict[str, Any]]
    ) -> Dict[int, str]:
        """Build canonical GPIO -> symbol name map, used by all code generators."""
        symbol_map = {}  # type: Dict[int, str]
        seen_names = set()  # type: Set[str]

        for pin in pins_list:
            gpio = pin.get("gpio", 0)
            if gpio in symbol_map:
                continue
            device = str(pin.get("device") or "")
            function = str(pin.get("function") or "")
            protocol = _normalize_protocol(pin.get("protocol_bus"))

            # For multi-signal protocol buses, include function in the symbol name
            if protocol in (
                "i2c", "spi", "uart",
                "usb", "usb_host", "usb_otg", "usb_device", "usb_serial_jtag", "usj",
                "twai", "can", "can_fd", "canfd", "pcnt", "parlio", "ana_cmpr", "comparator",
            ):
                name_base = f"{device}_{function}" if device else function
            else:
                name_base = device if device else function

            const_name = self._sanitize_var_name(name_base, gpio, function, uppercase=True)

            # Handle duplicate names by appending GPIO number until unique
            while const_name in seen_names:
                const_name = f"{const_name}_{gpio}"
            seen_names.add(const_name)

            symbol_map[gpio] = const_name

        return symbol_map

    def _build_arduino_pin_definitions(
        self, pins_list: List[Dict[str, Any]], symbol_map: Dict[int, str]
    ) -> List[str]:
        """Build Arduino pin constant definitions using canonical symbol map."""
        return [
            f"const int {const_name}_PIN = {gpio};{comment}"
            for gpio, const_name, comment in self._iter_pin_definitions(pins_list, symbol_map)
        ]

    def _build_i2c_address_constants(
        self, categories: Dict[str, List[Dict[str, Any]]]
    ) -> List[str]:
        """Build I2C address constant placeholders."""
        lines = []

        if categories["i2c"]:
            lines.append("// I2C address constants")
            for const_name, safe_device, _speed in self._unique_i2c_devices(categories):
                lines.append(f"const uint8_t {const_name}_ADDR = 0x00;  // Replace with actual I2C address for {safe_device}")

        return lines

    def _build_arduino_onewire_objects(
        self, categories: Dict[str, List[Dict[str, Any]]],
        symbol_map: Dict[int, str]
    ) -> List[str]:
        """Build Arduino 1-Wire object declarations."""
        lines = []

        unique_onewire = self._unique_onewire_pins(categories)
        if unique_onewire:
            lines.append("// 1-Wire objects")
            for i, pin in enumerate(unique_onewire):
                gpio = pin.get("gpio", 0)
                const_name = symbol_map.get(gpio, f"ONEWIRE_{gpio}")
                var_name = const_name.lower()
                suffix = f"_{i}" if len(unique_onewire) > 1 else ""
                lines.append(f"OneWire {var_name}OneWire({const_name}_PIN);")
                lines.append(f"DallasTemperature sensors{suffix}(&{var_name}OneWire);")

        return lines

    def _build_arduino_pwm_channels(
        self, categories: Dict[str, List[Dict[str, Any]]],
        symbol_map: Dict[int, str]
    ) -> List[str]:
        """Build Arduino PWM channel constants using canonical symbol map."""
        lines = []

        if categories["pwm"]:
            max_channels = self._get_max_pwm_channels()
            lines.append(f"// LEDC PWM channels (max {max_channels})")
            for i, pin in enumerate(categories["pwm"][:max_channels]):
                gpio = pin.get("gpio", 0)
                const_name = symbol_map.get(gpio, f"PWM{gpio}")
                lines.append(f"const int {const_name}_CHANNEL = {i};")

        return lines

    def _build_arduino_i2c_init(
        self, categories: Dict[str, List[Dict[str, Any]]],
        symbol_map: Dict[int, str]
    ) -> List[str]:
        """Build Arduino I2C initialization code."""
        lines = []

        if categories["i2c"]:
            # Find SDA and SCL pins using canonical symbol_map
            sda_pin = None
            scl_pin = None
            for pin in categories["i2c"]:
                func = pin.get("function", "").lower()
                gpio = pin.get("gpio", 0)
                const_name = symbol_map.get(gpio, f"GPIO{gpio}") + "_PIN"
                if "sda" in func or "data" in func:
                    sda_pin = const_name
                elif "scl" in func or "clock" in func:
                    scl_pin = const_name

            lines.append("    // I2C initialization")
            if sda_pin and scl_pin:
                lines.append(f"    Wire.begin({sda_pin}, {scl_pin});")
            else:
                lines.append("    Wire.begin();  // Using default I2C pins")
            # Set I2C clock to the lowest safe speed_hz across bus devices
            declared_speeds = [
                pin.get("speed_hz", 0)
                for pin in categories["i2c"]
                if pin.get("speed_hz", 0) and pin.get("speed_hz", 0) > 0
            ]
            if declared_speeds:
                unique_devices = self._unique_i2c_devices(categories)
                effective_speeds = list(declared_speeds)
                if len(unique_devices) > 1:
                    effective_speeds.extend(
                        dev_speed or 100000 for _c, _d, dev_speed in unique_devices
                    )
                else:
                    effective_speeds.extend(
                        dev_speed for _c, _d, dev_speed in unique_devices if dev_speed
                    )
                lines.append(f"    Wire.setClock({min(effective_speeds)});  // Hz")

        return lines

    def _build_arduino_spi_init(
        self, categories: Dict[str, List[Dict[str, Any]]],
        symbol_map: Dict[int, str]
    ) -> List[str]:
        """Build Arduino SPI initialization code."""
        lines = []

        if categories["spi"]:
            # Find SPI pins using canonical symbol_map
            sclk = miso = mosi = cs = None
            for pin in categories["spi"]:
                func = pin.get("function", "").lower()
                gpio = pin.get("gpio", 0)
                const_name = symbol_map.get(gpio, f"GPIO{gpio}") + "_PIN"
                if "sclk" in func or "clk" in func:
                    sclk = const_name
                elif "miso" in func:
                    miso = const_name
                elif "mosi" in func:
                    mosi = const_name
                elif "cs" in func or "ss" in func:
                    cs = const_name

            lines.append("    // SPI initialization")
            if sclk and mosi:
                miso_arg = miso if miso else "-1"
                if cs:
                    lines.append(f"    SPI.begin({sclk}, {miso_arg}, {mosi}, {cs});")
                else:
                    lines.append(f"    SPI.begin({sclk}, {miso_arg}, {mosi});")
            else:
                lines.append("    SPI.begin();  // Using default SPI pins")

        return lines

    def _build_arduino_uart_init(
        self, categories: Dict[str, List[Dict[str, Any]]],
        symbol_map: Dict[int, str]
    ) -> List[str]:
        """Build Arduino UART initialization code."""
        lines = []

        if categories["uart"]:
            # Find TX and RX pins using canonical symbol_map
            tx_pin = rx_pin = None
            for pin in categories["uart"]:
                func = pin.get("function", "").lower()
                gpio = pin.get("gpio", 0)
                const_name = symbol_map.get(gpio, f"GPIO{gpio}") + "_PIN"
                if "tx" in func:
                    tx_pin = const_name
                elif "rx" in func:
                    rx_pin = const_name

            lines.append("    // UART initialization (Serial1)")
            # Use speed_hz from UART pins if specified, default 9600
            uart_baud = 9600
            for pin in categories["uart"]:
                speed = pin.get("speed_hz", 0)
                if speed and speed > 0:
                    uart_baud = speed
                    break
            if rx_pin and tx_pin:
                lines.append(f"    Serial1.begin({uart_baud}, SERIAL_8N1, {rx_pin}, {tx_pin});")
            else:
                lines.append(f"    Serial1.begin({uart_baud});  // Using default UART pins")

        return lines

    def _build_arduino_pwm_setup(
        self, categories: Dict[str, List[Dict[str, Any]]],
        symbol_map: Dict[int, str]
    ) -> List[str]:
        """Build Arduino PWM setup code using canonical symbol map."""
        lines = []

        if categories["pwm"]:
            max_channels = self._get_max_pwm_channels()
            lines.append(f"    // PWM setup (LEDC, max {max_channels} channels)")
            lines.append("    // Note: ESP32 Arduino core >=3.0 uses ledcAttach(pin, freq, resolution)")
            for pin in categories["pwm"][:max_channels]:
                gpio = pin.get("gpio", 0)
                speed = pin.get("speed_hz", 0)
                freq = speed if speed and speed > 0 else 1000
                const_name = symbol_map.get(gpio, f"PWM{gpio}")
                lines.append(f"    ledcAttach({const_name}_PIN, {freq}, 8);  // {freq}Hz, 8-bit resolution")

        return lines

    def _build_arduino_loop(
        self, categories: Dict[str, List[Dict[str, Any]]],
        symbol_map: Dict[int, str]
    ) -> List[str]:
        """Build Arduino loop function body."""
        lines = []
        lines.append("    // Example usage")

        if categories["gpio_input"] and categories["gpio_output"]:
            in_pin = categories["gpio_input"][0]
            out_pin = categories["gpio_output"][0]
            in_const = symbol_map.get(in_pin.get("gpio", 0), "IN")
            out_const = symbol_map.get(out_pin.get("gpio", 0), "OUT")
            lines.append(f"    if (digitalRead({in_const}_PIN) == LOW) {{")
            lines.append(f"        digitalWrite({out_const}_PIN, !digitalRead({out_const}_PIN));")
            lines.append("        delay(200);  // debounce")
            lines.append("    }")
        elif categories["gpio_output"]:
            out_pin = categories["gpio_output"][0]
            out_const = symbol_map.get(out_pin.get("gpio", 0), "OUT")
            lines.append(f"    // digitalWrite({out_const}_PIN, HIGH);")
            lines.append("    // delay(1000);")
            lines.append(f"    // digitalWrite({out_const}_PIN, LOW);")
            lines.append("    // delay(1000);")
        else:
            lines.append("    // Add your main loop code here")
            lines.append("    delay(100);")

        return lines

    def _generate_espidf_code(self, assignment: Dict[str, Any]) -> str:
        """Generate ESP-IDF framework code for ESP32."""
        pins_list = self._normalize_pins(assignment.get("pins", []))
        categories = self._categorize_pins(pins_list)

        lines = []

        # Header comment
        lines.append(self._build_header_comment(assignment, "ESP-IDF v5.5+/v6.0", pins_list=pins_list))
        lines.append("")

        # Includes
        includes = self._build_espidf_includes(categories)
        lines.extend(includes)
        lines.append("")

        # TAG for logging
        lines.append('static const char *TAG = "gpio_init";')
        lines.append("")

        # Build canonical symbol map once
        symbol_map = self._build_pin_symbol_map(pins_list)

        # Pin definitions
        pin_defs = self._build_espidf_pin_definitions(pins_list, symbol_map)
        if pin_defs:
            lines.append("// Pin definitions")
            lines.extend(pin_defs)
            lines.append("")

        # Protocol constants
        proto_consts = self._build_espidf_protocol_constants(categories)
        if proto_consts:
            lines.extend(proto_consts)
            lines.append("")

        # I2C init function
        if categories["i2c"]:
            i2c_func = self._build_espidf_i2c_init_func(categories, symbol_map)
            lines.extend(i2c_func)
            lines.append("")

        # SPI init function
        if categories["spi"]:
            spi_func = self._build_espidf_spi_init_func(categories, symbol_map)
            lines.extend(spi_func)
            lines.append("")

        # UART init function
        if categories["uart"]:
            uart_func = self._build_espidf_uart_init_func(categories, symbol_map)
            lines.extend(uart_func)
            lines.append("")

        # app_main function
        lines.append("void app_main(void) {")
        lines.append('    ESP_LOGI(TAG, "Initializing GPIO");')
        lines.append("")

        # Call init functions
        if categories["i2c"]:
            lines.append("    // I2C")
            lines.append("    ESP_ERROR_CHECK(i2c_master_init());")
            lines.append("")

        if categories["spi"]:
            lines.append("    // SPI")
            lines.append("    ESP_ERROR_CHECK(spi_master_init());")
            lines.append("")

        if categories["uart"]:
            lines.append("    // UART")
            lines.append("    ESP_ERROR_CHECK(uart_init());")
            lines.append("")

        # 1-Wire (GPIO setup only — protocol handled by library)
        unique_onewire = self._unique_onewire_pins(categories)
        if unique_onewire:
            for pin in unique_onewire:
                gpio = pin.get("gpio", 0)
                const_name = symbol_map.get(gpio, f"GPIO{gpio}")
                lines.append(f"    // 1-Wire on GPIO{gpio}")
                lines.append(f"    gpio_reset_pin({const_name}_PIN);")
                lines.append(f"    gpio_set_direction({const_name}_PIN, GPIO_MODE_INPUT_OUTPUT_OD);")
                lines.append(f"    gpio_set_pull_mode({const_name}_PIN, GPIO_PULLUP_ONLY);")
            lines.append("")

        # GPIO outputs
        if categories["gpio_output"]:
            gpio_out = self._build_espidf_gpio_output_config(categories, symbol_map)
            lines.extend(gpio_out)
            lines.append("")

        # GPIO inputs - group by pull configuration
        if categories["gpio_input"]:
            gpio_in = self._build_espidf_gpio_input_config(categories, symbol_map)
            lines.extend(gpio_in)
            lines.append("")

        # PWM (LEDC)
        if categories["pwm"]:
            pwm_config = self._build_espidf_pwm_config(categories, symbol_map)
            lines.extend(pwm_config)
            lines.append("")

        # ADC
        if categories["adc"]:
            adc_config = self._build_espidf_adc_config(categories)
            lines.extend(adc_config)
            lines.append("")

        # Dedicated hardware peripheral pins (do NOT call gpio_config() on USB/Touch/DAC/SDM/TWAI/RMT/PCNT/AnaCmpr/PARLIO)
        if categories["peripheral"]:
            lines.append("    // Peripheral-owned pins (initialized by their dedicated ESP-IDF driver — do NOT call gpio_config())")
            for pin in categories["peripheral"]:
                gpio = pin.get("gpio", 0)
                proto = self._sanitize_comment(_normalize_protocol(pin.get("protocol_bus")))
                const_name = symbol_map.get(gpio, f"GPIO{gpio}")
                lines.append(f"    // {const_name}_PIN (GPIO{gpio}): owned by {proto} peripheral driver")
            lines.append("")

        lines.append('    ESP_LOGI(TAG, "GPIO initialized");')
        lines.append("}")
        lines.append("")

        return "\n".join(lines)

    def _build_espidf_includes(
        self, categories: Dict[str, List[Dict[str, Any]]]
    ) -> List[str]:
        """Build modern ESP-IDF v5.5+/v6.0 include statements."""
        lines = []

        lines.append("#include <stdio.h>")
        lines.append('#include "freertos/FreeRTOS.h"')
        lines.append('#include "freertos/task.h"')
        lines.append('#include "driver/gpio.h"')

        if categories["i2c"]:
            lines.append('#include "driver/i2c_master.h"')

        if categories["spi"]:
            lines.append('#include "driver/spi_master.h"')

        if categories["uart"]:
            lines.append('#include "driver/uart.h"')

        if categories["pwm"]:
            lines.append('#include "driver/ledc.h"')

        if categories["adc"]:
            lines.append('#include "esp_adc/adc_oneshot.h"')

        if categories["peripheral"]:
            p_protos = {_normalize_protocol(p.get("protocol_bus")) for p in categories["peripheral"]}
            p_headers = [
                ({"touch"}, '#include "driver/touch_sens.h"'),
                ({"dac"}, '#include "driver/dac_oneshot.h"'),
                ({"sdm"}, '#include "driver/sdm.h"'),
                ({"rmt"}, '#include "driver/rmt_tx.h"'),
                ({"pcnt"}, '#include "driver/pulse_cnt.h"'),
                ({"twai", "can", "can_fd", "canfd"}, '#include "esp_twai.h"'),
                ({"ana_cmpr", "comparator"}, '#include "driver/ana_cmpr.h"'),
                ({"parlio"}, '#include "driver/parlio_tx.h"'),
                ({"usb_host", "usb_otg"}, '#include "usb/usb_host.h"  // IDF v6.0+: idf.py add-dependency "espressif/usb"'),
                ({"usb_serial_jtag", "usj"}, '#include "driver/usb_serial_jtag.h"'),
            ]
            for keys, inc in p_headers:
                if p_protos & keys:
                    lines.append(inc)
            if "usb_device" in p_protos:
                lines.append('// USB Device: add espressif/esp_tinyusb component (#include "tinyusb.h")')
            if "usb" in p_protos and not (p_protos & {"usb_host", "usb_otg", "usb_device"}):
                lines.append('// USB-OTG: specify protocol_bus="usb_host" (espressif/usb) or "usb_device" (espressif/esp_tinyusb)')

        lines.append('#include "esp_log.h"')

        return lines

    def _build_espidf_pin_definitions(
        self, pins_list: List[Dict[str, Any]], symbol_map: Dict[int, str]
    ) -> List[str]:
        """Build ESP-IDF pin macro definitions using canonical symbol map."""
        return [
            f"#define {const_name}_PIN GPIO_NUM_{gpio}{comment}"
            for gpio, const_name, comment in self._iter_pin_definitions(pins_list, symbol_map)
        ]

    def _build_espidf_protocol_constants(
        self, categories: Dict[str, List[Dict[str, Any]]]
    ) -> List[str]:
        """Build ESP-IDF protocol constants."""
        lines = []

        if categories["i2c"]:
            # Use speed_hz from I2C pins if specified, default 100kHz
            i2c_freq = self._get_i2c_bus_freq(categories)
            lines.append("// I2C constants")
            lines.append("#define I2C_MASTER_NUM    I2C_NUM_0")
            lines.append(f"#define I2C_MASTER_FREQ   {i2c_freq}")
            # Add device address placeholders (deduplicated by sanitized identifier)
            for const_name, safe_device, _speed in self._unique_i2c_devices(categories):
                lines.append(f"#define {const_name}_ADDR 0x00  // Replace with actual I2C address for {safe_device}")

        if categories["uart"]:
            lines.append("// UART constants")
            lines.append("#define UART_NUM    UART_NUM_1")
            lines.append("#define UART_BUF_SIZE 256")

        return lines

    def _build_espidf_i2c_init_func(
        self, categories: Dict[str, List[Dict[str, Any]]],
        symbol_map: Dict[int, str]
    ) -> List[str]:
        """Build modern ESP-IDF v5.2+/v6.0 I2C Master initialization function."""
        lines = []

        # Find SDA and SCL using canonical symbol_map
        sda_def = scl_def = None
        for pin in categories["i2c"]:
            func = pin.get("function", "").lower()
            gpio = pin.get("gpio", 0)
            const_name = symbol_map.get(gpio, f"GPIO{gpio}") + "_PIN"
            if "sda" in func or "data" in func:
                sda_def = const_name
            elif "scl" in func or "clock" in func:
                scl_def = const_name

        # Collect unique I2C devices deduplicated by sanitized const_name, preserving per-device speed_hz
        unique_devices = self._unique_i2c_devices(categories)
        i2c_devices: List[tuple] = [
            (const_name, const_name.lower(), dev_speed)
            for const_name, _safe_device, dev_speed in unique_devices
        ]

        lines.append("// I2C Master handles (ESP-IDF v5.2+/v6.0 driver/i2c_master.h)")
        lines.append("static i2c_master_bus_handle_t i2c_bus_handle = NULL;")
        for _const_name, var_name, _dev_speed in i2c_devices:
            lines.append(f"static i2c_master_dev_handle_t dev_{var_name}_handle = NULL;")
        lines.append("")
        lines.append("static esp_err_t i2c_master_init(void) {")
        lines.append("    i2c_master_bus_config_t bus_cfg = {")
        lines.append("        .i2c_port = I2C_MASTER_NUM,")
        # Use variant-aware I2C defaults from peripheral groups
        i2c_group = self._groups.get("I2C")
        if sda_def:
            lines.append(f"        .sda_io_num = {sda_def},")
        elif i2c_group:
            lines.append(f"        .sda_io_num = GPIO_NUM_{i2c_group.pins.get('SDA', 21)},  // {self.variant} default")
        else:
            lines.append("        .sda_io_num = GPIO_NUM_21,  // default")
        if scl_def:
            lines.append(f"        .scl_io_num = {scl_def},")
        elif i2c_group:
            lines.append(f"        .scl_io_num = GPIO_NUM_{i2c_group.pins.get('SCL', 22)},  // {self.variant} default")
        else:
            lines.append("        .scl_io_num = GPIO_NUM_22,  // default")
        lines.append("        .clk_source = I2C_CLK_SRC_DEFAULT,")
        lines.append("        .glitch_ignore_cnt = 7,")
        lines.append("        .flags.enable_internal_pullup = true,  // Also add external 4.7k pull-ups")
        lines.append("    };")
        lines.append("    esp_err_t err = i2c_new_master_bus(&bus_cfg, &i2c_bus_handle);")
        lines.append("    if (err != ESP_OK) return err;")

        if i2c_devices:
            bus_freq = self._get_i2c_bus_freq(categories)
            for const_name, var_name, dev_speed in i2c_devices:
                if len(i2c_devices) > 1:
                    speed_expr = str(dev_speed or 100000)
                elif dev_speed:
                    speed_expr = "I2C_MASTER_FREQ" if dev_speed == bus_freq else str(dev_speed)
                else:
                    speed_expr = "I2C_MASTER_FREQ"
                lines.append(f"    i2c_device_config_t dev_{var_name}_cfg = {{")
                lines.append("        .dev_addr_length = I2C_ADDR_BIT_LEN_7,")
                lines.append(f"        .device_address = {const_name}_ADDR,")
                lines.append(f"        .scl_speed_hz = {speed_expr},")
                lines.append("    };")
                lines.append(f"    err = i2c_master_bus_add_device(i2c_bus_handle, &dev_{var_name}_cfg, &dev_{var_name}_handle);")
                lines.append("    if (err != ESP_OK) return err;")
        else:
            lines.append("    // Register each I2C slave device with i2c_master_bus_add_device() using .scl_speed_hz = I2C_MASTER_FREQ")

        lines.append("    return ESP_OK;")
        lines.append("}")

        return lines

    def _build_espidf_spi_init_func(
        self, categories: Dict[str, List[Dict[str, Any]]],
        symbol_map: Dict[int, str]
    ) -> List[str]:
        """Build ESP-IDF SPI initialization function."""
        lines = []

        # Find SPI pins using canonical symbol_map
        mosi = miso = sclk = None
        for pin in categories["spi"]:
            func = pin.get("function", "").lower()
            gpio = pin.get("gpio", 0)
            const_name = symbol_map.get(gpio, f"GPIO{gpio}") + "_PIN"
            if "mosi" in func:
                mosi = const_name
            elif "miso" in func:
                miso = const_name
            elif "sclk" in func or "clk" in func:
                sclk = const_name

        lines.append("// SPI initialization function")
        lines.append("static esp_err_t spi_master_init(void) {")
        lines.append("    spi_bus_config_t bus_cfg = {")
        lines.append(f"        .mosi_io_num = {mosi if mosi else '-1'},")
        lines.append(f"        .miso_io_num = {miso if miso else '-1'},")
        lines.append(f"        .sclk_io_num = {sclk if sclk else '-1'},")
        lines.append("        .quadwp_io_num = -1,")
        lines.append("        .quadhd_io_num = -1,")
        lines.append("        .max_transfer_sz = 4096,  // bytes, SPI default max transfer size")
        lines.append("    };")
        lines.append("    return spi_bus_initialize(SPI2_HOST, &bus_cfg, SPI_DMA_CH_AUTO);")
        lines.append("}")

        return lines

    def _build_espidf_uart_init_func(
        self, categories: Dict[str, List[Dict[str, Any]]],
        symbol_map: Dict[int, str]
    ) -> List[str]:
        """Build ESP-IDF UART initialization function."""
        lines = []

        # Find TX and RX pins using canonical symbol_map
        tx_def = rx_def = None
        for pin in categories["uart"]:
            func = pin.get("function", "").lower()
            gpio = pin.get("gpio", 0)
            const_name = symbol_map.get(gpio, f"GPIO{gpio}") + "_PIN"
            if "tx" in func:
                tx_def = const_name
            elif "rx" in func:
                rx_def = const_name

        lines.append("// UART initialization function")
        lines.append("static esp_err_t uart_init(void) {")
        # Use speed_hz from UART pins if specified, default 9600
        uart_baud = 9600
        for pin in categories["uart"]:
            speed = pin.get("speed_hz", 0)
            if speed and speed > 0:
                uart_baud = speed
                break
        lines.append("    uart_config_t uart_config = {")
        lines.append(f"        .baud_rate = {uart_baud},")
        lines.append("        .data_bits = UART_DATA_8_BITS,")
        lines.append("        .parity = UART_PARITY_DISABLE,")
        lines.append("        .stop_bits = UART_STOP_BITS_1,")
        lines.append("        .flow_ctrl = UART_HW_FLOWCTRL_DISABLE,")
        lines.append("    };")
        lines.append("    esp_err_t err = uart_param_config(UART_NUM, &uart_config);")
        lines.append("    if (err != ESP_OK) return err;")
        lines.append("    err = uart_driver_install(UART_NUM, UART_BUF_SIZE, 0, 0, NULL, 0);")
        lines.append("    if (err != ESP_OK) return err;")
        tx_pin = tx_def if tx_def else "UART_PIN_NO_CHANGE"
        rx_pin = rx_def if rx_def else "UART_PIN_NO_CHANGE"
        lines.append(f"    return uart_set_pin(UART_NUM, {tx_pin}, {rx_pin}, UART_PIN_NO_CHANGE, UART_PIN_NO_CHANGE);")
        lines.append("}")

        return lines

    def _build_espidf_gpio_output_config(
        self, categories: Dict[str, List[Dict[str, Any]]],
        symbol_map: Dict[int, str]
    ) -> List[str]:
        """Build ESP-IDF GPIO output configuration."""
        lines = []

        if not categories["gpio_output"]:
            return lines

        lines.append("    // GPIO outputs")

        # Build pin bit mask for all outputs
        pin_names = []
        for pin in categories["gpio_output"]:
            gpio = pin.get("gpio", 0)
            const_name = symbol_map.get(gpio, f"GPIO{gpio}")
            pin_names.append(f"{const_name}_PIN")

        if len(pin_names) == 1:
            mask = f"(1ULL << {pin_names[0]})"
        else:
            mask = " | ".join(f"(1ULL << {p})" for p in pin_names)

        lines.append("    gpio_config_t out_conf = {")
        lines.append(f"        .pin_bit_mask = {mask},")
        lines.append("        .mode = GPIO_MODE_OUTPUT,")
        lines.append("        .pull_up_en = GPIO_PULLUP_DISABLE,")
        lines.append("        .pull_down_en = GPIO_PULLDOWN_DISABLE,")
        lines.append("        .intr_type = GPIO_INTR_DISABLE,")
        lines.append("    };")
        lines.append("    gpio_config(&out_conf);")

        # Set initial levels
        for pin in categories["gpio_output"]:
            gpio = pin.get("gpio", 0)
            const_name = symbol_map.get(gpio, f"GPIO{gpio}")
            lines.append(f"    gpio_set_level({const_name}_PIN, 0);")

        return lines

    def _build_espidf_gpio_input_config(
        self, categories: Dict[str, List[Dict[str, Any]]],
        symbol_map: Dict[int, str]
    ) -> List[str]:
        """Build ESP-IDF GPIO input configuration."""
        lines = []

        if not categories["gpio_input"]:
            return lines

        lines.append("    // GPIO inputs")

        # Group by pull configuration (input-only pins forced to nopull)
        input_only_pins = self._get_input_only_pins()
        pull_groups = {}  # type: Dict[str, List[Dict[str, Any]]]
        for pin in categories["gpio_input"]:
            gpio = pin.get("gpio", 0)
            pull = pin.get("pull", "none")
            if gpio in input_only_pins:
                key = "nopull"  # Input-only pins have no internal pulls
            elif pull in ("internal_up", "up"):
                key = "pullup"
            elif pull in ("internal_down", "down"):
                key = "pulldown"
            else:
                key = "nopull"

            if key not in pull_groups:
                pull_groups[key] = []
            pull_groups[key].append(pin)

        # Generate config struct for each group
        for pull_type, pins in pull_groups.items():
            pin_names = []
            for pin in pins:
                gpio = pin.get("gpio", 0)
                const_name = symbol_map.get(gpio, f"GPIO{gpio}")
                pin_names.append(f"{const_name}_PIN")

            if len(pin_names) == 1:
                mask = f"(1ULL << {pin_names[0]})"
            else:
                mask = " | ".join(f"(1ULL << {p})" for p in pin_names)

            if pull_type == "pullup":
                pullup = "GPIO_PULLUP_ENABLE"
                pulldown = "GPIO_PULLDOWN_DISABLE"
            elif pull_type == "pulldown":
                pullup = "GPIO_PULLUP_DISABLE"
                pulldown = "GPIO_PULLDOWN_ENABLE"
            else:
                pullup = "GPIO_PULLUP_DISABLE"
                pulldown = "GPIO_PULLDOWN_DISABLE"

            struct_name = f"in_conf_{pull_type}"
            lines.append(f"    gpio_config_t {struct_name} = {{")
            lines.append(f"        .pin_bit_mask = {mask},")
            lines.append("        .mode = GPIO_MODE_INPUT,")
            lines.append(f"        .pull_up_en = {pullup},")
            lines.append(f"        .pull_down_en = {pulldown},")
            lines.append("        .intr_type = GPIO_INTR_DISABLE,")
            lines.append("    };")
            lines.append(f"    gpio_config(&{struct_name});")

        return lines

    def _build_espidf_pwm_config(
        self, categories: Dict[str, List[Dict[str, Any]]],
        symbol_map: Dict[int, str]
    ) -> List[str]:
        """Build ESP-IDF LEDC PWM configuration."""
        lines = []

        if not categories["pwm"]:
            return lines

        lines.append("    // PWM (LEDC)")

        # Use speed_hz from first PWM pin if specified
        pwm_freq = 1000
        for pin in categories["pwm"]:
            speed = pin.get("speed_hz", 0)
            if speed and speed > 0:
                pwm_freq = speed
                break

        def _append_timer(timer_var: str, speed_mode: str) -> None:
            lines.append(f"    ledc_timer_config_t {timer_var} = {{")
            lines.append(f"        .speed_mode = {speed_mode},")
            lines.append("        .duty_resolution = LEDC_TIMER_8_BIT,")
            lines.append("        .timer_num = LEDC_TIMER_0,")
            lines.append(f"        .freq_hz = {pwm_freq},")
            lines.append("        .clk_cfg = LEDC_AUTO_CLK,")
            lines.append("    };")
            lines.append(f"    ledc_timer_config(&{timer_var});")
            lines.append("")

        _append_timer("ledc_timer", "LEDC_LOW_SPEED_MODE")

        # Channel config for each PWM pin (variant-aware; original ESP32 uses
        # LEDC_HIGH_SPEED_MODE for channels 8-15 since ledc_channel_t is 0-7)
        max_channels = self._get_max_pwm_channels()
        pwm_pins = categories["pwm"][:max_channels]
        if self.variant == "esp32" and len(pwm_pins) > 8:
            _append_timer("ledc_hs_timer", "LEDC_HIGH_SPEED_MODE")

        for i, pin in enumerate(pwm_pins):
            gpio = pin.get("gpio", 0)
            const_name = symbol_map.get(gpio, f"PWM{gpio}")
            if self.variant == "esp32" and i >= 8:
                speed_mode = "LEDC_HIGH_SPEED_MODE"
                ch_idx = i - 8
            else:
                speed_mode = "LEDC_LOW_SPEED_MODE"
                ch_idx = i

            lines.append(f"    ledc_channel_config_t {const_name.lower()}_channel = {{")
            lines.append(f"        .gpio_num = {const_name}_PIN,")
            lines.append(f"        .speed_mode = {speed_mode},")
            lines.append(f"        .channel = LEDC_CHANNEL_{ch_idx},")
            lines.append("        .timer_sel = LEDC_TIMER_0,")
            lines.append("        .duty = 0,")
            lines.append("        .hpoint = 0,")
            lines.append("    };")
            lines.append(f"    ledc_channel_config(&{const_name.lower()}_channel);")

        return lines

    def _build_espidf_adc_config(
        self, categories: Dict[str, List[Dict[str, Any]]]
    ) -> List[str]:
        """Build modern ESP-IDF v5.0+/v6.0 ADC Oneshot configuration."""
        lines = []

        if not categories["adc"]:
            return lines

        adc1_pins = []
        adc2_pins = []
        unmapped_pins = []
        for pin in categories["adc"]:
            gpio = pin.get("gpio", 0)
            adc_info = self._get_adc_info(gpio)
            if adc_info and "ADC1" in adc_info:
                adc1_pins.append((gpio, adc_info.split("_CH")[1]))
            elif adc_info and "ADC2" in adc_info:
                adc2_pins.append((gpio, adc_info.split("_CH")[1]))
            else:
                unmapped_pins.append(gpio)

        lines.append("    // ADC Oneshot (esp_adc/adc_oneshot.h — ESP-IDF v5.x/v6.0)")
        c3_adc2_only = self.variant == "esp32c3" and not adc1_pins
        if adc1_pins or (adc2_pins and not c3_adc2_only):
            lines.append("    adc_oneshot_chan_cfg_t adc_chan_cfg = {")
            lines.append("        .atten = ADC_ATTEN_DB_12,")
            lines.append("        .bitwidth = ADC_BITWIDTH_DEFAULT,")
            lines.append("    };")

        if adc1_pins:
            lines.append("    adc_oneshot_unit_handle_t adc1_handle = NULL;")
            lines.append("    adc_oneshot_unit_init_cfg_t adc1_init_cfg = {")
            lines.append("        .unit_id = ADC_UNIT_1,")
            lines.append("    };")
            lines.append("    ESP_ERROR_CHECK(adc_oneshot_new_unit(&adc1_init_cfg, &adc1_handle));")
            for gpio, channel_num in adc1_pins:
                lines.append(
                    f"    ESP_ERROR_CHECK(adc_oneshot_config_channel(adc1_handle, ADC_CHANNEL_{channel_num}, &adc_chan_cfg));  // GPIO{gpio}"
                )

        if adc2_pins:
            if self.variant == "esp32c3":
                lines.append("    // ESP32-C3 ADC2 (GPIO5) is disabled by default due to Silicon Errata ADC-183")
                lines.append("    // Use ADC1 (GPIO0-4) instead, or enable CONFIG_ADC_ONESHOT_FORCE_USE_ADC2_ON_C3")
            else:
                if self._get_adc2_gpios():
                    lines.append(f"    // Warning: ADC2 on {self.variant} conflicts with active WiFi")
                lines.append("    adc_oneshot_unit_handle_t adc2_handle = NULL;")
                lines.append("    adc_oneshot_unit_init_cfg_t adc2_init_cfg = {")
                lines.append("        .unit_id = ADC_UNIT_2,")
                lines.append("    };")
                lines.append("    ESP_ERROR_CHECK(adc_oneshot_new_unit(&adc2_init_cfg, &adc2_handle));")
                for gpio, channel_num in adc2_pins:
                    lines.append(
                        f"    ESP_ERROR_CHECK(adc_oneshot_config_channel(adc2_handle, ADC_CHANNEL_{channel_num}, &adc_chan_cfg));  // GPIO{gpio}"
                    )

        for gpio in unmapped_pins:
            lines.append(f"    // Note: verify ADC channel mapping for GPIO{gpio} on {self.variant}")

        return lines
