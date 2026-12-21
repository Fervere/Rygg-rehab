"""Bryter for å ta med pilates-økta i rundgangen."""

from __future__ import annotations

from typing import Any

from homeassistant.components.switch import SwitchEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from . import TreningsloggConfigEntry
from .entity import TreningsloggEntity

PARALLEL_UPDATES = 0


async def async_setup_entry(
    hass: HomeAssistant,
    entry: TreningsloggConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Legg til bryteren."""
    async_add_entities(
        [PilatesSwitch(entry.runtime_data, entry.entry_id, "pilates", "switch", "pilates")]
    )


class PilatesSwitch(TreningsloggEntity, SwitchEntity):
    """På: pilates-økta (P) går inn i rundgangen sammen med de andre øktene."""

    @property
    def is_on(self) -> bool:
        """Om pilates er med."""
        return self.data.pilates

    async def async_turn_on(self, **kwargs: Any) -> None:
        """Ta med pilates."""
        self.data.set_pilates(True)

    async def async_turn_off(self, **kwargs: Any) -> None:
        """Fjern pilates."""
        self.data.set_pilates(False)
