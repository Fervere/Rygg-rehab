"""Valg av nivå, dagens økt og vurdering av økta."""

from __future__ import annotations

from homeassistant.components.select import SelectEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from . import TreningsloggConfigEntry
from .const import DAY_CHOICES, LEVELS, PROGRAM_TYPES, RATINGS
from .entity import TreningsloggEntity

PARALLEL_UPDATES = 0


async def async_setup_entry(
    hass: HomeAssistant,
    entry: TreningsloggConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Legg til valgene."""
    data = entry.runtime_data
    async_add_entities(
        [
            NivaSelect(data, entry.entry_id, "niva", "select", "niva"),
            ProgramtypeSelect(data, entry.entry_id, "programtype", "select", "programtype"),
            DagensOktSelect(data, entry.entry_id, "dagens_okt_valg", "select", "dagens_okt"),
            VurderingSelect(data, entry.entry_id, "vurdering", "select", "dagens_vurdering"),
        ]
    )


class NivaSelect(TreningsloggEntity, SelectEntity):
    """Nivå 1 (nybegynner), 2 (videre) eller 3 (viderekommen)."""

    _attr_options = list(LEVELS)

    @property
    def current_option(self) -> str:
        """Gjeldende nivå."""
        return self.data.level

    async def async_select_option(self, option: str) -> None:
        """Bytt nivå."""
        self.data.set_level(option)


class ProgramtypeSelect(TreningsloggEntity, SelectEntity):
    """Rygg og hofte (økt A–C) eller komplett (økt A–D med overkropp og kondisjon)."""

    _attr_options = list(PROGRAM_TYPES)

    @property
    def current_option(self) -> str:
        """Gjeldende programtype."""
        return self.data.program_type

    async def async_select_option(self, option: str) -> None:
        """Bytt programtype."""
        self.data.set_program_type(option)


class DagensOktSelect(TreningsloggEntity, SelectEntity):
    """Dagens økt etter ukeplanen. Kan byttes, f.eks. for å ta igjen en økt."""

    _attr_options = list(DAY_CHOICES)

    @property
    def current_option(self) -> str:
        """Dagens valg."""
        return self.data.today_choice

    @property
    def extra_state_attributes(self) -> dict[str, str | None]:
        """Navnet på økta."""
        return {"okt": self.data.today_title}

    async def async_select_option(self, option: str) -> None:
        """Bytt dagens økt."""
        self.data.choose_today(option)


class VurderingSelect(TreningsloggEntity, SelectEntity):
    """Hvordan dagens økt var. Nullstilles hver natt."""

    _attr_options = list(RATINGS)

    @property
    def current_option(self) -> str | None:
        """Dagens vurdering."""
        return self.data.rating

    async def async_select_option(self, option: str) -> None:
        """Lagre vurderingen."""
        self.data.set_rating(option)
