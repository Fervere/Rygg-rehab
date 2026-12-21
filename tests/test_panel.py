"""Tester for panelet: websocket-API og registrering i sidemenyen."""

from __future__ import annotations

from freezegun.api import FrozenDateTimeFactory
from homeassistant.core import HomeAssistant
from homeassistant.util import dt as dt_util
import pytest
from pytest_homeassistant_custom_component.common import (
    MockConfigEntry,
    async_fire_time_changed,
)
from pytest_homeassistant_custom_component.typing import WebSocketGenerator

from custom_components.treningslogg.const import DOMAIN

MONDAY = "2026-12-21T10:00:00+01:00"


@pytest.fixture
async def entry(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> MockConfigEntry:
    """Sett opp integrasjonen en mandag."""
    await hass.config.async_set_time_zone("Europe/Oslo")
    freezer.move_to(dt_util.parse_datetime(MONDAY))
    entry = MockConfigEntry(domain=DOMAIN, title="Treningslogg", options={})
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


class Panel:
    """Liten hjelper som snakker med websocket-API-et slik panelet gjør."""

    def __init__(self, client, freezer: FrozenDateTimeFactory, hass: HomeAssistant) -> None:
        self.client = client
        self.freezer = freezer
        self.hass = hass
        self.sub_id: int | None = None

    async def subscribe(self) -> dict:
        await self.client.send_json_auto_id({"type": "treningslogg/subscribe"})
        result = await self.client.receive_json()
        assert result["success"], result
        self.sub_id = result["id"]
        event = await self.client.receive_json()
        return event["event"]["data"]

    async def act(self, action: str, **data) -> dict:
        await self.client.send_json_auto_id(
            {"type": "treningslogg/action", "action": action, "data": data}
        )
        while True:
            msg = await self.client.receive_json()
            if msg.get("type") == "result":
                return msg

    async def latest(self) -> dict:
        """Vent på neste samlede oppdatering etter endringer."""
        self.freezer.tick(1)
        async_fire_time_changed(self.hass)
        await self.hass.async_block_till_done()
        msg = await self.client.receive_json()
        assert msg["type"] == "event", msg
        return msg["event"]["data"]


@pytest.fixture
async def panel(
    hass: HomeAssistant,
    entry: MockConfigEntry,
    hass_ws_client: WebSocketGenerator,
    freezer: FrozenDateTimeFactory,
) -> Panel:
    """Koble til websocket som panelet."""
    return Panel(await hass_ws_client(hass), freezer, hass)


async def test_snapshot(panel: Panel) -> None:
    """Panelet får alt det trenger i første melding."""
    data = await panel.subscribe()
    assert data["settings"]["level"] == "niva_1"
    assert data["settings"]["training_days"] == ["mon", "wed", "fri"]
    assert data["today"]["choice"] == "a"
    assert data["today"]["title"] == "Økt A – Sete og rygg"
    assert len(data["today"]["session"]) == 5
    assert len(data["today"]["mobility"]) == 5
    assert data["today"]["choices"] == ["hvile", "a", "b", "c"]
    assert [w["variant"] for w in data["week_plan"]] == ["A", None, "B", None, "C", None, None]
    assert data["week_plan"][0]["today"] is True
    assert data["recommendation"]["state"] == "fortsett"
    assert data["sensors"] == {
        "weight_sensor": None,
        "steps_sensor": None,
        "steps_daily": None,
        "activity_sensor": None,
    }
    assert "niva_3_p" in data["programs"]
    assert data["meta"]["plans"][-1] == "mobilitet"


async def test_actions_update_snapshot(panel: Panel) -> None:
    """Endringer fra panelet gir ny tilstand."""
    await panel.subscribe()
    assert (await panel.act("set_level", level="niva_2"))["success"]
    assert (await panel.act("set_pilates", enabled=True))["success"]
    assert (await panel.act("set_training_days", days=["tue", "mon", "thu", "sat"]))["success"]
    assert (await panel.act("log_checkin", region="rygg", value=3))["success"]
    assert (await panel.act("set_vest", kg=4))["success"]
    assert (await panel.act("log_walk", minutes=40))["success"]
    assert (await panel.act("check", key="katt_ku", done=True, list="mobilitet"))["success"]
    data = await panel.latest()
    assert data["settings"]["level"] == "niva_2"
    assert data["settings"]["pilates"] is True
    assert data["settings"]["training_days"] == ["mon", "tue", "thu", "sat"]
    assert data["settings"]["weekly_goal"] == 4
    assert data["stats"]["latest"]["rygg"] == 3
    assert data["stats"]["walk_minutes_week"] == 40
    assert data["logs"]["walks"][0]["vest_kg"] == 4
    mobility = {e["key"]: e["done"] for e in data["today"]["mobility"]}
    assert mobility["katt_ku"] is True
    assert mobility["gatur"] is True  # turen på 40 min huket av gåturen
    assert data["today"]["choices"] == ["hvile", "a", "b", "c", "p"]

    assert (await panel.act("complete"))["success"]
    assert (await panel.act("set_rating", rating="bra"))["success"]
    assert (await panel.act("set_note", note="Kjente setet"))["success"]
    data = await panel.latest()
    assert data["today"]["logged"] is True
    assert data["logs"]["sessions"][-1]["rating"] == "bra"
    assert data["logs"]["sessions"][-1]["note"] == "Kjente setet"


async def test_edit_log(panel: Panel) -> None:
    """Legg til tilbake i tid, rett og slett."""
    await panel.subscribe()
    assert (await panel.act("log_weight", kg=72))["success"]
    res = await panel.act("add_entry", kind="weight", when="2026-12-10", fields={"kg": 74})
    assert res["success"], res
    res = await panel.act(
        "add_entry",
        kind="session",
        when="2026-12-19",
        fields={"level": "niva_1", "variant": "B", "rating": "tung", "note": "Glemte å registrere"},
    )
    assert res["success"], res
    data = await panel.latest()
    weights = data["logs"]["weights"]
    assert [w["kg"] for w in weights] == [74, 72]  # sortert etter tid
    assert data["stats"]["latest_weight"] == 72
    assert data["stats"]["sessions_total"] == 1

    old = weights[0]["time"]
    assert (await panel.act("update_entry", kind="weight", time=old, fields={"kg": 73.5}))[
        "success"
    ]
    session_time = data["logs"]["sessions"][0]["time"]
    assert (await panel.act("delete_entry", kind="session", time=session_time))["success"]
    data = await panel.latest()
    assert data["logs"]["weights"][0]["kg"] == 73.5
    assert data["logs"]["sessions"] == []

    # Ugyldige verdier avvises
    bad = await panel.act("add_entry", kind="checkin", fields={"region": "rygg", "value": 14})
    assert not bad["success"]
    bad = await panel.act("delete_entry", kind="weight", time="finnes-ikke")
    assert not bad["success"]
    bad = await panel.act("tull")
    assert bad["error"]["code"] == "unknown_action"


async def test_edit_exercises(panel: Panel) -> None:
    """Øvelser kan legges til, flyttes, endres og slettes fra panelet."""
    await panel.subscribe()
    res = await panel.act(
        "exercise_add", plan="niva_1_a", name="Hip thrust", dose="3 × 8", how="Mot sofaen"
    )
    assert res["success"]
    assert res["result"] == "hip_thrust"
    assert (await panel.act("exercise_move", plan="niva_1_a", key="hip_thrust", previous=None))[
        "success"
    ]
    assert (await panel.act("exercise_update", plan="niva_1_a", key="hip_thrust", dose="4 × 8"))[
        "success"
    ]
    data = await panel.latest()
    assert data["programs"]["niva_1_a"][0]["key"] == "hip_thrust"
    assert data["programs"]["niva_1_a"][0]["dose"] == "4 × 8"
    assert data["today"]["session"][0]["name"] == "Hip thrust"
    assert (await panel.act("exercise_remove", plan="niva_1_a", key="hip_thrust"))["success"]
    assert (await panel.act("exercise_reset"))["success"]
    data = await panel.latest()
    assert data["programs"]["niva_1_a"][0]["key"] == "hofteloft"


async def test_set_sensors_reloads(
    hass: HomeAssistant, panel: Panel, entry: MockConfigEntry
) -> None:
    """Sensorvalg i panelet lagres i innstillingene og laster integrasjonen på nytt."""
    hass.states.async_set("sensor.skritt", "100")
    await panel.subscribe()
    res = await panel.act("set_sensors", steps_sensor="sensor.skritt", weight_sensor="")
    assert res["success"]
    await hass.async_block_till_done()
    assert entry.options == {"steps_sensor": "sensor.skritt"}
    hass.states.async_set("sensor.skritt", "350")
    await hass.async_block_till_done()
    assert hass.states.get("sensor.treningslogg_skritt_i_dag").state == "250"


async def test_set_steps_daily(hass: HomeAssistant, panel: Panel, entry: MockConfigEntry) -> None:
    """Valget for dagsteller kan slås på og av i panelet."""
    await panel.subscribe()
    assert (await panel.act("set_sensors", steps_sensor="sensor.skritt", steps_daily=True))[
        "success"
    ]
    await hass.async_block_till_done()
    assert entry.options == {"steps_sensor": "sensor.skritt", "steps_daily": True}
    hass.states.async_set("sensor.skritt", "350")
    await hass.async_block_till_done()
    assert hass.states.get("sensor.treningslogg_skritt_i_dag").state == "350"
    assert (await panel.act("set_sensors", steps_daily=False))["success"]
    await hass.async_block_till_done()
    assert entry.options == {"steps_sensor": "sensor.skritt"}


async def test_panel_registered(hass: HomeAssistant, entry: MockConfigEntry) -> None:
    """Med frontend lastet får Treningslogg et panel i sidemenyen, som fjernes ved utlasting."""
    from homeassistant.components.frontend import DATA_PANELS

    from custom_components.treningslogg import _async_register_panel

    hass.config.components.add("frontend")
    await _async_register_panel(hass)
    panel = hass.data[DATA_PANELS]["treningslogg"]
    assert panel.sidebar_title == "Treningslogg"
    assert panel.config["_panel_custom"]["name"] == "treningslogg-panel"
    assert panel.config["_panel_custom"]["module_url"].startswith(
        "/treningslogg_static/treningslogg-panel.js?v="
    )
    assert await hass.config_entries.async_unload(entry.entry_id)
    assert "treningslogg" not in hass.data[DATA_PANELS]
