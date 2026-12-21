"""Websocket-API for Treningslogg-panelet.

To kommandoer:

- ``treningslogg/subscribe``: sender alt panelet trenger, og på nytt ved hver endring.
- ``treningslogg/action``: alle endringer fra panelet, med ``action`` og ``data``.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

try:  # Home Assistant 2026.10+ bruker probatio i stedet for voluptuous
    import probatio as vol
except ImportError:  # eldre versjoner
    import voluptuous as vol

from homeassistant.components import websocket_api
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import CALLBACK_TYPE, HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from homeassistant.helpers.dispatcher import async_dispatcher_connect
from homeassistant.helpers.event import async_call_later
from homeassistant.util import dt as dt_util

from .const import (
    CONF_ACTIVITY_SENSOR,
    CONF_STEPS_DAILY,
    CONF_STEPS_SENSOR,
    CONF_WEIGHT_SENSOR,
    DOMAIN,
    LIST_SESSION,
    LISTS,
    SIGNAL_UPDATED,
)
from .data import TreningsloggData

SENSOR_KEYS = (CONF_WEIGHT_SENSOR, CONF_STEPS_SENSOR, CONF_STEPS_DAILY, CONF_ACTIVITY_SENSOR)


@callback
def async_register_websocket(hass: HomeAssistant) -> None:
    """Registrer kommandoene."""
    websocket_api.async_register_command(hass, ws_subscribe)
    websocket_api.async_register_command(hass, ws_action)


def _entry(hass: HomeAssistant) -> ConfigEntry | None:
    entries = hass.config_entries.async_loaded_entries(DOMAIN)
    return entries[0] if entries else None


def _snapshot(hass: HomeAssistant) -> dict[str, Any] | None:
    if (entry := _entry(hass)) is None:
        return None
    data: TreningsloggData = entry.runtime_data
    snap = data.snapshot()
    snap["sensors"] = {key: entry.options.get(key) for key in SENSOR_KEYS}
    return snap


@websocket_api.websocket_command({vol.Required("type"): "treningslogg/subscribe"})
@callback
def ws_subscribe(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """Send tilstanden nå og ved hver endring (samlet, høyst et par ganger i sekundet)."""
    msg_id = msg["id"]
    pending: CALLBACK_TYPE | None = None

    @callback
    def _send(_now: Any = None) -> None:
        nonlocal pending
        pending = None
        connection.send_message(websocket_api.event_message(msg_id, {"data": _snapshot(hass)}))

    @callback
    def _schedule() -> None:
        nonlocal pending
        if pending is None:
            pending = async_call_later(hass, 0.3, _send)

    unsub_signal = async_dispatcher_connect(hass, SIGNAL_UPDATED, _schedule)

    @callback
    def _unsub() -> None:
        unsub_signal()
        if pending is not None:
            pending()

    connection.subscriptions[msg_id] = _unsub
    connection.send_result(msg_id)
    _send()


def _when(data: dict[str, Any]) -> Any:
    """Tidspunkt fra panelet: «2026-12-20» eller «2026-12-20T18:30» i lokal tid."""
    value = data.get("when")
    if not value:
        return None
    parsed = dt_util.parse_datetime(value) if "T" in value else None
    if parsed is None:
        day = dt_util.parse_date(value)
        if day is None:
            raise ValueError("Ugyldig dato")
        parsed = dt_util.as_utc(dt_util.start_of_local_day(day).replace(hour=12))  # midt på dagen
    elif parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=dt_util.get_default_time_zone())
    return parsed


def _set_sensors(hass: HomeAssistant, entry: ConfigEntry, data: dict[str, Any]) -> None:
    options = dict(entry.options)
    for key in SENSOR_KEYS:
        if key in data:
            if data[key]:
                options[key] = data[key]
            else:
                options.pop(key, None)
    if options != entry.options:
        hass.config_entries.async_update_entry(entry, options=options)
        hass.config_entries.async_schedule_reload(entry.entry_id)


ACTIONS: dict[str, Callable[[TreningsloggData, dict[str, Any]], Any]] = {
    # Innstillinger og program
    "set_level": lambda d, p: d.set_level(p["level"]),
    "set_program_type": lambda d, p: d.set_program_type(p["program_type"]),
    "set_pilates": lambda d, p: d.set_pilates(bool(p["enabled"])),
    "set_training_days": lambda d, p: d.set_training_days(list(p["days"])),
    "set_weekly_goal": lambda d, p: d.set_weekly_goal(int(p["goal"])),
    "set_walk_goal": lambda d, p: d.set_walk_goal(int(p["minutes"])),
    "set_vest": lambda d, p: d.set_vest_kg(float(p["kg"])),
    # Dagens økt og mobilitet
    "check": lambda d, p: d.set_item_done(p["key"], bool(p["done"]), p.get("list", LIST_SESSION)),
    "choose_today": lambda d, p: d.choose_today(p["choice"]),
    "complete": lambda d, p: d.complete_session(),
    "reset_today": lambda d, p: d.reset_today(),
    "set_rating": lambda d, p: d.set_rating(p["rating"]),
    "set_note": lambda d, p: d.set_note(str(p["note"])),
    # Registreringer
    "log_checkin": lambda d, p: d.log_checkin(p["region"], int(p["value"])),
    "log_weight": lambda d, p: d.log_weight(float(p["kg"])),
    "log_walk": lambda d, p: d.log_walk(
        float(p["minutes"]), float(p["vest_kg"]) if "vest_kg" in p else None
    ),
    # Loggen
    "add_entry": lambda d, p: d.add_entry(p["kind"], dict(p.get("fields", {})), _when(p)),
    "update_entry": lambda d, p: d.update_entry(p["kind"], p["time"], dict(p["fields"])),
    "delete_entry": lambda d, p: d.delete_entry(p["kind"], p["time"]),
    # Øvelser
    "exercise_add": lambda d, p: d.add_exercise(
        p["plan"], p["name"], p.get("dose", ""), p.get("how", "")
    ),
    "exercise_update": lambda d, p: d.update_exercise(
        p["plan"], p["key"], name=p.get("name"), dose=p.get("dose"), how=p.get("how")
    ),
    "exercise_remove": lambda d, p: d.remove_exercise(p["plan"], p["key"]),
    "exercise_move": lambda d, p: d.move_exercise(p["plan"], p["key"], p.get("previous")),
    "exercise_reset": lambda d, p: d.reset_programs(),
}


@websocket_api.websocket_command(
    {
        vol.Required("type"): "treningslogg/action",
        vol.Required("action"): str,
        vol.Optional("data", default={}): dict,
    }
)
@callback
def ws_action(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """Utfør en endring fra panelet."""
    entry = _entry(hass)
    if entry is None:
        connection.send_error(msg["id"], "not_loaded", "Treningslogg er ikke lastet inn")
        return
    action, payload = msg["action"], msg["data"]
    if action == "set_sensors":
        _set_sensors(hass, entry, payload)
        connection.send_result(msg["id"])
        return
    if action not in ACTIONS:
        connection.send_error(msg["id"], "unknown_action", f"Ukjent handling: {action}")
        return
    if payload.get("list") not in (None, *LISTS):
        connection.send_error(msg["id"], "invalid", "Ukjent liste")
        return
    try:
        result = ACTIONS[action](entry.runtime_data, payload)
    except ServiceValidationError as err:
        connection.send_error(
            msg["id"], "invalid", str(err) or err.translation_key or "Ugyldig handling"
        )
        return
    except (HomeAssistantError, KeyError, TypeError, ValueError) as err:
        connection.send_error(msg["id"], "invalid", str(err) or type(err).__name__)
        return
    connection.send_result(msg["id"], result if isinstance(result, (dict, str)) else None)
