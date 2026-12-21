"""Felter for vekt, daglig sjekk (smerte og stivhet) og ukemål."""

from __future__ import annotations

from homeassistant.components.number import NumberDeviceClass, NumberEntity, NumberMode
from homeassistant.const import EntityCategory, UnitOfMass, UnitOfTime
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from . import TreningsloggConfigEntry
from .const import REGION_BACK, REGION_HIP, REGION_STIFFNESS, WEIGHT_MAX_KG, WEIGHT_MIN_KG
from .data import TreningsloggData
from .entity import TreningsloggEntity

PARALLEL_UPDATES = 0

# (nøkkel, område, object_id)
CHECKINS = (
    ("registrer_ryggsmerte", REGION_BACK, "registrer_ryggsmerte"),
    ("registrer_hoftesmerte", REGION_HIP, "registrer_hoftesmerte"),
    ("registrer_stivhet", REGION_STIFFNESS, "registrer_stivhet"),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: TreningsloggConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Legg til tallfeltene."""
    data = entry.runtime_data
    entities: list[NumberEntity] = [
        VektNumber(data, entry.entry_id, "registrer_vekt", "number", "registrer_vekt"),
        UkemalNumber(data, entry.entry_id, "ukemal", "number", "ukemal"),
        GaturNumber(data, entry.entry_id, "registrer_gatur", "number", "registrer_gatur"),
        VestNumber(data, entry.entry_id, "vektvest", "number", "vektvest"),
        GaamalNumber(data, entry.entry_id, "ukemal_gaing", "number", "ukemal_gaing"),
    ]
    entities.extend(
        CheckinNumber(data, entry.entry_id, key, "number", object_id, region)
        for key, region, object_id in CHECKINS
    )
    async_add_entities(entities)


class VektNumber(TreningsloggEntity, NumberEntity):
    """Skriv inn vekten din. Hver verdi blir logget."""

    _attr_device_class = NumberDeviceClass.WEIGHT
    _attr_native_unit_of_measurement = UnitOfMass.KILOGRAMS
    _attr_native_min_value = WEIGHT_MIN_KG
    _attr_native_max_value = WEIGHT_MAX_KG
    _attr_native_step = 0.1
    _attr_mode = NumberMode.BOX

    @property
    def native_value(self) -> float | None:
        """Siste registrerte vekt."""
        return self.data.latest_weight

    async def async_set_native_value(self, value: float) -> None:
        """Logg vekten."""
        self.data.log_weight(value)


class CheckinNumber(TreningsloggEntity, NumberEntity):
    """Smerte eller stivhet fra 0 (ingenting) til 10 (verst tenkelig)."""

    _attr_native_min_value = 0
    _attr_native_max_value = 10
    _attr_native_step = 1
    _attr_mode = NumberMode.SLIDER

    def __init__(
        self,
        data: TreningsloggData,
        entry_id: str,
        key: str,
        platform: str,
        object_id: str,
        region: str,
    ) -> None:
        """Opprett feltet."""
        super().__init__(data, entry_id, key, platform, object_id)
        self._region = region

    @property
    def native_value(self) -> int | None:
        """Siste registrerte verdi."""
        return self.data.latest_checkin(self._region)

    async def async_set_native_value(self, value: float) -> None:
        """Logg verdien."""
        self.data.log_checkin(self._region, round(value))


class UkemalNumber(TreningsloggEntity, NumberEntity):
    """Hvor mange økter du vil gjøre i uka."""

    _attr_entity_category = EntityCategory.CONFIG
    _attr_native_min_value = 1
    _attr_native_max_value = 7
    _attr_native_step = 1
    _attr_mode = NumberMode.BOX

    @property
    def native_value(self) -> int:
        """Ukemålet."""
        return self.data.weekly_goal

    async def async_set_native_value(self, value: float) -> None:
        """Lagre ukemålet."""
        self.data.set_weekly_goal(round(value))


class GaturNumber(TreningsloggEntity, NumberEntity):
    """Skriv inn hvor mange minutter du gikk. Vestvekten som er satt, lagres med turen."""

    _attr_device_class = NumberDeviceClass.DURATION
    _attr_native_unit_of_measurement = UnitOfTime.MINUTES
    _attr_native_min_value = 1
    _attr_native_max_value = 300
    _attr_native_step = 1
    _attr_mode = NumberMode.BOX

    @property
    def native_value(self) -> int | None:
        """Lengden på siste tur."""
        return self.data.last_walk_info.get("minutter")

    async def async_set_native_value(self, value: float) -> None:
        """Logg turen."""
        self.data.log_walk(value)


class VestNumber(TreningsloggEntity, NumberEntity):
    """Vekten på vektvesten du går med. 0 betyr uten vest."""

    _attr_device_class = NumberDeviceClass.WEIGHT
    _attr_native_unit_of_measurement = UnitOfMass.KILOGRAMS
    _attr_native_min_value = 0
    _attr_native_max_value = 40
    _attr_native_step = 0.5
    _attr_mode = NumberMode.BOX

    @property
    def native_value(self) -> float:
        """Vestvekten."""
        return self.data.vest_kg

    async def async_set_native_value(self, value: float) -> None:
        """Lagre vestvekten."""
        self.data.set_vest_kg(value)


class GaamalNumber(TreningsloggEntity, NumberEntity):
    """Ukemål for gåing i minutter."""

    _attr_entity_category = EntityCategory.CONFIG
    _attr_device_class = NumberDeviceClass.DURATION
    _attr_native_unit_of_measurement = UnitOfTime.MINUTES
    _attr_native_min_value = 10
    _attr_native_max_value = 1000
    _attr_native_step = 10
    _attr_mode = NumberMode.BOX

    @property
    def native_value(self) -> int:
        """Gåmålet."""
        return self.data.walk_goal

    async def async_set_native_value(self, value: float) -> None:
        """Lagre gåmålet."""
        self.data.set_walk_goal(round(value))
