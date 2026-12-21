"""Oppsett og innstillinger for Treningslogg i brukergrensesnittet."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from homeassistant.components.sensor import SensorDeviceClass
from homeassistant.config_entries import (
    ConfigEntry,
    ConfigEntryState,
    ConfigFlow,
    ConfigFlowResult,
    OptionsFlowWithReload,
)
from homeassistant.core import callback
from homeassistant.helpers.selector import (
    BooleanSelector,
    EntitySelector,
    EntitySelectorConfig,
    SelectOptionDict,
    SelectSelector,
    SelectSelectorConfig,
    SelectSelectorMode,
    TextSelector,
    TextSelectorConfig,
)

try:  # Home Assistant 2026.10+ bruker probatio i stedet for voluptuous
    import probatio as vol
except ImportError:  # eldre versjoner
    import voluptuous as vol

from .const import (
    CONF_ACTIVITY_SENSOR,
    CONF_PROGRAM_TYPE,
    CONF_START_LEVEL,
    CONF_STEPS_DAILY,
    CONF_STEPS_SENSOR,
    CONF_WEIGHT_SENSOR,
    DOMAIN,
    LEVEL_1,
    LEVELS,
    PLANS,
    PROGRAM_BACK_HIP,
    PROGRAM_TYPES,
    WEEKDAYS,
)

if TYPE_CHECKING:
    from .data import TreningsloggData

CONF_PROGRAM = "program"
CONF_NAME = "navn"
CONF_DOSE = "dose"
CONF_HOW = "beskrivelse"
CONF_EXERCISE = "ovelse"
CONF_EXERCISES = "ovelser"

CONF_DAYS = "dager"

LEVEL_LABELS = {"niva_1": "Nivå 1", "niva_2": "Nivå 2", "niva_3": "Nivå 3"}
PROGRAM_LABELS = {
    plan: (
        "Daglig mobilitet"
        if plan == "mobilitet"
        else f"{LEVEL_LABELS[plan[:6]]} – økt {plan[-1].upper()}"
    )
    for plan in PLANS
}


SENSOR_KEYS = (CONF_WEIGHT_SENSOR, CONF_STEPS_SENSOR, CONF_STEPS_DAILY, CONF_ACTIVITY_SENSOR)


def _sensor_schema(current: dict[str, Any]) -> vol.Schema:
    return vol.Schema(
        {
            vol.Optional(
                CONF_WEIGHT_SENSOR,
                description={"suggested_value": current.get(CONF_WEIGHT_SENSOR)},
            ): EntitySelector(
                EntitySelectorConfig(domain="sensor", device_class=SensorDeviceClass.WEIGHT)
            ),
            vol.Optional(
                CONF_STEPS_SENSOR,
                description={"suggested_value": current.get(CONF_STEPS_SENSOR)},
            ): EntitySelector(EntitySelectorConfig(domain="sensor")),
            vol.Optional(
                CONF_STEPS_DAILY, default=current.get(CONF_STEPS_DAILY, False)
            ): BooleanSelector(),
            vol.Optional(
                CONF_ACTIVITY_SENSOR,
                description={"suggested_value": current.get(CONF_ACTIVITY_SENSOR)},
            ): EntitySelector(EntitySelectorConfig(domain="sensor")),
        }
    )


def _sensor_options(user_input: dict[str, Any]) -> dict[str, Any]:
    return {key: user_input[key] for key in SENSOR_KEYS if user_input.get(key)}


def _program_selector() -> SelectSelector:
    return SelectSelector(
        SelectSelectorConfig(
            options=list(PLANS),
            translation_key="program",
            mode=SelectSelectorMode.LIST,
        )
    )


def _exercise_fields(defaults: dict[str, str] | None = None) -> dict[Any, Any]:
    defaults = defaults or {}
    return {
        vol.Required(CONF_NAME, description={"suggested_value": defaults.get("name")}): (
            TextSelector()
        ),
        vol.Optional(CONF_DOSE, description={"suggested_value": defaults.get("dose")}): (
            TextSelector()
        ),
        vol.Optional(CONF_HOW, description={"suggested_value": defaults.get("how")}): (
            TextSelector(TextSelectorConfig(multiline=True))
        ),
    }


class TreningsloggConfigFlow(ConfigFlow, domain=DOMAIN):
    """Oppsettsflyt for Treningslogg."""

    VERSION = 1

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Første steg: velg startnivå og eventuelt en vektsensor."""
        if user_input is not None:
            return self.async_create_entry(
                title="Treningslogg",
                data={
                    CONF_START_LEVEL: user_input.get(CONF_START_LEVEL, LEVEL_1),
                    CONF_PROGRAM_TYPE: user_input.get(CONF_PROGRAM_TYPE, PROGRAM_BACK_HIP),
                },
                options=_sensor_options(user_input),
            )
        schema = vol.Schema(
            {
                vol.Required(CONF_START_LEVEL, default=LEVEL_1): SelectSelector(
                    SelectSelectorConfig(
                        options=list(LEVELS),
                        translation_key="level",
                        mode=SelectSelectorMode.LIST,
                    )
                ),
                vol.Required(CONF_PROGRAM_TYPE, default=PROGRAM_BACK_HIP): SelectSelector(
                    SelectSelectorConfig(
                        options=list(PROGRAM_TYPES),
                        translation_key="program_type",
                        mode=SelectSelectorMode.LIST,
                    )
                ),
            }
        ).extend(_sensor_schema({}).schema)
        return self.async_show_form(step_id="user", data_schema=schema)

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> TreningsloggOptionsFlow:
        """Innstillinger etter oppsett."""
        return TreningsloggOptionsFlow()


class TreningsloggOptionsFlow(OptionsFlowWithReload):
    """Meny for øvelser og vektsensor."""

    _edit_plan: str
    _edit_key: str

    @property
    def _data(self) -> TreningsloggData:
        return self.config_entry.runtime_data

    def _exercise_choices(self) -> list[SelectOptionDict]:
        return [
            SelectOptionDict(
                value=f"{plan}:{exercise.key}",
                label=f"{PROGRAM_LABELS[plan]}: {exercise.name}",
            )
            for plan in PLANS
            for exercise in self._data.program(plan)
        ]

    async def async_step_init(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Hovedmeny."""
        if self.config_entry.state is not ConfigEntryState.LOADED:
            return self.async_abort(reason="not_loaded")
        return self.async_show_menu(
            step_id="init",
            menu_options=[
                "add_exercise",
                "edit_exercise",
                "remove_exercise",
                "training_days",
                "sensors",
                "reset_exercises",
                "finish",
            ],
        )

    async def async_step_add_exercise(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Legg til en ny øvelse."""
        if user_input is not None:
            self._data.add_exercise(
                user_input[CONF_PROGRAM],
                user_input[CONF_NAME],
                user_input.get(CONF_DOSE, ""),
                user_input.get(CONF_HOW, ""),
            )
            return await self.async_step_init()
        schema = vol.Schema(
            {
                vol.Required(CONF_PROGRAM, default=self._data.plan_key): _program_selector(),
                **_exercise_fields(),
            }
        )
        return self.async_show_form(step_id="add_exercise", data_schema=schema)

    async def async_step_edit_exercise(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Velg øvelsen du vil endre."""
        if user_input is not None:
            self._edit_plan, self._edit_key = user_input[CONF_EXERCISE].split(":", 1)
            return await self.async_step_edit_details()
        schema = vol.Schema(
            {
                vol.Required(CONF_EXERCISE): SelectSelector(
                    SelectSelectorConfig(
                        options=self._exercise_choices(), mode=SelectSelectorMode.DROPDOWN
                    )
                )
            }
        )
        return self.async_show_form(step_id="edit_exercise", data_schema=schema)

    async def async_step_edit_details(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Endre navn, sett og reps og beskrivelse."""
        if user_input is not None:
            self._data.update_exercise(
                self._edit_plan,
                self._edit_key,
                name=user_input[CONF_NAME],
                dose=user_input.get(CONF_DOSE, ""),
                how=user_input.get(CONF_HOW, ""),
            )
            return await self.async_step_init()
        current = next(ex for ex in self._data.program(self._edit_plan) if ex.key == self._edit_key)
        defaults = {"name": current.name, "dose": current.dose, "how": current.how}
        return self.async_show_form(
            step_id="edit_details",
            data_schema=vol.Schema(_exercise_fields(defaults)),
            description_placeholders={"program": PROGRAM_LABELS[self._edit_plan]},
        )

    async def async_step_remove_exercise(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Fjern en eller flere øvelser."""
        if user_input is not None:
            for value in user_input.get(CONF_EXERCISES, []):
                plan, key = value.split(":", 1)
                self._data.remove_exercise(plan, key)
            return await self.async_step_init()
        schema = vol.Schema(
            {
                vol.Optional(CONF_EXERCISES, default=[]): SelectSelector(
                    SelectSelectorConfig(
                        options=self._exercise_choices(),
                        multiple=True,
                        mode=SelectSelectorMode.LIST,
                    )
                )
            }
        )
        return self.async_show_form(step_id="remove_exercise", data_schema=schema)

    async def async_step_reset_exercises(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Sett øvelsene tilbake til standard."""
        if user_input is not None:
            self._data.reset_programs()
            return await self.async_step_init()
        return self.async_show_form(step_id="reset_exercises", data_schema=vol.Schema({}))

    async def async_step_training_days(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Velg hvilke dager du trener. Øktene går på rundgang over dagene."""
        errors: dict[str, str] = {}
        if user_input is not None:
            if user_input.get(CONF_DAYS):
                self._data.set_training_days(user_input[CONF_DAYS])
                return await self.async_step_init()
            errors["base"] = "no_days"
        schema = vol.Schema(
            {
                vol.Required(CONF_DAYS, default=list(self._data.training_days)): SelectSelector(
                    SelectSelectorConfig(
                        options=list(WEEKDAYS),
                        translation_key="weekday",
                        multiple=True,
                        mode=SelectSelectorMode.LIST,
                    )
                )
            }
        )
        return self.async_show_form(step_id="training_days", data_schema=schema, errors=errors)

    async def async_step_sensors(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Velg vektsensor, skrittsensor og aktivitetssensor (f.eks. fra klokka)."""
        if user_input is not None:
            return self.async_create_entry(data=_sensor_options(user_input))
        return self.async_show_form(
            step_id="sensors",
            data_schema=_sensor_schema(dict(self.config_entry.options)),
        )

    async def async_step_finish(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Lukk menyen. Øvelsene er allerede lagret."""
        return self.async_create_entry(data=dict(self.config_entry.options))
