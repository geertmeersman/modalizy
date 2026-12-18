"""Models used by Modalizy."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import TypedDict


class ModalizyConfigEntryData(TypedDict):
    """Config entry for the Modalizy integration."""

    email: str | None
    password: str | None


@dataclass
class ModalizyItem:
    """Modalizy item model."""

    name: str = ""
    key: str = ""
    type: str = ""
    translation_key: str = ""
    state: str | int | float | bool = ""
    device_key: str = ""
    device_name: str = ""
    device_model: str = ""
    extra_attributes: dict = field(default_factory=dict)
