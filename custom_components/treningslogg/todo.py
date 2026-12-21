"""Avkryssingslister for dagens økt og daglig mobilitet.

Hver liste viser øvelsene i dagens program. Du kan huke av, legge til nye øvelser,
endre navn og beskrivelse, flytte og slette. Endringer (unntatt avhuking) lagres
i programmet og gjelder også neste gang samme økt kommer.
"""

from __future__ import annotations

from homeassistant.components.todo import (
    TodoItem,
    TodoItemStatus,
    TodoListEntity,
    TodoListEntityFeature,
)
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from . import TreningsloggConfigEntry
from .const import DOMAIN, LIST_MOBILITY, LIST_SESSION
from .data import TreningsloggData, format_summary, split_summary
from .details import details_text
from .entity import TreningsloggEntity

PARALLEL_UPDATES = 0


async def async_setup_entry(
    hass: HomeAssistant,
    entry: TreningsloggConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Legg til avkryssingslisten."""
    data = entry.runtime_data
    async_add_entities(
        [
            TreningsloggTodo(data, entry.entry_id, "dagens_okt", "dagens_okt", LIST_SESSION),
            TreningsloggTodo(
                data, entry.entry_id, "daglig_mobilitet", "daglig_mobilitet", LIST_MOBILITY
            ),
        ]
    )


def _describe(key: str, how: str) -> str | None:
    """Kort tekst først, deretter den utfyllende beskrivelsen for standardøvelser."""
    parts = [p for p in (how, details_text(key)) if p]
    return "\n\n".join(parts) or None


def _own_text(key: str, description: str) -> str:
    """Den delen av beskrivelsen du selv har skrevet (uten den utfyllende delen)."""
    extra = details_text(key)
    if extra and description.endswith(extra):
        description = description[: -len(extra)]
    return description.strip()


def _rest_day() -> ServiceValidationError:
    return ServiceValidationError(translation_domain=DOMAIN, translation_key="rest_day")


class TreningsloggTodo(TreningsloggEntity, TodoListEntity):
    """En liste med dagens øvelser. Den nullstilles hver natt.

    Dagens økt: når alt er huket av, registreres økta.
    Daglig mobilitet: når alt er huket av, teller dagen med i «dager på rad».
    """

    _attr_supported_features = (
        TodoListEntityFeature.CREATE_TODO_ITEM
        | TodoListEntityFeature.UPDATE_TODO_ITEM
        | TodoListEntityFeature.DELETE_TODO_ITEM
        | TodoListEntityFeature.MOVE_TODO_ITEM
        | TodoListEntityFeature.SET_DESCRIPTION_ON_ITEM
    )

    def __init__(
        self,
        data: TreningsloggData,
        entry_id: str,
        key: str,
        object_id: str,
        list_kind: str,
    ) -> None:
        """Opprett listen."""
        super().__init__(data, entry_id, key, "todo", object_id)
        self._list = list_kind

    def _plan(self) -> str:
        plan = self.data.list_plan(self._list)
        if plan is None:
            raise _rest_day()
        return plan

    @property
    def todo_items(self) -> list[TodoItem]:
        """Øvelsene som gjøremål."""
        done = self.data.list_done(self._list)
        return [
            TodoItem(
                summary=format_summary(exercise.name, exercise.dose),
                uid=exercise.key,
                status=(
                    TodoItemStatus.COMPLETED
                    if exercise.key in done
                    else TodoItemStatus.NEEDS_ACTION
                ),
                description=_describe(exercise.key, exercise.how),
            )
            for exercise in self.data.list_exercises(self._list)
        ]

    async def async_create_todo_item(self, item: TodoItem) -> None:
        """Legg til en ny øvelse i dagens program. «Navn – 3 × 10» deles i navn og dose."""
        name, dose = split_summary(item.summary or "")
        key = self.data.add_exercise(self._plan(), name, dose, item.description or "")
        if item.status == TodoItemStatus.COMPLETED:
            self.data.set_item_done(key, True, self._list)

    async def async_update_todo_item(self, item: TodoItem) -> None:
        """Huk av, eller endre navn og beskrivelse."""
        if item.uid is None:
            raise ServiceValidationError(
                translation_domain=DOMAIN,
                translation_key="unknown_exercise",
                translation_placeholders={"key": "?"},
            )
        plan = self._plan()
        current = next(
            (ex for ex in self.data.list_exercises(self._list) if ex.key == item.uid), None
        )
        if current is None:
            raise ServiceValidationError(
                translation_domain=DOMAIN,
                translation_key="unknown_exercise",
                translation_placeholders={"key": item.uid},
            )
        if item.summary and item.summary != format_summary(current.name, current.dose):
            name, dose = split_summary(item.summary)
            self.data.update_exercise(plan, item.uid, name=name, dose=dose)
        if (item.description or None) != _describe(current.key, current.how):
            self.data.update_exercise(
                plan, item.uid, how=_own_text(current.key, item.description or "")
            )
        done = item.status == TodoItemStatus.COMPLETED
        if done != (item.uid in self.data.list_done(self._list)):
            self.data.set_item_done(item.uid, done, self._list)

    async def async_delete_todo_items(self, uids: list[str]) -> None:
        """Fjern øvelser fra dagens program."""
        plan = self._plan()
        for uid in uids:
            self.data.remove_exercise(plan, uid)

    async def async_move_todo_item(self, uid: str, previous_uid: str | None = None) -> None:
        """Endre rekkefølgen."""
        self.data.move_exercise(self._plan(), uid, previous_uid)
