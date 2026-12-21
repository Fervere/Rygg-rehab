"""Knapper for å fullføre eller nullstille dagens økt."""

from __future__ import annotations

from homeassistant.components.button import ButtonEntity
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
    """Legg til knappene."""
    data = entry.runtime_data
    async_add_entities(
        [
            FullforButton(data, entry.entry_id, "fullfor_okt", "button", "fullfor_okt"),
            NullstillButton(
                data, entry.entry_id, "nullstill_okt", "button", "nullstill_dagens_okt"
            ),
        ]
    )


class FullforButton(TreningsloggEntity, ButtonEntity):
    """Registrer dagens økt selv om ikke alt er huket av."""

    async def async_press(self) -> None:
        """Fullfør økta."""
        self.data.complete_session()


class NullstillButton(TreningsloggEntity, ButtonEntity):
    """Fjern avhuking i dag og angre en økt registrert ved en feil."""

    async def async_press(self) -> None:
        """Nullstill dagens økt."""
        self.data.reset_today()
