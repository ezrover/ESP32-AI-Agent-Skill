"""
Platform abstraction layer for ESP32 GPIO configuration.

Supported Variants (11):
    - Xtensa: esp32, esp32s2, esp32s3
    - RISC-V: esp32c2, esp32c3, esp32c5, esp32c6, esp32c61, esp32h2, esp32h4, esp32p4

Supported Modules:
    - WROOM: Standard flash-only modules
    - WROVER: ESP32 modules with PSRAM (GPIO16-17 reserved on ESP32)
    - QUAD_PSRAM (aliases: N4R2, N8R2, N16R2, N8R4, N16R4, R2, R4): Quad PSRAM modules
    - OCTAL_PSRAM (aliases: N4R8, N8R8, N16R8, N32R8, R8): Octal PSRAM modules (GPIO33-37 reserved on ESP32-S3)
"""

from typing import Optional

from .base import (
    ConflictType,
    GenerationResult,
    PeripheralGroup,
    Pin,
    Platform,
    ValidationResult,
)
from .esp32 import Esp32Platform, _MODULE_ALIASES


# Single authoritative list of supported variants — imported by scripts too.
SUPPORTED_VARIANTS = [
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
]

SUPPORTED_MODULES = ("WROOM", "WROVER", "QUAD_PSRAM", "OCTAL_PSRAM")

__all__ = [
    "Pin",
    "PeripheralGroup",
    "ConflictType",
    "ValidationResult",
    "GenerationResult",
    "Platform",
    "SUPPORTED_VARIANTS",
    "SUPPORTED_MODULES",
    "normalize_variant",
    "normalize_module",
    "get_platform",
]


# Registry of platform implementations.
_PLATFORM_REGISTRY: dict = {
    ("esp32", v): Esp32Platform for v in SUPPORTED_VARIANTS
}


def normalize_variant(value: Optional[str]) -> str:
    """Normalize variant string (e.g. 'esp32-s3' or 'ESP32_P4' -> 'esp32s3'/'esp32p4')."""
    if not value:
        return "esp32"
    raw = str(value).lower().strip()
    compact = raw.replace("-", "").replace("_", "").replace(" ", "")
    if compact in SUPPORTED_VARIANTS:
        return compact
    return raw


def normalize_module(module: Optional[str]) -> str:
    """Normalize module string and aliases (e.g., N16R8 -> OCTAL_PSRAM, N8R2 -> QUAD_PSRAM)."""
    if module is None or not str(module).strip():
        return "WROOM"
    key = str(module).upper().strip()
    if key in _MODULE_ALIASES:
        return _MODULE_ALIASES[key]
    raise ValueError(
        f"Unsupported module '{key}'. Supported: {', '.join(SUPPORTED_MODULES)} "
        f"(or aliases such as N8R2/N8R4/N8R8/N16R8)"
    )


def get_platform(
    platform: str,
    variant: Optional[str] = None,
    module: Optional[str] = None
) -> Platform:
    """
    Factory function to instantiate an ESP32 platform implementation.
    """
    platform_norm = normalize_variant(platform)

    # If platform is a recognised variant name (e.g., "esp32s3" or "esp32-p4"),
    # use it as the variant when no explicit variant was provided.
    if variant is None:
        variant_norm = platform_norm
    else:
        variant_norm = normalize_variant(variant)

    if variant_norm not in SUPPORTED_VARIANTS:
        raise ValueError(
            f"Unsupported variant '{variant_norm}'. Supported: {', '.join(SUPPORTED_VARIANTS)}"
        )

    module_norm = normalize_module(module)

    registry_key = ("esp32", variant_norm)
    if registry_key in _PLATFORM_REGISTRY:
        return _PLATFORM_REGISTRY[registry_key](
            name="esp32",
            variant=variant_norm,
            module=module_norm
        )

    raise ValueError(f"Implementation for {variant_norm} not found.")
