"""Treningslogg: huk av økter, logg vekt og smerte i Home Assistant."""

from __future__ import annotations

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant

from .const import (
    CONF_ACTIVITY_SENSOR,
    CONF_PROGRAM_TYPE,
    CONF_START_LEVEL,
    CONF_STEPS_SENSOR,
    CONF_WEIGHT_SENSOR,
    LEVEL_1,
    PROGRAM_BACK_HIP,
)
from .data import TreningsloggData

PLATFORMS: list[Platform] = [
    Platform.BINARY_SENSOR,
    Platform.BUTTON,
    Platform.NUMBER,
    Platform.SELECT,
    Platform.SENSOR,
    Platform.SWITCH,
    Platform.TEXT,
    Platform.TODO,
]

type TreningsloggConfigEntry = ConfigEntry[TreningsloggData]


async def async_setup_entry(hass: HomeAssistant, entry: TreningsloggConfigEntry) -> bool:
    """Sett opp Treningslogg."""
    data = TreningsloggData(hass, entry.entry_id)
    await data.async_load(
        entry.data.get(CONF_START_LEVEL, LEVEL_1),
        entry.data.get(CONF_PROGRAM_TYPE, PROGRAM_BACK_HIP),
    )
    entry.runtime_data = data
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    entry.async_on_unload(
        data.async_start(
            entry.options.get(CONF_WEIGHT_SENSOR),
            entry.options.get(CONF_STEPS_SENSOR),
            entry.options.get(CONF_ACTIVITY_SENSOR),
        )
    )
    return True


async def async_unload_entry(hass: HomeAssistant, entry: TreningsloggConfigEntry) -> bool:
    """Last ut Treningslogg."""
    unloaded = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unloaded:
        await entry.runtime_data.async_save_now()
    return unloaded


async def async_remove_entry(hass: HomeAssistant, entry: TreningsloggConfigEntry) -> None:
    """Slett lagrede data når integrasjonen fjernes."""
    await TreningsloggData.async_remove_storage(hass, entry.entry_id)
