"""Tester at påminnelsene virker i Home Assistant."""

from __future__ import annotations

from pathlib import Path
import shutil

from freezegun.api import FrozenDateTimeFactory
from homeassistant.const import ATTR_ENTITY_ID
from homeassistant.core import HomeAssistant
from homeassistant.setup import async_setup_component
from homeassistant.util import dt as dt_util
import pytest
from pytest_homeassistant_custom_component.common import (
    MockConfigEntry,
    async_fire_time_changed,
    async_mock_service,
)

from custom_components.treningslogg.const import DOMAIN

BLUEPRINTS = Path(__file__).parent.parent / "blueprints" / "automation" / "treningslogg"


async def _setup(hass: HomeAssistant, tmp_path: Path, blueprint: str, inputs: dict) -> list:
    await hass.config.async_set_time_zone("Europe/Oslo")
    hass.config.config_dir = str(tmp_path)
    target = tmp_path / "blueprints" / "automation" / "treningslogg"
    target.mkdir(parents=True)
    shutil.copy(BLUEPRINTS / blueprint, target / blueprint)

    entry = MockConfigEntry(domain=DOMAIN, options={})
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()

    calls = async_mock_service(hass, "notify", "send_message")
    assert await async_setup_component(
        hass,
        "automation",
        {
            "automation": {
                "id": "paminnelse",
                "use_blueprint": {
                    "path": f"treningslogg/{blueprint}",
                    "input": inputs,
                },
            }
        },
    )
    await hass.async_block_till_done()
    states = [s for s in hass.states.async_all("automation")]
    assert states and states[0].state == "on", states
    return calls


@pytest.mark.parametrize("expected_lingering_timers", [True])
async def test_list_reminder(
    hass: HomeAssistant,
    tmp_path: Path,
    freezer: FrozenDateTimeFactory,
    expected_lingering_timers: bool,
) -> None:
    """Varsel kommer når det er øvelser igjen, og ikke når alt er gjort."""
    freezer.move_to(dt_util.parse_datetime("2026-12-21T17:00:00+01:00"))
    calls = await _setup(
        hass,
        tmp_path,
        "paminnelse_liste.yaml",
        {"liste": "todo.treningslogg_daglig_mobilitet", "varsel_til": "notify.mobil"},
    )
    freezer.move_to(dt_util.parse_datetime("2026-12-21T18:00:00+01:00"))
    async_fire_time_changed(hass)
    await hass.async_block_till_done()
    assert len(calls) == 1
    assert calls[0].data["message"] == "Du har øvelser igjen på listen i dag."
    assert calls[0].data[ATTR_ENTITY_ID] == ["notify.mobil"]

    # Alt gjort neste dag: ingen varsel
    freezer.move_to(dt_util.parse_datetime("2026-12-22T17:00:00+01:00"))
    async_fire_time_changed(hass)
    await hass.async_block_till_done()
    for uid in ("katt_ku", "apen_bok", "hofte_90_90", "hoftehengsel", "gatur"):
        await hass.services.async_call(
            "todo",
            "update_item",
            {
                ATTR_ENTITY_ID: "todo.treningslogg_daglig_mobilitet",
                "item": uid,
                "status": "completed",
            },
            blocking=True,
        )
    freezer.move_to(dt_util.parse_datetime("2026-12-22T18:00:00+01:00"))
    async_fire_time_changed(hass)
    await hass.async_block_till_done()
    assert len(calls) == 1


@pytest.mark.parametrize("expected_lingering_timers", [True])
async def test_checkin_reminder(
    hass: HomeAssistant,
    tmp_path: Path,
    freezer: FrozenDateTimeFactory,
    expected_lingering_timers: bool,
) -> None:
    """Varsel om daglig sjekk kommer bare hvis du ikke har registrert noe."""
    freezer.move_to(dt_util.parse_datetime("2026-12-21T08:00:00+01:00"))
    calls = await _setup(
        hass,
        tmp_path,
        "paminnelse_sjekk.yaml",
        {
            "sjekk_sensor": "binary_sensor.treningslogg_sjekk_gjort_i_dag",
            "varsel_til": "notify.mobil",
        },
    )
    freezer.move_to(dt_util.parse_datetime("2026-12-21T09:00:00+01:00"))
    async_fire_time_changed(hass)
    await hass.async_block_till_done()
    assert len(calls) == 1

    freezer.move_to(dt_util.parse_datetime("2026-12-22T08:00:00+01:00"))
    async_fire_time_changed(hass)
    await hass.async_block_till_done()
    await hass.services.async_call(
        "number",
        "set_value",
        {ATTR_ENTITY_ID: "number.treningslogg_registrer_ryggsmerte", "value": 2},
        blocking=True,
    )
    freezer.move_to(dt_util.parse_datetime("2026-12-22T09:00:00+01:00"))
    async_fire_time_changed(hass)
    await hass.async_block_till_done()
    assert len(calls) == 1
