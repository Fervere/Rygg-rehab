"""Sensorer for vekt, smerte og økter (gir grafer og langtidsstatistikk)."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime
from typing import Any

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.const import UnitOfMass, UnitOfTime
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.typing import StateType

from . import TreningsloggConfigEntry
from .const import (
    NEXT_SESSIONS,
    RECOMMENDATIONS,
    REGION_BACK,
    REGION_HIP,
    REGION_STIFFNESS,
)
from .data import TreningsloggData
from .entity import TreningsloggEntity

PARALLEL_UPDATES = 0


@dataclass(frozen=True, kw_only=True)
class TreningsloggSensorDescription(SensorEntityDescription):
    """Beskriver en Treningslogg-sensor."""

    object_id: str
    value_fn: Callable[[TreningsloggData], StateType | datetime]
    attributes_fn: Callable[[TreningsloggData], dict[str, Any]] | None = None


SENSORS: tuple[TreningsloggSensorDescription, ...] = (
    TreningsloggSensorDescription(
        key="vekt",
        object_id="vekt",
        device_class=SensorDeviceClass.WEIGHT,
        native_unit_of_measurement=UnitOfMass.KILOGRAMS,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
        value_fn=lambda data: data.latest_weight,
    ),
    TreningsloggSensorDescription(
        key="vektendring_30d",
        object_id="vektendring_30_dager",
        device_class=SensorDeviceClass.WEIGHT,
        native_unit_of_measurement=UnitOfMass.KILOGRAMS,
        suggested_display_precision=1,
        value_fn=lambda data: data.weight_change(30),
    ),
    TreningsloggSensorDescription(
        key="ryggsmerte",
        object_id="ryggsmerte",
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=0,
        value_fn=lambda data: data.latest_checkin(REGION_BACK),
    ),
    TreningsloggSensorDescription(
        key="hoftesmerte",
        object_id="hoftesmerte",
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=0,
        value_fn=lambda data: data.latest_checkin(REGION_HIP),
    ),
    TreningsloggSensorDescription(
        key="stivhet",
        object_id="stivhet",
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=0,
        value_fn=lambda data: data.latest_checkin(REGION_STIFFNESS),
    ),
    TreningsloggSensorDescription(
        key="smerte_snitt_7d",
        object_id="smerte_snitt_7_dager",
        suggested_display_precision=1,
        value_fn=lambda data: data.pain_average(7),
    ),
    TreningsloggSensorDescription(
        key="okter_denne_uka",
        object_id="okter_denne_uka",
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda data: data.sessions_this_week,
    ),
    TreningsloggSensorDescription(
        key="okter_totalt",
        object_id="okter_totalt",
        value_fn=lambda data: data.sessions_total,
    ),
    TreningsloggSensorDescription(
        key="siste_okt",
        object_id="siste_okt",
        device_class=SensorDeviceClass.TIMESTAMP,
        value_fn=lambda data: data.last_session,
        attributes_fn=lambda data: data.last_session_info,
    ),
    TreningsloggSensorDescription(
        key="neste_okt",
        object_id="neste_okt",
        device_class=SensorDeviceClass.ENUM,
        options=list(NEXT_SESSIONS),
        value_fn=lambda data: data.next_session()[0],
        attributes_fn=lambda data: {"dag": data.next_session()[1]},
    ),
    TreningsloggSensorDescription(
        key="ukeplan",
        object_id="ukeplan",
        value_fn=lambda data: len(data.training_days),
        attributes_fn=lambda data: data.week_plan,
    ),
    TreningsloggSensorDescription(
        key="anbefaling",
        object_id="anbefaling",
        device_class=SensorDeviceClass.ENUM,
        options=list(RECOMMENDATIONS),
        value_fn=lambda data: data.recommendation()[0],
        attributes_fn=lambda data: {"begrunnelse": data.recommendation()[1]},
    ),
    TreningsloggSensorDescription(
        key="gaing_denne_uka",
        object_id="gaing_denne_uka",
        device_class=SensorDeviceClass.DURATION,
        native_unit_of_measurement=UnitOfTime.MINUTES,
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda data: data.walk_minutes_week,
        attributes_fn=lambda data: data.walk_week_info,
    ),
    TreningsloggSensorDescription(
        key="aktive_minutter_uka",
        object_id="aktive_minutter_denne_uka",
        device_class=SensorDeviceClass.DURATION,
        native_unit_of_measurement=UnitOfTime.MINUTES,
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda data: data.active_minutes_week,
    ),
    TreningsloggSensorDescription(
        key="siste_gatur",
        object_id="siste_gatur",
        device_class=SensorDeviceClass.TIMESTAMP,
        value_fn=lambda data: data.last_walk,
        attributes_fn=lambda data: data.last_walk_info,
    ),
    TreningsloggSensorDescription(
        key="skritt_i_dag",
        object_id="skritt_i_dag",
        state_class=SensorStateClass.TOTAL_INCREASING,
        value_fn=lambda data: data.steps_today,
    ),
    TreningsloggSensorDescription(
        key="skritt_snitt_7d",
        object_id="skritt_snitt_7_dager",
        value_fn=lambda data: data.steps_average_7,
    ),
    TreningsloggSensorDescription(
        key="mobilitet_dager_pa_rad",
        object_id="mobilitet_dager_pa_rad",
        native_unit_of_measurement=UnitOfTime.DAYS,
        value_fn=lambda data: data.mobility_streak,
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: TreningsloggConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Legg til sensorene."""
    async_add_entities(
        TreningsloggSensor(entry.runtime_data, entry.entry_id, description)
        for description in SENSORS
    )


class TreningsloggSensor(TreningsloggEntity, SensorEntity):
    """En sensor som leser fra loggen."""

    entity_description: TreningsloggSensorDescription

    def __init__(
        self,
        data: TreningsloggData,
        entry_id: str,
        description: TreningsloggSensorDescription,
    ) -> None:
        """Opprett sensoren."""
        super().__init__(data, entry_id, description.key, "sensor", description.object_id)
        self.entity_description = description

    @property
    def native_value(self) -> StateType | datetime:
        """Verdien fra loggen."""
        return self.entity_description.value_fn(self.data)

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        """Vurdering og notat for siste økt."""
        if self.entity_description.attributes_fn is None:
            return None
        return self.entity_description.attributes_fn(self.data)
