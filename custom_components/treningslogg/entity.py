"""Felles grunnklasse for Treningslogg-entiteter."""

from __future__ import annotations

from homeassistant.core import callback
from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.entity import Entity

from .const import DOMAIN
from .data import TreningsloggData


class TreningsloggEntity(Entity):
    """Grunnklasse som oppdateres når loggen endres."""

    _attr_has_entity_name = True
    _attr_should_poll = False

    def __init__(
        self,
        data: TreningsloggData,
        entry_id: str,
        key: str,
        platform: str,
        object_id: str,
    ) -> None:
        """Opprett entiteten."""
        self.data = data
        self._attr_translation_key = key
        self._attr_unique_id = f"{entry_id}_{key}"
        # Faste entity-ID-er, slik at dashbordet i repoet virker uansett språk.
        self.entity_id = f"{platform}.{DOMAIN}_{object_id}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry_id)},
            name="Treningslogg",
            entry_type=DeviceEntryType.SERVICE,
        )

    async def async_added_to_hass(self) -> None:
        """Lytt på endringer i loggen."""
        await super().async_added_to_hass()
        self.async_on_remove(self.data.async_add_listener(self._handle_data_update))

    @callback
    def _handle_data_update(self) -> None:
        self.async_write_ha_state()
