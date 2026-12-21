"""Tester for Treningslogg."""

from __future__ import annotations

from datetime import timedelta

from freezegun.api import FrozenDateTimeFactory
from homeassistant.config_entries import ConfigEntryState
from homeassistant.const import ATTR_ENTITY_ID
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.exceptions import ServiceValidationError
from homeassistant.util import dt as dt_util
import pytest
from pytest_homeassistant_custom_component.common import (
    MockConfigEntry,
    async_fire_time_changed,
)

from custom_components.treningslogg.const import CONF_WEIGHT_SENSOR, DOMAIN, WEEKDAYS

TODO = "todo.treningslogg_dagens_okt"
NIVA = "select.treningslogg_niva"
DAGENS = "select.treningslogg_dagens_okt"
UKEPLAN = "sensor.treningslogg_ukeplan"
VEKT_INN = "number.treningslogg_registrer_vekt"
SMERTE_INN = "number.treningslogg_registrer_ryggsmerte"
HOFTE_INN = "number.treningslogg_registrer_hoftesmerte"
STIV_INN = "number.treningslogg_registrer_stivhet"
UKEMAL = "number.treningslogg_ukemal"
FULLFOR = "button.treningslogg_fullfor_okt"
NULLSTILL = "button.treningslogg_nullstill_dagens_okt"
VEKT = "sensor.treningslogg_vekt"
VEKTENDRING = "sensor.treningslogg_vektendring_30_dager"
SMERTE = "sensor.treningslogg_ryggsmerte"
HOFTE = "sensor.treningslogg_hoftesmerte"
STIV = "sensor.treningslogg_stivhet"
ANBEFALING = "sensor.treningslogg_anbefaling"
STREAK = "sensor.treningslogg_mobilitet_dager_pa_rad"
UKEMAL_NADD = "binary_sensor.treningslogg_ukemal_nadd"
SJEKK = "binary_sensor.treningslogg_sjekk_gjort_i_dag"
MOBILITET = "todo.treningslogg_daglig_mobilitet"
SMERTE_SNITT = "sensor.treningslogg_smerte_snitt_7_dager"
UKA = "sensor.treningslogg_okter_denne_uka"
TOTALT = "sensor.treningslogg_okter_totalt"
SISTE = "sensor.treningslogg_siste_okt"
NESTE = "sensor.treningslogg_neste_okt"

VURDERING = "select.treningslogg_dagens_vurdering"
NOTAT = "text.treningslogg_dagens_notat"

ALL_ENTITIES = [
    VURDERING,
    NOTAT,
    TODO,
    NIVA,
    DAGENS,
    UKEPLAN,
    VEKT_INN,
    SMERTE_INN,
    FULLFOR,
    NULLSTILL,
    VEKT,
    VEKTENDRING,
    SMERTE,
    SMERTE_SNITT,
    HOFTE_INN,
    STIV_INN,
    UKEMAL,
    HOFTE,
    STIV,
    ANBEFALING,
    STREAK,
    UKEMAL_NADD,
    SJEKK,
    MOBILITET,
    UKA,
    TOTALT,
    SISTE,
    NESTE,
]


MONDAY = "2026-12-21T10:00:00+01:00"


@pytest.fixture
async def setup(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> MockConfigEntry:
    """Sett opp integrasjonen en mandag (treningsdag med økt A)."""
    await hass.config.async_set_time_zone("Europe/Oslo")
    freezer.move_to(dt_util.parse_datetime(MONDAY))
    entry = MockConfigEntry(domain=DOMAIN, title="Treningslogg", options={})
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


async def _items(hass: HomeAssistant, entity_id: str = TODO) -> list[dict]:
    result = await hass.services.async_call(
        "todo",
        "get_items",
        {ATTR_ENTITY_ID: entity_id},
        blocking=True,
        return_response=True,
    )
    return result[entity_id]["items"]


async def _check(hass: HomeAssistant, uid: str, done: bool = True) -> None:
    await hass.services.async_call(
        "todo",
        "update_item",
        {ATTR_ENTITY_ID: TODO, "item": uid, "status": "completed" if done else "needs_action"},
        blocking=True,
    )


async def _press(hass: HomeAssistant, entity_id: str) -> None:
    await hass.services.async_call("button", "press", {ATTR_ENTITY_ID: entity_id}, blocking=True)


async def _set_number(hass: HomeAssistant, entity_id: str, value: float) -> None:
    await hass.services.async_call(
        "number", "set_value", {ATTR_ENTITY_ID: entity_id, "value": value}, blocking=True
    )


async def test_config_flow(hass: HomeAssistant) -> None:
    """Oppsett i UI lager én oppføring, og en til blir avvist."""
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": "user"})
    assert result["type"] is FlowResultType.FORM
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_WEIGHT_SENSOR: "sensor.vekt"}
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["options"] == {CONF_WEIGHT_SENSOR: "sensor.vekt"}
    await hass.async_block_till_done()

    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": "user"})
    assert result["type"] is FlowResultType.ABORT


async def test_options_flow_clears_sensor(hass: HomeAssistant) -> None:
    """Innstillingene kan fjerne vektsensoren."""
    entry = MockConfigEntry(domain=DOMAIN, options={CONF_WEIGHT_SENSOR: "sensor.vekt"})
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    result = await hass.config_entries.options.async_init(entry.entry_id)
    assert result["type"] is FlowResultType.MENU
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {"next_step_id": "sensors"}
    )
    result = await hass.config_entries.options.async_configure(result["flow_id"], {})
    assert result["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()
    assert entry.options == {}
    assert entry.state is ConfigEntryState.LOADED


async def test_entities_created(hass: HomeAssistant, setup: MockConfigEntry) -> None:
    """Alle entitetene finnes med faste ID-er."""
    for entity_id in ALL_ENTITIES:
        assert hass.states.get(entity_id) is not None, entity_id
    assert hass.states.get(NIVA).state == "niva_1"
    assert hass.states.get(DAGENS).state == "a"
    assert hass.states.get(DAGENS).attributes["okt"] == "Økt A – Sete og rygg"
    assert hass.states.get(NESTE).state == "okt_a"
    assert hass.states.get(NESTE).attributes["dag"] == "i dag"
    assert hass.states.get(TODO).state == "5"
    plan = hass.states.get(UKEPLAN)
    assert plan.state == "3"
    assert plan.attributes["mandag"] == "Økt A – Sete og rygg"
    assert plan.attributes["onsdag"] == "Økt B – Hofte og kjerne"
    assert plan.attributes["fredag"] == "Økt C – Helkropp, lett"
    assert plan.attributes["tirsdag"] == "Hvile – mobilitet og gåtur"
    assert hass.states.get(TOTALT).state == "0"
    items = await _items(hass)
    assert items[0]["summary"] == "Hofteløft – 3 × 10–12"
    assert items[0]["description"].startswith("Ligg på ryggen")


async def test_check_all_logs_session(hass: HomeAssistant, setup: MockConfigEntry) -> None:
    """Når alt er huket av, registreres økta automatisk."""
    items = await _items(hass)
    for item in items[:-1]:
        await _check(hass, item["uid"])
    assert hass.states.get(TODO).state == "1"
    assert hass.states.get(TOTALT).state == "0"

    await _check(hass, items[-1]["uid"])
    assert hass.states.get(TODO).state == "0"
    assert hass.states.get(TOTALT).state == "1"
    assert hass.states.get(UKA).state == "1"
    assert hass.states.get(SISTE).state not in ("unknown", "unavailable")

    # Fjerner man en hake etterpå, står økta fortsatt
    await _check(hass, items[0]["uid"], done=False)
    assert hass.states.get(TOTALT).state == "1"

    # Fullfør-knappen nekter å registrere samme dag to ganger
    with pytest.raises(ServiceValidationError):
        await _press(hass, FULLFOR)

    # Nullstill angrer
    await _press(hass, NULLSTILL)
    assert hass.states.get(TOTALT).state == "0"
    assert hass.states.get(TODO).state == "5"


async def test_week_plan(
    hass: HomeAssistant, setup: MockConfigEntry, freezer: FrozenDateTimeFactory
) -> None:
    """Ukeplanen gir A mandag, hvile tirsdag, B onsdag, C fredag."""
    await _press(hass, FULLFOR)
    assert hass.states.get(NESTE).state == "okt_b"
    assert hass.states.get(NESTE).attributes["dag"] == "onsdag"

    await _next_day(hass, freezer)  # tirsdag
    assert hass.states.get(DAGENS).state == "hvile"
    assert hass.states.get(TODO).state == "0"
    with pytest.raises(ServiceValidationError):
        await _press(hass, FULLFOR)
    assert hass.states.get(NESTE).attributes["dag"] == "i morgen"

    # Ta igjen en økt på en hviledag
    await hass.services.async_call(
        "select", "select_option", {ATTR_ENTITY_ID: DAGENS, "option": "c"}, blocking=True
    )
    assert (await _items(hass))[0]["uid"] == "hofteloft_hold"
    await _press(hass, FULLFOR)
    with pytest.raises(ServiceValidationError):  # kan ikke bytte etter registrering
        await hass.services.async_call(
            "select", "select_option", {ATTR_ENTITY_ID: DAGENS, "option": "a"}, blocking=True
        )

    await _next_day(hass, freezer)  # onsdag
    assert hass.states.get(DAGENS).state == "b"
    assert (await _items(hass))[0]["uid"] == "sidebeinloft"

    # Bytt nivå: dagens liste følger med
    await hass.services.async_call(
        "select", "select_option", {ATTR_ENTITY_ID: NIVA, "option": "niva_3"}, blocking=True
    )
    assert (await _items(hass))[0]["uid"] == "hip_thrust_vekt"
    assert hass.states.get(UKEPLAN).attributes["onsdag"] == "Økt B – Sete og rygg"


async def test_training_days(hass: HomeAssistant, setup: MockConfigEntry) -> None:
    """Treningsdager velges i menyen, og ukemålet følger antall dager."""
    result = await _menu(hass, setup, "training_days")
    result = await hass.config_entries.options.async_configure(result["flow_id"], {"dager": []})
    assert result["errors"] == {"base": "no_days"}
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {"dager": ["tue", "thu", "sat", "sun"]}
    )
    assert result["type"] is FlowResultType.MENU
    plan = hass.states.get(UKEPLAN).attributes
    assert plan["mandag"].startswith("Hvile")
    assert plan["tirsdag"].startswith("Økt A")
    assert plan["torsdag"].startswith("Økt B")
    assert plan["lørdag"].startswith("Økt C")
    assert plan["søndag"].startswith("Økt A")
    assert hass.states.get(UKEMAL).state == "4"
    assert hass.states.get(DAGENS).state == "hvile"  # mandag er nå hviledag


async def test_weight_and_pain(
    hass: HomeAssistant, setup: MockConfigEntry, freezer: FrozenDateTimeFactory
) -> None:
    """Vekt og smerte logges, med endring og snitt."""
    await _set_number(hass, VEKT_INN, 72.4)
    assert hass.states.get(VEKT).state == "72.4"
    assert hass.states.get(VEKT_INN).state == "72.4"
    assert hass.states.get(VEKTENDRING).state == "unknown"

    freezer.tick(timedelta(days=10))
    await _set_number(hass, VEKT_INN, 71.6)
    assert float(hass.states.get(VEKTENDRING).state) == pytest.approx(-0.8)

    await _set_number(hass, SMERTE_INN, 4)
    await _set_number(hass, SMERTE_INN, 2)
    assert hass.states.get(SMERTE).state == "2"
    assert float(hass.states.get(SMERTE_SNITT).state) == pytest.approx(3.0)

    freezer.tick(timedelta(days=8))
    await _set_number(hass, SMERTE_INN, 1)
    assert float(hass.states.get(SMERTE_SNITT).state) == pytest.approx(1.0)


async def test_weight_sensor(hass: HomeAssistant) -> None:
    """Målinger fra en vektsensor logges, også i pund."""
    hass.states.async_set("sensor.vekt", "71.1", {"unit_of_measurement": "kg"})
    entry = MockConfigEntry(domain=DOMAIN, options={CONF_WEIGHT_SENSOR: "sensor.vekt"})
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    assert hass.states.get(VEKT).state == "71.1"

    hass.states.async_set("sensor.vekt", "unavailable")
    await hass.async_block_till_done()
    hass.states.async_set("sensor.vekt", "71.1", {"unit_of_measurement": "kg"})
    await hass.async_block_till_done()
    assert len(entry.runtime_data.weights) == 1  # samme verdi logges ikke to ganger

    hass.states.async_set("sensor.vekt", "155", {"unit_of_measurement": "lb"})
    await hass.async_block_till_done()
    assert float(hass.states.get(VEKT).state) == pytest.approx(70.31, abs=0.01)


async def test_data_survives_reload(hass: HomeAssistant, setup: MockConfigEntry) -> None:
    """Loggen er lagret og kommer tilbake etter omlasting."""
    await _set_number(hass, VEKT_INN, 80)
    await _press(hass, FULLFOR)
    assert await hass.config_entries.async_reload(setup.entry_id)
    await hass.async_block_till_done()
    assert hass.states.get(VEKT).state == "80.0"
    assert hass.states.get(TOTALT).state == "1"
    assert hass.states.get(TODO).state == "0"


async def test_week_counter_resets(
    hass: HomeAssistant, setup: MockConfigEntry, freezer: FrozenDateTimeFactory
) -> None:
    """Økter denne uka starter på null igjen på mandag."""
    freezer.move_to(dt_util.parse_datetime("2026-12-23T10:00:00+01:00"))  # onsdag
    async_fire_time_changed(hass)
    await hass.async_block_till_done()
    await _press(hass, FULLFOR)
    assert hass.states.get(UKA).state == "1"
    freezer.move_to(dt_util.parse_datetime("2026-12-28T00:00:06+01:00"))  # mandag
    async_fire_time_changed(hass)
    await hass.async_block_till_done()
    assert hass.states.get(UKA).state == "0"
    assert hass.states.get(TOTALT).state == "1"


async def test_unload(hass: HomeAssistant, setup: MockConfigEntry) -> None:
    """Integrasjonen kan lastes ut."""
    assert await hass.config_entries.async_unload(setup.entry_id)
    assert setup.state is ConfigEntryState.NOT_LOADED


async def _menu(hass: HomeAssistant, entry: MockConfigEntry, step: str) -> dict:
    result = await hass.config_entries.options.async_init(entry.entry_id)
    return await hass.config_entries.options.async_configure(
        result["flow_id"], {"next_step_id": step}
    )


async def test_options_add_edit_remove_reset(hass: HomeAssistant, setup: MockConfigEntry) -> None:
    """Øvelser kan legges til, endres, fjernes og settes tilbake fra menyen."""
    result = await _menu(hass, setup, "add_exercise")
    assert result["type"] is FlowResultType.FORM
    result = await hass.config_entries.options.async_configure(
        result["flow_id"],
        {
            "program": "niva_1_a",
            "navn": "Monster walk",
            "dose": "3 × 10 steg",
            "beskrivelse": "Strikk rundt anklene, gå diagonalt fremover.",
        },
    )
    assert result["type"] is FlowResultType.MENU  # tilbake til menyen
    items = await _items(hass)
    assert items[-1]["summary"] == "Monster walk – 3 × 10 steg"
    assert items[-1]["description"].startswith(
        "Strikk rundt anklene, gå diagonalt fremover.\n\nUtgangsstilling:"
    )
    assert hass.states.get(TODO).state == "6"

    # Legg til i nivå 2 B (vises ikke i dagens liste)
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {"next_step_id": "add_exercise"}
    )
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {"program": "niva_2_b", "navn": "Monster walk"}
    )
    assert setup.runtime_data.program("niva_2_b")[-1].key == "monster_walk"

    # Endre
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {"next_step_id": "edit_exercise"}
    )
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {"ovelse": "niva_1_a:monster_walk"}
    )
    assert result["step_id"] == "edit_details"
    result = await hass.config_entries.options.async_configure(
        result["flow_id"],
        {"navn": "Monster walk", "dose": "2 × 12 steg", "beskrivelse": "Ny forklaring."},
    )
    items = await _items(hass)
    assert items[-1]["summary"] == "Monster walk – 2 × 12 steg"
    assert items[-1]["description"].startswith("Ny forklaring.\n\n")

    # Fjern
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {"next_step_id": "remove_exercise"}
    )
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {"ovelser": ["niva_1_a:monster_walk", "niva_1_a:clamshell"]}
    )
    assert [i["uid"] for i in await _items(hass)] == [
        "hofteloft",
        "bird_dog",
        "mageliggende_beinloft",
        "mcgill_curl_up",
    ]

    # Gjenopprett
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {"next_step_id": "reset_exercises"}
    )
    result = await hass.config_entries.options.async_configure(result["flow_id"], {})
    assert len(await _items(hass)) == 5
    assert setup.runtime_data.program("niva_2_b")[-1].key == "koffertbaering"

    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {"next_step_id": "finish"}
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY

    # Endringene overlever omstart
    result = await _menu(hass, setup, "add_exercise")
    await hass.config_entries.options.async_configure(
        result["flow_id"], {"program": "niva_1_a", "navn": "Glute kickback", "dose": "3 × 12"}
    )
    assert await hass.config_entries.async_reload(setup.entry_id)
    await hass.async_block_till_done()
    assert (await _items(hass))[-1]["summary"] == "Glute kickback – 3 × 12"


async def test_todo_editing(hass: HomeAssistant, setup: MockConfigEntry) -> None:
    """Øvelser kan legges til og endres rett i listen."""
    await hass.services.async_call(
        "todo",
        "add_item",
        {ATTR_ENTITY_ID: TODO, "item": "Hip thrust – 3 × 8", "description": "Skuldrene på benken."},
        blocking=True,
    )
    items = await _items(hass)
    assert items[-1]["uid"] == "hip_thrust"
    assert items[-1]["description"].startswith("Skuldrene på benken.")

    await hass.services.async_call(
        "todo",
        "update_item",
        {ATTR_ENTITY_ID: TODO, "item": "hip_thrust", "rename": "Hip thrust - 4 × 8"},
        blocking=True,
    )
    await hass.services.async_call(
        "todo",
        "update_item",
        {ATTR_ENTITY_ID: TODO, "item": "hofteloft", "description": "Ny tekst."},
        blocking=True,
    )
    items = await _items(hass)
    assert items[-1]["summary"] == "Hip thrust – 4 × 8"
    assert items[0]["description"].startswith("Ny tekst.\n\nUtgangsstilling: Ligg på ryggen")
    assert items[0]["summary"] == "Hofteløft – 3 × 10–12"
    assert items[0]["status"] == "needs_action"

    # Flytt Hip thrust først, og slett den
    entity = hass.data["todo"].get_entity(TODO)
    await entity.async_move_todo_item("hip_thrust", None)
    assert (await _items(hass))[0]["uid"] == "hip_thrust"
    await hass.services.async_call(
        "todo", "remove_item", {ATTR_ENTITY_ID: TODO, "item": "hip_thrust"}, blocking=True
    )
    assert len(await _items(hass)) == 5


async def test_rating_and_note(
    hass: HomeAssistant, setup: MockConfigEntry, freezer: FrozenDateTimeFactory
) -> None:
    """Vurdering og notat lagres på dagens økt og nullstilles neste dag."""
    await hass.services.async_call(
        "select",
        "select_option",
        {ATTR_ENTITY_ID: VURDERING, "option": "bra"},
        blocking=True,
    )
    await _press(hass, FULLFOR)
    await hass.services.async_call(
        "text",
        "set_value",
        {ATTR_ENTITY_ID: NOTAT, "value": "Kjente det godt i setet"},
        blocking=True,
    )
    assert hass.states.get(VURDERING).state == "bra"
    attrs = hass.states.get(SISTE).attributes
    assert attrs["vurdering"] == "bra"
    assert attrs["notat"] == "Kjente det godt i setet"

    with pytest.raises(ServiceValidationError):
        await hass.services.async_call(
            "select",
            "select_option",
            {ATTR_ENTITY_ID: VURDERING, "option": "tull"},
            blocking=True,
        )

    freezer.tick(timedelta(days=1))
    async_fire_time_changed(hass)
    await hass.async_block_till_done()
    assert hass.states.get(VURDERING).state == "unknown"
    assert hass.states.get(NOTAT).state == ""
    assert hass.states.get(SISTE).attributes["vurdering"] == "bra"


async def _rate_and_complete(hass: HomeAssistant, rating: str) -> None:
    if hass.states.get(DAGENS).state == "hvile":
        await hass.services.async_call(
            "select", "select_option", {ATTR_ENTITY_ID: DAGENS, "option": "a"}, blocking=True
        )
    await hass.services.async_call(
        "select", "select_option", {ATTR_ENTITY_ID: VURDERING, "option": rating}, blocking=True
    )
    await _press(hass, FULLFOR)


async def _next_day(hass: HomeAssistant, freezer: FrozenDateTimeFactory, days: int = 1) -> None:
    freezer.tick(timedelta(days=days))
    async_fire_time_changed(hass)
    await hass.async_block_till_done()


async def test_start_on_level_2(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> None:
    """Du kan hoppe rett til nivå 2 i oppsettet."""
    freezer.move_to(dt_util.parse_datetime(MONDAY))
    await hass.config.async_set_time_zone("Europe/Oslo")
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": "user"})
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"start_level": "niva_2"}
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()
    assert hass.states.get(NIVA).state == "niva_2"
    assert hass.states.get(NESTE).state == "okt_a"
    assert (await _items(hass))[0]["uid"] == "ettbeins_hofteloft"


async def test_mobility_streak(
    hass: HomeAssistant, setup: MockConfigEntry, freezer: FrozenDateTimeFactory
) -> None:
    """Daglig mobilitet teller dager på rad, uavhengig av økta."""
    freezer.move_to(dt_util.parse_datetime("2026-12-21T09:00:00+01:00"))
    await _next_day(hass, freezer, 0)
    items = await _items(hass, MOBILITET)
    assert [i["uid"] for i in items] == [
        "katt_ku",
        "apen_bok",
        "hofte_90_90",
        "hoftehengsel",
        "gatur",
    ]
    assert hass.states.get(STREAK).state == "0"

    for item in items:
        await _check_list(hass, MOBILITET, item["uid"])
    assert hass.states.get(STREAK).state == "1"
    assert hass.states.get(TOTALT).state == "0"  # mobilitet er ikke en økt

    await _next_day(hass, freezer)
    assert hass.states.get(MOBILITET).state == "5"  # ny liste
    assert hass.states.get(STREAK).state == "1"  # i går teller fortsatt
    for item in items:
        await _check_list(hass, MOBILITET, item["uid"])
    assert hass.states.get(STREAK).state == "2"

    await _check_list(hass, MOBILITET, "gatur", done=False)
    assert hass.states.get(STREAK).state == "1"

    await _next_day(hass, freezer, 2)  # hoppet over en dag
    assert hass.states.get(STREAK).state == "0"


async def _check_list(hass: HomeAssistant, entity_id: str, uid: str, done: bool = True) -> None:
    await hass.services.async_call(
        "todo",
        "update_item",
        {ATTR_ENTITY_ID: entity_id, "item": uid, "status": "completed" if done else "needs_action"},
        blocking=True,
    )


async def test_weekly_goal_and_checkin(
    hass: HomeAssistant, setup: MockConfigEntry, freezer: FrozenDateTimeFactory
) -> None:
    """Ukemål og daglig sjekk."""
    assert hass.states.get(UKEMAL).state == "3"
    await _set_number(hass, UKEMAL, 1)
    assert hass.states.get(UKEMAL_NADD).state == "off"
    await _press(hass, FULLFOR)
    assert hass.states.get(UKEMAL_NADD).state == "on"

    assert hass.states.get(SJEKK).state == "off"
    await _set_number(hass, STIV_INN, 4)
    await _set_number(hass, HOFTE_INN, 2)
    assert hass.states.get(SJEKK).state == "on"
    assert hass.states.get(STIV).state == "4"
    assert hass.states.get(HOFTE).state == "2"
    await _next_day(hass, freezer)
    assert hass.states.get(SJEKK).state == "off"
    assert hass.states.get(STIV).state == "4"  # siste verdi vises fortsatt


async def test_recommendation_pain(
    hass: HomeAssistant, setup: MockConfigEntry, freezer: FrozenDateTimeFactory
) -> None:
    """Høy smerte gir råd om å ta det roligere, og vedvarende høy smerte om fysio."""
    assert hass.states.get(ANBEFALING).state == "fortsett"
    await _set_number(hass, SMERTE_INN, 2)
    assert hass.states.get(ANBEFALING).state == "fortsett"
    await _set_number(hass, SMERTE_INN, 6)
    assert hass.states.get(ANBEFALING).state == "ta_det_rolig"
    assert "6 av 10" in hass.states.get(ANBEFALING).attributes["begrunnelse"]

    await _next_day(hass, freezer, 2)
    await _set_number(hass, SMERTE_INN, 1)
    assert hass.states.get(ANBEFALING).state == "fortsett"

    await _next_day(hass, freezer, 8)  # eldre målinger er ute av 7-dagersvinduet
    await _set_number(hass, SMERTE_INN, 7)
    await _set_number(hass, HOFTE_INN, 7)
    await _set_number(hass, SMERTE_INN, 8)
    assert hass.states.get(ANBEFALING).state == "kontakt_fysio"


async def test_recommendation_worsening(
    hass: HomeAssistant, setup: MockConfigEntry, freezer: FrozenDateTimeFactory
) -> None:
    """Smerte som øker over uker gir råd om fysioterapeut."""
    for value in (2, 2, 3):
        await _set_number(hass, SMERTE_INN, value)
        await _next_day(hass, freezer)
    await _next_day(hass, freezer, 14)
    for value in (4, 5, 4):
        await _next_day(hass, freezer, 2)
        await _set_number(hass, SMERTE_INN, value)
    await _next_day(hass, freezer, 2)  # ingen måling siste 36 timer
    assert hass.states.get(ANBEFALING).state == "kontakt_fysio"
    assert "økt" in hass.states.get(ANBEFALING).attributes["begrunnelse"]


async def test_recommendation_ratings(
    hass: HomeAssistant, setup: MockConfigEntry, freezer: FrozenDateTimeFactory
) -> None:
    """Vurderinger styrer anbefalingen."""
    await _rate_and_complete(hass, "vondt")
    assert hass.states.get(ANBEFALING).state == "ta_det_rolig"
    await _next_day(hass, freezer)
    await _rate_and_complete(hass, "bra")
    await _next_day(hass, freezer)
    await _rate_and_complete(hass, "for_lett")
    assert hass.states.get(ANBEFALING).state == "fortsett"
    await _next_day(hass, freezer)
    await _rate_and_complete(hass, "for_lett")
    assert hass.states.get(ANBEFALING).state == "gjor_tyngre"


async def test_recommendation_ready_for_phase_2(
    hass: HomeAssistant, setup: MockConfigEntry, freezer: FrozenDateTimeFactory
) -> None:
    """Etter minst 6 rolige økter over 2 uker på nivå 1 foreslås neste nivå."""
    for _ in range(6):
        await _set_number(hass, SMERTE_INN, 2)
        await _rate_and_complete(hass, "bra")
        await _next_day(hass, freezer, 3)
    assert hass.states.get(ANBEFALING).state == "klar_for_neste_niva"
    await hass.services.async_call(
        "select", "select_option", {ATTR_ENTITY_ID: NIVA, "option": "niva_2"}, blocking=True
    )
    assert hass.states.get(ANBEFALING).state == "fortsett"


async def test_recommendation_step_down(
    hass: HomeAssistant, setup: MockConfigEntry, freezer: FrozenDateTimeFactory
) -> None:
    """To tunge eller vonde økter av tre på nivå 2 eller 3 gir råd om å gå ned et nivå."""
    setup.runtime_data.set_training_days(WEEKDAYS)
    await hass.services.async_call(
        "select", "select_option", {ATTR_ENTITY_ID: NIVA, "option": "niva_2"}, blocking=True
    )
    await _rate_and_complete(hass, "for_tung")
    await _next_day(hass, freezer)
    await _rate_and_complete(hass, "bra")
    await _next_day(hass, freezer)
    await _rate_and_complete(hass, "vondt")
    assert hass.states.get(ANBEFALING).state == "ned_et_niva"

    # På nivå 1 er det ingen nivå under: da blir det «ta det rolig»
    await hass.services.async_call(
        "select", "select_option", {ATTR_ENTITY_ID: NIVA, "option": "niva_1"}, blocking=True
    )
    assert hass.states.get(ANBEFALING).state == "ta_det_rolig"


PROGRAMTYPE = "select.treningslogg_programtype"


async def test_complete_program_rotates_over_weeks(
    hass: HomeAssistant, setup: MockConfigEntry, freezer: FrozenDateTimeFactory
) -> None:
    """Komplett har fire økter. Med tre dager fortsetter rundgangen neste uke."""
    assert hass.states.get(PROGRAMTYPE).state == "rygg_hofte"
    await hass.services.async_call(
        "select",
        "select_option",
        {ATTR_ENTITY_ID: PROGRAMTYPE, "option": "komplett"},
        blocking=True,
    )
    plan = hass.states.get(UKEPLAN).attributes
    assert plan["mandag"].startswith("Økt A")
    assert plan["onsdag"].startswith("Økt B")
    assert plan["fredag"].startswith("Økt C")

    await _next_day(hass, freezer, 7)  # neste mandag
    plan = hass.states.get(UKEPLAN).attributes
    assert plan["mandag"] == "Økt D – Overkropp og holdning"
    assert plan["onsdag"].startswith("Økt A")
    assert plan["fredag"].startswith("Økt B")
    assert hass.states.get(DAGENS).state == "d"
    assert (await _items(hass))[0]["uid"] == "roing_strikk"
    assert hass.states.get(NESTE).state == "okt_d"


async def test_complete_program_four_days(hass: HomeAssistant, setup: MockConfigEntry) -> None:
    """Med fire treningsdager kommer A, B, C og D hver uke."""
    setup.runtime_data.set_program_type("komplett")
    setup.runtime_data.set_training_days(["mon", "tue", "thu", "fri"])
    await hass.async_block_till_done()
    plan = hass.states.get(UKEPLAN).attributes
    assert [plan[d][:5] for d in ("mandag", "tirsdag", "torsdag", "fredag")] == [
        "Økt A",
        "Økt B",
        "Økt C",
        "Økt D",
    ]
    assert hass.states.get(UKEMAL).state == "4"

    # Nivå 3, økt D: overkropp og intervaller
    await hass.services.async_call(
        "select", "select_option", {ATTR_ENTITY_ID: NIVA, "option": "niva_3"}, blocking=True
    )
    await hass.services.async_call(
        "select", "select_option", {ATTR_ENTITY_ID: DAGENS, "option": "d"}, blocking=True
    )
    uids = [i["uid"] for i in await _items(hass)]
    assert uids[0] == "nedtrekk"
    assert uids[-1] == "intervaller_4x4"


async def test_setup_complete_program(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> None:
    """Programtype kan velges i oppsettet."""
    freezer.move_to(dt_util.parse_datetime(MONDAY))
    await hass.config.async_set_time_zone("Europe/Oslo")
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": "user"})
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"start_level": "niva_2", "program_type": "komplett"}
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()
    assert hass.states.get(PROGRAMTYPE).state == "komplett"
    assert hass.states.get(NIVA).state == "niva_2"


GATUR_INN = "number.treningslogg_registrer_gatur"
VEST = "number.treningslogg_vektvest"
GAAMAL = "number.treningslogg_ukemal_gaing"
GAING = "sensor.treningslogg_gaing_denne_uka"
AKTIVE = "sensor.treningslogg_aktive_minutter_denne_uka"
SISTE_TUR = "sensor.treningslogg_siste_gatur"
SKRITT = "sensor.treningslogg_skritt_i_dag"
SKRITT_SNITT = "sensor.treningslogg_skritt_snitt_7_dager"
GAAMAL_NADD = "binary_sensor.treningslogg_gamal_nadd"
PILATES = "switch.treningslogg_pilates"


async def test_walking_with_vest(
    hass: HomeAssistant, setup: MockConfigEntry, freezer: FrozenDateTimeFactory
) -> None:
    """Gåturer med vest logges, teller mot gåmålet og huker av «Gåtur»."""
    assert hass.states.get(GAAMAL).state == "150"
    await _set_number(hass, VEKT_INN, 80)
    await _set_number(hass, VEST, 8)
    await _set_number(hass, GATUR_INN, 30)
    state = hass.states.get(GAING)
    assert state.state == "30"
    assert state.attributes["turer"] == 1
    assert state.attributes["turer_med_vest"] == 1
    assert state.attributes["vest_start_kg"] == 4.0
    assert state.attributes["vest_maks_kg"] == 8.0
    assert hass.states.get(SISTE_TUR).attributes == {
        **hass.states.get(SISTE_TUR).attributes,
        "minutter": 30,
        "vest_kg": 8.0,
    }
    mobility = {i["uid"]: i["status"] for i in await _items(hass, MOBILITET)}
    assert mobility["gatur"] == "completed"
    assert hass.states.get(GAAMAL_NADD).state == "off"

    await _set_number(hass, VEST, 0)
    await _set_number(hass, GATUR_INN, 25)
    assert hass.states.get(GAING).attributes["turer_med_vest"] == 1
    await _set_number(hass, GAAMAL, 50)
    assert hass.states.get(GAAMAL_NADD).state == "on"
    assert hass.states.get(AKTIVE).state == "55"

    await _next_day(hass, freezer, 7)  # ny uke
    assert hass.states.get(GAING).state == "0"


async def test_vest_advice_on_bad_day(hass: HomeAssistant, setup: MockConfigEntry) -> None:
    """På en vond dag rådes du til å gå uten vest."""
    await _set_number(hass, VEST, 6)
    await _set_number(hass, SMERTE_INN, 6)
    assert hass.states.get(ANBEFALING).state == "ta_det_rolig"
    assert "uten vektvest" in hass.states.get(ANBEFALING).attributes["begrunnelse"]


async def test_steps_and_watch_activity(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """Skritt telles fra en teller som bare øker, og klokkeøkter gir aktive minutter."""
    await hass.config.async_set_time_zone("Europe/Oslo")
    freezer.move_to(dt_util.parse_datetime(MONDAY))
    hass.states.async_set("sensor.klokke_steps", "1000")
    hass.states.async_set("sensor.klokke_activity", "passive")
    entry = MockConfigEntry(
        domain=DOMAIN,
        options={
            "steps_sensor": "sensor.klokke_steps",
            "activity_sensor": "sensor.klokke_activity",
        },
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    assert hass.states.get(SKRITT).state == "0"

    hass.states.async_set("sensor.klokke_steps", "1500")
    await hass.async_block_till_done()
    assert hass.states.get(SKRITT).state == "500"
    hass.states.async_set("sensor.klokke_steps", "unavailable")
    await hass.async_block_till_done()
    hass.states.async_set("sensor.klokke_steps", "200")  # klokka startet på nytt
    await hass.async_block_till_done()
    assert hass.states.get(SKRITT).state == "700"

    # Økt på klokka: 25 minutter
    hass.states.async_set("sensor.klokke_activity", "exercise")
    await hass.async_block_till_done()
    freezer.tick(timedelta(minutes=25))
    hass.states.async_set("sensor.klokke_activity", "passive")
    await hass.async_block_till_done()
    assert hass.states.get(AKTIVE).state == "25"

    # For kort økt telles ikke
    hass.states.async_set("sensor.klokke_activity", "exercise")
    await hass.async_block_till_done()
    freezer.tick(timedelta(minutes=2))
    hass.states.async_set("sensor.klokke_activity", "passive")
    await hass.async_block_till_done()
    assert hass.states.get(AKTIVE).state == "25"

    await _next_day(hass, freezer)
    assert hass.states.get(SKRITT).state == "0"
    assert hass.states.get(SKRITT_SNITT).state == "700"


async def _setup_steps(hass: HomeAssistant, value: str, **options: bool) -> MockConfigEntry:
    hass.states.async_set("sensor.klokke_steps", value)
    entry = MockConfigEntry(
        domain=DOMAIN, options={"steps_sensor": "sensor.klokke_steps", **options}
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


async def _steps(hass: HomeAssistant, value: str) -> str:
    hass.states.async_set("sensor.klokke_steps", value)
    await hass.async_block_till_done()
    return hass.states.get(SKRITT).state


async def test_steps_small_drop_is_noise(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """Et lite fall i en løpende teller gir ikke doble skritt."""
    await hass.config.async_set_time_zone("Europe/Oslo")
    freezer.move_to(dt_util.parse_datetime(MONDAY))
    await _setup_steps(hass, "0")
    assert await _steps(hass, "6051") == "6051"
    assert await _steps(hass, "6040") == "6051"
    assert await _steps(hass, "6100") == "6100"
    assert await _steps(hass, "200") == "6300"  # klokka startet på nytt


async def test_steps_daily_counter(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> None:
    """En dagsteller brukes direkte, også når første verdi neste dag er høyere enn i går."""
    await hass.config.async_set_time_zone("Europe/Oslo")
    freezer.move_to(dt_util.parse_datetime(MONDAY))
    entry = await _setup_steps(hass, "1500", steps_daily=True)
    assert hass.states.get(SKRITT).state == "1500"  # skrittene før oppsettet er med
    assert await _steps(hass, "2000") == "2000"
    assert await _steps(hass, "1990") == "1990"
    assert await _steps(hass, "2000") == "2000"

    await _next_day(hass, freezer)
    assert hass.states.get(SKRITT).state == "0"

    # Omstart før klokka har meldt seg: gårsdagens tall telles ikke i dag
    assert await hass.config_entries.async_unload(entry.entry_id)
    hass.states.async_remove("sensor.klokke_steps")
    hass.states.async_set("sensor.klokke_steps", "2000")
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    assert hass.states.get(SKRITT).state == "0"

    assert await _steps(hass, "5000") == "5000"
    assert hass.states.get(SKRITT_SNITT).state == "2000"


async def test_steps_daily_ignores_old_state(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """Ved oppsett telles ikke et tall sensoren fikk i går."""
    await hass.config.async_set_time_zone("Europe/Oslo")
    freezer.move_to(dt_util.parse_datetime(MONDAY))
    hass.states.async_set("sensor.klokke_steps", "3484")
    freezer.tick(timedelta(days=1))
    await _setup_steps(hass, "3484", steps_daily=True)
    assert hass.states.get(SKRITT).state == "0"


async def test_pilates_in_rotation(
    hass: HomeAssistant, setup: MockConfigEntry, freezer: FrozenDateTimeFactory
) -> None:
    """Med pilates på går P inn i rundgangen."""
    assert hass.states.get(PILATES).state == "off"
    await hass.services.async_call("switch", "turn_on", {ATTR_ENTITY_ID: PILATES}, blocking=True)
    plan = hass.states.get(UKEPLAN).attributes
    assert [plan[d][:5] for d in ("mandag", "onsdag", "fredag")] == ["Økt A", "Økt B", "Økt C"]
    await _next_day(hass, freezer, 7)
    plan = hass.states.get(UKEPLAN).attributes
    assert plan["mandag"] == "Økt P – Pilates og kontroll"
    assert (await _items(hass))[0]["uid"] == "pust_bekkenvipp"
    assert hass.states.get(NESTE).state == "okt_p"


async def test_full_descriptions(hass: HomeAssistant, setup: MockConfigEntry) -> None:
    """Standardøvelsene har utfyllende beskrivelse, og den blir ikke lagret som egen tekst."""
    from custom_components.treningslogg.details import DETAILS

    item = (await _items(hass))[0]
    assert "Utgangsstilling:" in item["description"]
    assert "1. Stram magen lett" in item["description"]
    assert "Kjenn det i: Setet og baksiden av lårene." in item["description"]

    # Avhuking i appen sender hele beskrivelsen tilbake. Den egne teksten skal ikke endres.
    await _check(hass, "hofteloft")
    assert setup.runtime_data.program("niva_1_a")[0].how.startswith("Ligg på ryggen")
    assert "Utgangsstilling" not in setup.runtime_data.program("niva_1_a")[0].how

    # Egen øvelse uten standardbeskrivelse får bare sin egen tekst
    await hass.services.async_call(
        "todo",
        "add_item",
        {ATTR_ENTITY_ID: TODO, "item": "Min øvelse – 2 × 5", "description": "Egen tekst."},
        blocking=True,
    )
    assert (await _items(hass))[-1]["description"] == "Egen tekst."
    assert all(
        set(d) >= {"utgang", "steg", "kjenn", "feil", "lettere", "tyngre"} for d in DETAILS.values()
    )
