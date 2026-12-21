"""Notat om dagens økt."""

from __future__ import annotations

from homeassistant.components.text import TextEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from . import TreningsloggConfigEntry
from .const import NOTE_MAX_LENGTH
from .entity import TreningsloggEntity

PARALLEL_UPDATES = 0


async def async_setup_entry(
    hass: HomeAssistant,
    entry: TreningsloggConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Legg til notatfeltet."""
    async_add_entities(
        [NotatText(entry.runtime_data, entry.entry_id, "notat", "text", "dagens_notat")]
    )


class NotatText(TreningsloggEntity, TextEntity):
    """Fritt notat, f.eks. «kjente det godt i setet, litt stram i venstre hofte»."""

    _attr_native_max = NOTE_MAX_LENGTH

    @property
    def native_value(self) -> str:
        """Dagens notat."""
        return self.data.note

    async def async_set_value(self, value: str) -> None:
        """Lagre notatet."""
        self.data.set_note(value)
