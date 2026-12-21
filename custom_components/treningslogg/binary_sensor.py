"""Av/på-sensorer: ukemål nådd og daglig sjekk gjort."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from homeassistant.components.binary_sensor import (
    BinarySensorEntity,
    BinarySensorEntityDescription,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from . import TreningsloggConfigEntry
from .data import TreningsloggData
from .entity import TreningsloggEntity

PARALLEL_UPDATES = 0


@dataclass(frozen=True, kw_only=True)
class TreningsloggBinaryDescription(BinarySensorEntityDescription):
    """Beskriver en av/på-sensor."""

    object_id: str
    is_on_fn: Callable[[TreningsloggData], bool]


BINARY_SENSORS: tuple[TreningsloggBinaryDescription, ...] = (
    TreningsloggBinaryDescription(
        key="ukemal_nadd",
        object_id="ukemal_nadd",
        is_on_fn=lambda data: data.weekly_goal_reached,
    ),
    TreningsloggBinaryDescription(
        key="gamal_nadd",
        object_id="gamal_nadd",
        is_on_fn=lambda data: data.walk_goal_reached,
    ),
    TreningsloggBinaryDescription(
        key="sjekk_i_dag",
        object_id="sjekk_gjort_i_dag",
        is_on_fn=lambda data: data.checked_in_today,
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: TreningsloggConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Legg til sensorene."""
    async_add_entities(
        TreningsloggBinarySensor(entry.runtime_data, entry.entry_id, description)
        for description in BINARY_SENSORS
    )


class TreningsloggBinarySensor(TreningsloggEntity, BinarySensorEntity):
    """En av/på-sensor som leser fra loggen."""

    entity_description: TreningsloggBinaryDescription

    def __init__(
        self,
        data: TreningsloggData,
        entry_id: str,
        description: TreningsloggBinaryDescription,
    ) -> None:
        """Opprett sensoren."""
        super().__init__(data, entry_id, description.key, "binary_sensor", description.object_id)
        self.entity_description = description

    @property
    def is_on(self) -> bool:
        """Om betingelsen er oppfylt."""
        return self.entity_description.is_on_fn(self.data)
