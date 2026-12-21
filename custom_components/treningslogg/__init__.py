"""Treningslogg: huk av økter, logg vekt og smerte i Home Assistant."""

from __future__ import annotations

from pathlib import Path

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.dispatcher import async_dispatcher_send
from homeassistant.helpers.typing import ConfigType
from homeassistant.loader import async_get_integration

from .const import (
    CONF_ACTIVITY_SENSOR,
    CONF_PROGRAM_TYPE,
    CONF_START_LEVEL,
    CONF_STEPS_DAILY,
    CONF_STEPS_SENSOR,
    CONF_WEIGHT_SENSOR,
    DOMAIN,
    LEVEL_1,
    PANEL_STATIC_URL,
    PANEL_URL,
    PROGRAM_BACK_HIP,
    SIGNAL_UPDATED,
)
from .data import TreningsloggData
from .websocket import async_register_websocket

CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)
FRONTEND_DIR = Path(__file__).parent / "frontend"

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


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """Websocket-API og filene til panelet (én gang)."""
    async_register_websocket(hass)
    if hass.http is not None:
        from homeassistant.components.http import StaticPathConfig  # noqa: PLC0415

        await hass.http.async_register_static_paths(
            [StaticPathConfig(PANEL_STATIC_URL, str(FRONTEND_DIR), cache_headers=False)]
        )
    return True


async def _async_register_panel(hass: HomeAssistant) -> None:
    """Vis Treningslogg i sidemenyen."""
    if "frontend" not in hass.config.components:
        return
    from homeassistant.components import panel_custom  # noqa: PLC0415

    version = (await async_get_integration(hass, DOMAIN)).version
    await panel_custom.async_register_panel(
        hass,
        frontend_url_path=PANEL_URL,
        webcomponent_name="treningslogg-panel",
        sidebar_title="Treningslogg",
        sidebar_icon="mdi:dumbbell",
        module_url=f"{PANEL_STATIC_URL}/treningslogg-panel.js?v={version}",
        require_admin=False,
    )


def _remove_panel(hass: HomeAssistant) -> None:
    if "frontend" not in hass.config.components:
        return
    from homeassistant.components import frontend  # noqa: PLC0415

    frontend.async_remove_panel(hass, PANEL_URL, warn_if_unknown=False)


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
            steps_daily=entry.options.get(CONF_STEPS_DAILY, False),
        )
    )
    await _async_register_panel(hass)
    async_dispatcher_send(hass, SIGNAL_UPDATED)  # panelet henter ny tilstand
    return True


async def async_unload_entry(hass: HomeAssistant, entry: TreningsloggConfigEntry) -> bool:
    """Last ut Treningslogg."""
    unloaded = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unloaded:
        await entry.runtime_data.async_save_now()
        _remove_panel(hass)
    return unloaded


async def async_remove_entry(hass: HomeAssistant, entry: TreningsloggConfigEntry) -> None:
    """Slett lagrede data når integrasjonen fjernes."""
    await TreningsloggData.async_remove_storage(hass, entry.entry_id)
