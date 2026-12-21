"""Lagring og logikk for Treningslogg."""

from __future__ import annotations

from bisect import insort
from datetime import date, datetime, timedelta
import logging
from typing import Any

from homeassistant.const import (
    ATTR_UNIT_OF_MEASUREMENT,
    STATE_UNAVAILABLE,
    STATE_UNKNOWN,
    UnitOfMass,
)
from homeassistant.core import (
    CALLBACK_TYPE,
    Event,
    EventStateChangedData,
    HomeAssistant,
    State,
    callback,
)
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from homeassistant.helpers.dispatcher import async_dispatcher_send
from homeassistant.helpers.event import (
    async_track_state_change_event,
    async_track_time_change,
)
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util, slugify
from homeassistant.util.unit_conversion import MassConverter

from .const import (
    CHOICE_REST,
    DAY_CHOICES,
    DEFAULT_TRAINING_DAYS,
    DEFAULT_WALK_GOAL_MIN,
    DEFAULT_WEEKLY_GOAL,
    DOMAIN,
    EXERCISES,
    LEVEL_TITLES,
    LEVELS,
    LIST_MOBILITY,
    LIST_SESSION,
    LISTS,
    PAIN_REGIONS,
    PLAN_MOBILITY,
    PLANS,
    PROGRAM_BACK_HIP,
    PROGRAM_TYPES,
    PROGRAM_VARIANTS,
    RATINGS,
    REC_CONTINUE,
    REC_EASE_OFF,
    REC_NEXT_LEVEL,
    REC_PROGRESS,
    REC_SEE_PHYSIO,
    REC_STEP_DOWN,
    REGION_STIFFNESS,
    REGIONS,
    SESSION_TITLES,
    SIGNAL_UPDATED,
    STORAGE_VERSION,
    VARIANT_P,
    VARIANTS,
    VEST_MAX_SHARE,
    VEST_START_SHARE,
    WALK_CHECKS_MOBILITY_MIN,
    WATCH_EXERCISE_STATES,
    WATCH_MIN_EXERCISE_MIN,
    WEEKDAY_NAMES,
    WEEKDAYS,
    WEIGHT_MAX_KG,
    WEIGHT_MIN_KG,
    Exercise,
    plan_key,
)
from .details import details_for, video_url

_LOGGER = logging.getLogger(__name__)

# Loggene panelet kan rette i: navn → attributt, lovlige felt, standardverdier
LOG_KINDS = {
    "session": "sessions",
    "walk": "walks",
    "checkin": "checkins",
    "weight": "weights",
    "activity": "activities",
}
LOG_FIELDS = {
    "session": {"level", "variant", "rating", "note"},
    "walk": {"minutes", "vest_kg"},
    "checkin": {"region", "value"},
    "weight": {"kg"},
    "activity": {"minutes"},
}
LOG_DEFAULTS: dict[str, dict[str, Any]] = {
    "session": {"level": None, "variant": None, "rating": None, "note": ""},
    "walk": {"minutes": None, "vest_kg": 0.0},
    "checkin": {"region": None, "value": None},
    "weight": {"kg": None},
    "activity": {"minutes": None, "source": "manuell"},
}
LOG_REQUIRED = {
    "session": ("level",),
    "walk": ("minutes",),
    "checkin": ("region", "value"),
    "weight": ("kg",),
    "activity": ("minutes",),
}

SAVE_DELAY = 2
MAX_LOG_ENTRIES = 3000

# Faller en løpende skritteller mindre enn dette, er det støy og ikke en ny start.
STEPS_NOISE_SHARE = 0.1

# Grenser for anbefalingen. Bygger på smerteovervåkingsmodellen: litt smerte
# under og etter trening er greit så lenge den gir seg til neste dag og ikke
# øker over tid.
PAIN_EASE_OFF = 5  # dagens smerte i rygg/hofte som tilsier en lettere dag
STIFFNESS_EASE_OFF = 7
PAIN_SEE_PHYSIO_AVG = 6  # snitt siste 7 dager
PAIN_WORSENING_DELTA = 1.5  # økning i snitt sammenlignet med 2–4 uker siden
PAIN_LOW = 3  # snitt som regnes som rolig nok til å gå videre
NEXT_LEVEL_MIN_SESSIONS = 6
NEXT_LEVEL_MIN_DAYS = {"niva_1": 14, "niva_2": 28}


def _parse(value: str) -> datetime:
    """Les et lagret tidspunkt."""
    parsed = dt_util.parse_datetime(value)
    if parsed is None:
        raise ValueError(f"Ugyldig tidspunkt: {value}")
    return parsed


def _default_programs() -> dict[str, list[dict[str, str]]]:
    return {
        plan: [{"key": ex.key, "name": ex.name, "dose": ex.dose, "how": ex.how} for ex in exercises]
        for plan, exercises in EXERCISES.items()
    }


def _monday(day: date) -> date:
    return day - timedelta(days=day.weekday())


def _mean(values: list[float]) -> float | None:
    return round(sum(values) / len(values), 1) if values else None


def split_summary(summary: str) -> tuple[str, str]:
    """Del «Navn – 3 × 10» i navn og dose."""
    for separator in (" – ", " — ", " - "):
        if separator in summary:
            name, dose = summary.split(separator, 1)
            return name.strip(), dose.strip()
    return summary.strip(), ""


def format_summary(name: str, dose: str) -> str:
    """Sett sammen navn og dose til teksten i listen."""
    return f"{name} – {dose}" if dose else name


class TreningsloggData:
    """Holder all logg og tilstand for én Treningslogg."""

    def __init__(self, hass: HomeAssistant, entry_id: str) -> None:
        """Opprett lageret."""
        self.hass = hass
        self._store: Store[dict[str, Any]] = Store(hass, STORAGE_VERSION, f"{DOMAIN}.{entry_id}")
        self._listeners: list[CALLBACK_TYPE] = []
        self.level: str = LEVELS[0]
        self.training_days: list[str] = list(DEFAULT_TRAINING_DAYS)
        self.program_type: str = PROGRAM_BACK_HIP
        self.pilates: bool = False
        self.vest_kg: float = 0.0
        self.walk_goal: int = DEFAULT_WALK_GOAL_MIN
        self.walks: list[dict[str, Any]] = []
        self.activities: list[dict[str, Any]] = []
        self.steps_days: dict[str, int] = {}
        self._steps_last: float | None = None
        self._steps_day: str | None = None  # dagen siste verdi kom
        self._steps_daily: bool = False
        self._exercise_start: str | None = None
        # Mandagen rotasjonen av øktene regnes fra
        self.plan_start: str = _monday(dt_util.now().date()).isoformat()
        self.weekly_goal: int = DEFAULT_WEEKLY_GOAL
        self.sessions: list[dict[str, Any]] = []
        self.weights: list[dict[str, Any]] = []
        self.checkins: list[dict[str, Any]] = []
        self.mobility_days: list[str] = []
        self.programs: dict[str, list[dict[str, str]]] = _default_programs()
        self._today: dict[str, Any] = {}

    # ------------------------------------------------------------------
    # Oppstart, lagring og lyttere
    # ------------------------------------------------------------------

    async def async_load(
        self, start_level: str = LEVELS[0], program_type: str = PROGRAM_BACK_HIP
    ) -> None:
        """Hent lagrede data. Uten lagrede data starter du på `start_level`."""
        stored = await self._store.async_load()
        if not stored:
            if start_level in LEVELS:
                self.level = start_level
            if program_type in PROGRAM_TYPES:
                self.program_type = program_type
        if stored:
            self.pilates = bool(stored.get("pilates", False))
            self.vest_kg = float(stored.get("vest_kg", 0.0))
            self.walk_goal = int(stored.get("walk_goal", DEFAULT_WALK_GOAL_MIN))
            self.walks = list(stored.get("walks", []))
            self.activities = list(stored.get("activities", []))
            self.steps_days = dict(stored.get("steps_days", {}))
            self._steps_last = stored.get("steps_last")
            self._steps_day = stored.get("steps_day")
            self._exercise_start = stored.get("exercise_start")
            if stored.get("program_type") in PROGRAM_TYPES:
                self.program_type = stored["program_type"]
            if isinstance(stored.get("plan_start"), str):
                self.plan_start = stored["plan_start"]
            if stored.get("level") in LEVELS:
                self.level = stored["level"]
            days = stored.get("training_days")
            if isinstance(days, list) and all(d in WEEKDAYS for d in days):
                self.training_days = list(days)
            if isinstance(stored.get("weekly_goal"), int):
                self.weekly_goal = stored["weekly_goal"]
            self.sessions = list(stored.get("sessions", []))
            self.weights = list(stored.get("weights", []))
            self.checkins = list(stored.get("checkins", []))
            self.mobility_days = list(stored.get("mobility_days", []))
            self._today = dict(stored.get("today", {}))
            programs = stored.get("programs")
            if isinstance(programs, dict):
                for plan in PLANS:
                    if isinstance(programs.get(plan), list):
                        self.programs[plan] = [dict(ex) for ex in programs[plan]]
        self._ensure_today()
        self._store.async_delay_save(self._data_to_save, SAVE_DELAY)

    @staticmethod
    async def async_remove_storage(hass: HomeAssistant, entry_id: str) -> None:
        """Slett lagrede data når integrasjonen fjernes."""
        await Store(hass, STORAGE_VERSION, f"{DOMAIN}.{entry_id}").async_remove()

    async def async_save_now(self) -> None:
        """Lagre med en gang."""
        await self._store.async_save(self._data_to_save())

    @callback
    def _data_to_save(self) -> dict[str, Any]:
        return {
            "level": self.level,
            "training_days": self.training_days,
            "program_type": self.program_type,
            "pilates": self.pilates,
            "vest_kg": self.vest_kg,
            "walk_goal": self.walk_goal,
            "walks": self.walks[-MAX_LOG_ENTRIES:],
            "activities": self.activities[-MAX_LOG_ENTRIES:],
            "steps_days": dict(sorted(self.steps_days.items())[-120:]),
            "steps_last": self._steps_last,
            "steps_day": self._steps_day,
            "exercise_start": self._exercise_start,
            "plan_start": self.plan_start,
            "weekly_goal": self.weekly_goal,
            "sessions": self.sessions[-MAX_LOG_ENTRIES:],
            "weights": self.weights[-MAX_LOG_ENTRIES:],
            "checkins": self.checkins[-MAX_LOG_ENTRIES:],
            "mobility_days": self.mobility_days[-MAX_LOG_ENTRIES:],
            "today": self._today,
            "programs": self.programs,
        }

    @callback
    def async_add_listener(self, update_callback: CALLBACK_TYPE) -> CALLBACK_TYPE:
        """Registrer en lytter som kalles ved endringer."""
        self._listeners.append(update_callback)

        @callback
        def _remove() -> None:
            self._listeners.remove(update_callback)

        return _remove

    @callback
    def _changed(self) -> None:
        self._store.async_delay_save(self._data_to_save, SAVE_DELAY)
        for update_callback in list(self._listeners):
            update_callback()
        async_dispatcher_send(self.hass, SIGNAL_UPDATED)

    @callback
    def async_start(
        self,
        weight_sensor: str | None,
        steps_sensor: str | None = None,
        activity_sensor: str | None = None,
        *,
        steps_daily: bool = False,
    ) -> CALLBACK_TYPE:
        """Start nattlig nullstilling og lytting på valgte sensorer."""
        self._steps_daily = steps_daily
        unsubs: list[CALLBACK_TYPE] = [
            async_track_time_change(self.hass, self._async_midnight, hour=0, minute=0, second=5)
        ]
        for entity_id, handler in (
            (weight_sensor, self._handle_weight_state),
            (steps_sensor, self._handle_steps_state),
        ):
            if not entity_id:
                continue
            unsubs.append(
                async_track_state_change_event(
                    self.hass, [entity_id], self._make_state_listener(handler)
                )
            )
            if (state := self.hass.states.get(entity_id)) is not None:
                handler(state)
        if activity_sensor:
            unsubs.append(
                async_track_state_change_event(
                    self.hass, [activity_sensor], self._async_activity_event
                )
            )

        @callback
        def _stop() -> None:
            for unsub in unsubs:
                unsub()

        return _stop

    def _make_state_listener(self, handler: Any) -> Any:
        @callback
        def _listener(event: Event[EventStateChangedData]) -> None:
            if (state := event.data["new_state"]) is not None:
                handler(state)

        return _listener

    @callback
    def _async_midnight(self, _now: datetime) -> None:
        self._ensure_today()
        self._changed()

    @callback
    def _handle_weight_state(self, state: State) -> None:
        if state.state in (STATE_UNAVAILABLE, STATE_UNKNOWN):
            return
        try:
            value = float(state.state)
        except ValueError:
            return
        unit = state.attributes.get(ATTR_UNIT_OF_MEASUREMENT)
        if unit and unit != UnitOfMass.KILOGRAMS:
            try:
                value = MassConverter.convert(value, unit, UnitOfMass.KILOGRAMS)
            except (HomeAssistantError, ValueError):
                _LOGGER.warning(
                    "Ukjent vektenhet %s på %s, verdien blir ikke logget",
                    unit,
                    state.entity_id,
                )
                return
        if not WEIGHT_MIN_KG <= value <= WEIGHT_MAX_KG:
            return
        value = round(value, 2)
        # Samme verdi som sist (f.eks. etter omstart) logges ikke på nytt.
        if self.weights and self.weights[-1]["kg"] == value:
            return
        self.log_weight(value, source="sensor")

    @callback
    def _handle_steps_state(self, state: State) -> None:
        """Tell skritt i dag, fra en dagsteller eller en teller som bare øker."""
        if state.state in (STATE_UNAVAILABLE, STATE_UNKNOWN):
            return
        try:
            value = float(state.state)
        except ValueError:
            return
        today = dt_util.now().date()
        if self._steps_daily:
            self._set_daily_steps(value, state, today)
            return
        last = self._steps_last
        if last is not None and last * (1 - STEPS_NOISE_SHARE) <= value < last:
            # Et lite fall er støy. Behold den høyeste verdien, så skrittene
            # opp til den ikke telles to ganger.
            return
        self._steps_last, self._steps_day = value, today.isoformat()
        if last is None:
            self._store.async_delay_save(self._data_to_save, SAVE_DELAY)
            return
        delta = value - last
        if delta < 0:  # telleren er nullstilt (ny dag eller omstart av klokka)
            delta = value
        if delta <= 0 or delta > 60000:
            return
        key = today.isoformat()
        self.steps_days[key] = self.steps_days.get(key, 0) + int(delta)
        self._changed()

    @callback
    def _set_daily_steps(self, value: float, state: State, today: date) -> None:
        """Bruk verdien direkte: sensoren viser selv skritt i dag."""
        key = today.isoformat()
        # Etter midnatt eller en omstart kan sensoren fortsatt vise gårsdagens tall.
        if dt_util.as_local(state.last_updated).date() < today or (
            value == self._steps_last and self._steps_day != key
        ):
            return
        if value < 0:
            return
        self._steps_last, self._steps_day = value, key
        self.steps_days[key] = int(value)
        self._changed()

    @callback
    def _async_activity_event(self, event: Event[EventStateChangedData]) -> None:
        """Registrer økter som startes på klokka som aktive minutter."""
        old, new = event.data["old_state"], event.data["new_state"]
        was = old is not None and old.state.lower() in WATCH_EXERCISE_STATES
        now_ex = new is not None and new.state.lower() in WATCH_EXERCISE_STATES
        if now_ex and not was:
            self._exercise_start = dt_util.utcnow().isoformat()
            self._store.async_delay_save(self._data_to_save, SAVE_DELAY)
        elif was and not now_ex and self._exercise_start:
            start = _parse(self._exercise_start)
            self._exercise_start = None
            minutes = round((dt_util.utcnow() - start).total_seconds() / 60)
            if minutes >= WATCH_MIN_EXERCISE_MIN:
                self.activities.append(
                    {"time": start.isoformat(), "minutes": minutes, "source": "klokke"}
                )
            self._changed()

    # ------------------------------------------------------------------
    # Dagen og listene
    # ------------------------------------------------------------------

    def _ensure_today(self) -> bool:
        """Start en ny dag hvis datoen har endret seg."""
        today = dt_util.now().date().isoformat()
        if self._today.get("date") == today and self._today.get("level") in LEVELS:
            return False
        self._today = self._new_day(today)
        self._store.async_delay_save(self._data_to_save, SAVE_DELAY)
        return True

    def _new_day(self, day: str, mobility_done: list[str] | None = None) -> dict[str, Any]:
        return {
            "date": day,
            "level": self.level,
            "variant": self.variant_for_date(date.fromisoformat(day)),
            "done": [],
            "mobility_done": mobility_done or [],
            "session_time": None,
            "rating": None,
            "note": "",
        }

    @property
    def active_variants(self) -> list[str]:
        """Øktene i rundgangen: A–C eller A–D, pluss pilates hvis den er slått på."""
        variants = list(PROGRAM_VARIANTS[self.program_type])
        if self.pilates:
            variants.append(VARIANT_P)
        return variants

    def variant_for_date(self, day: date) -> str | None:
        """Hvilken økt en dag har i planen (None = hviledag).

        Øktene går på rundgang over treningsdagene og fortsetter fra uke til uke,
        så alle øktene kommer med selv om det er færre dager enn økter.
        """
        days = [d for d in WEEKDAYS if d in self.training_days]
        code = WEEKDAYS[day.weekday()]
        if code not in days:
            return None
        variants = self.active_variants
        weeks = (_monday(day) - date.fromisoformat(self.plan_start)).days // 7
        return variants[(weeks * len(days) + days.index(code)) % len(variants)]

    @property
    def week_plan(self) -> dict[str, str]:
        """Planen for denne uka, f.eks. {"mandag": "Økt A – Sete og rygg", ...}."""
        monday = _monday(dt_util.now().date())
        plan = {}
        for offset, name in enumerate(WEEKDAY_NAMES):
            variant = self.variant_for_date(monday + timedelta(days=offset))
            plan[name] = (
                f"Økt {variant} – {SESSION_TITLES[self.level][variant]}"
                if variant
                else "Hvile – mobilitet og gåtur"
            )
        return plan

    @callback
    def _restart_rotation(self) -> None:
        """Start rundgangen på nytt fra denne uka, og oppdater dagens økt."""
        self.plan_start = _monday(dt_util.now().date()).isoformat()
        if not self.logged_today:
            self._today["variant"] = self.variant_for_date(dt_util.now().date())
            self._today["done"] = []

    @property
    def today_variant(self) -> str | None:
        """Dagens økt (A, B, C) eller None på en hviledag."""
        self._ensure_today()
        return self._today.get("variant")

    @property
    def today_choice(self) -> str:
        """Dagens økt som valg: «hvile», «a», «b» eller «c»."""
        variant = self.today_variant
        return variant.lower() if variant else CHOICE_REST

    @property
    def today_title(self) -> str | None:
        """Navnet på dagens økt."""
        variant = self.today_variant
        if variant is None:
            return None
        return f"Økt {variant} – {SESSION_TITLES[self._today['level']][variant]}"

    @property
    def plan_key(self) -> str | None:
        """Hvilket program dagens økt følger (None på en hviledag)."""
        variant = self.today_variant
        return plan_key(self._today["level"], variant) if variant else None

    def list_plan(self, list_kind: str) -> str | None:
        """Programmet en liste viser i dag."""
        return PLAN_MOBILITY if list_kind == LIST_MOBILITY else self.plan_key

    def _done_field(self, list_kind: str) -> str:
        return "mobility_done" if list_kind == LIST_MOBILITY else "done"

    def program(self, plan: str) -> tuple[Exercise, ...]:
        """Øvelsene i et program."""
        return tuple(
            Exercise(ex["key"], ex["name"], ex.get("dose", ""), ex.get("how", ""))
            for ex in self.programs[plan]
        )

    def list_exercises(self, list_kind: str) -> tuple[Exercise, ...]:
        """Øvelsene i en av dagens lister (tom på hviledager)."""
        plan = self.list_plan(list_kind)
        return self.program(plan) if plan else ()

    def list_done(self, list_kind: str) -> set[str]:
        """Øvelser som er huket av i dag i en liste."""
        self._ensure_today()
        return set(self._today.get(self._done_field(list_kind), []))

    @property
    def exercises(self) -> tuple[Exercise, ...]:
        """Øvelsene i dagens økt."""
        return self.list_exercises(LIST_SESSION)

    @property
    def done_keys(self) -> set[str]:
        """Øvelser som er huket av i dagens økt."""
        return self.list_done(LIST_SESSION)

    @property
    def logged_today(self) -> bool:
        """Om dagens økt er registrert."""
        self._ensure_today()
        return self._today.get("session_time") is not None

    def next_session(self) -> tuple[str | None, str | None]:
        """Neste planlagte økt: (f.eks. «okt_b», «onsdag»)."""
        today = dt_util.now().date()
        if self.today_variant and not self.logged_today:
            return f"okt_{self.today_variant.lower()}", "i dag"
        for offset in range(1, 8):
            day = today + timedelta(days=offset)
            if variant := self.variant_for_date(day):
                label = "i morgen" if offset == 1 else WEEKDAY_NAMES[day.weekday()]
                return f"okt_{variant.lower()}", label
        return None, None

    @callback
    def set_item_done(self, key: str, done: bool, list_kind: str = LIST_SESSION) -> None:
        """Huk av eller fjern avhuking på en øvelse."""
        if list_kind not in LISTS:
            raise ValueError(list_kind)
        keys = [exercise.key for exercise in self.list_exercises(list_kind)]
        if key not in keys:
            raise ServiceValidationError(
                translation_domain=DOMAIN,
                translation_key="unknown_exercise",
                translation_placeholders={"key": key},
            )
        field = self._done_field(list_kind)
        done_set = set(self._today.get(field, [])) & set(keys)
        if done:
            done_set.add(key)
        else:
            done_set.discard(key)
        self._today[field] = [k for k in keys if k in done_set]
        all_done = len(done_set) == len(keys)
        if list_kind == LIST_SESSION:
            if all_done and not self.logged_today:
                self._log_session()
        else:
            self._set_mobility_day(all_done)
        self._changed()

    def _set_mobility_day(self, done: bool) -> None:
        today = self._today["date"]
        if done and today not in self.mobility_days:
            self.mobility_days.append(today)
        elif not done and today in self.mobility_days:
            self.mobility_days.remove(today)

    @callback
    def choose_today(self, choice: str) -> None:
        """Velg en annen økt i dag, f.eks. for å ta igjen en økt du gikk glipp av."""
        if choice != CHOICE_REST and choice.upper() not in VARIANTS:
            raise ServiceValidationError(
                translation_domain=DOMAIN,
                translation_key="unknown_session",
                translation_placeholders={"session": choice},
            )
        if self.logged_today:
            raise ServiceValidationError(
                translation_domain=DOMAIN, translation_key="already_logged"
            )
        self._today["variant"] = None if choice == CHOICE_REST else choice.upper()
        self._today["done"] = []
        self._changed()

    @callback
    def complete_session(self) -> None:
        """Registrer dagens økt og huk av alle øvelser."""
        if self.logged_today:
            raise ServiceValidationError(
                translation_domain=DOMAIN, translation_key="already_logged"
            )
        if self.today_variant is None:
            raise ServiceValidationError(translation_domain=DOMAIN, translation_key="rest_day")
        self._today["done"] = [exercise.key for exercise in self.exercises]
        self._log_session()
        self._changed()

    @callback
    def reset_today(self) -> None:
        """Fjern avhuking i dagens økt, og angre en registrert økt."""
        self._ensure_today()
        session_time = self._today.get("session_time")
        if session_time is not None:
            self.sessions = [s for s in self.sessions if s["time"] != session_time]
        self._today.update(done=[], session_time=None, rating=None, note="")
        if self._today["level"] != self.level:
            self._today["level"] = self.level
        self._changed()

    def _log_session(self) -> None:
        now = dt_util.utcnow().isoformat()
        self.sessions.append(
            {
                "time": now,
                "level": self._today["level"],
                "variant": self._today["variant"],
                "rating": self._today.get("rating"),
                "note": self._today.get("note", ""),
            }
        )
        self._today["session_time"] = now

    @callback
    def set_level(self, level: str) -> None:
        """Bytt nivå. Dagens liste byttes hvis økta ikke er registrert ennå."""
        if level not in LEVELS:
            raise ServiceValidationError(
                translation_domain=DOMAIN,
                translation_key="unknown_level",
                translation_placeholders={"level": level},
            )
        if level == self.level:
            return
        self.level = level
        if not self.logged_today:
            self._today["level"] = level
            self._today["done"] = []
        self._changed()

    @callback
    def set_training_days(self, days: list[str]) -> None:
        """Velg treningsdager. Ukemålet settes til antall dager."""
        days = [d for d in WEEKDAYS if d in days]
        if not days:
            raise ServiceValidationError(
                translation_domain=DOMAIN, translation_key="no_training_days"
            )
        self.training_days = days
        self.weekly_goal = len(days)
        self._restart_rotation()
        self._changed()

    @callback
    def set_program_type(self, program_type: str) -> None:
        """Bytt mellom rygg og hofte (A–C) og komplett (A–D)."""
        if program_type not in PROGRAM_TYPES:
            raise ServiceValidationError(
                translation_domain=DOMAIN,
                translation_key="unknown_program_type",
                translation_placeholders={"program_type": program_type},
            )
        if program_type == self.program_type:
            return
        self.program_type = program_type
        self._restart_rotation()
        self._changed()

    @callback
    def set_pilates(self, enabled: bool) -> None:
        """Ta med eller fjern pilates-økta i rundgangen."""
        if enabled == self.pilates:
            return
        self.pilates = enabled
        self._restart_rotation()
        self._changed()

    @callback
    def set_weekly_goal(self, goal: int) -> None:
        """Sett ukemålet for antall økter."""
        self.weekly_goal = max(1, min(7, int(goal)))
        self._changed()

    # ------------------------------------------------------------------
    # Vurdering av økta
    # ------------------------------------------------------------------

    @property
    def rating(self) -> str | None:
        """Dagens vurdering av økta."""
        self._ensure_today()
        return self._today.get("rating")

    @property
    def note(self) -> str:
        """Dagens notat om økta."""
        self._ensure_today()
        return self._today.get("note", "")

    @callback
    def set_rating(self, rating: str) -> None:
        """Sett hvordan dagens økt var."""
        if rating not in RATINGS:
            raise ServiceValidationError(
                translation_domain=DOMAIN,
                translation_key="unknown_rating",
                translation_placeholders={"rating": rating},
            )
        self._ensure_today()
        self._today["rating"] = rating
        self._update_today_session("rating", rating)
        self._changed()

    @callback
    def set_note(self, note: str) -> None:
        """Skriv et notat om dagens økt."""
        self._ensure_today()
        self._today["note"] = note.strip()
        self._update_today_session("note", self._today["note"])
        self._changed()

    def _update_today_session(self, field: str, value: Any) -> None:
        session_time = self._today.get("session_time")
        if session_time is None:
            return
        for session in reversed(self.sessions):
            if session["time"] == session_time:
                session[field] = value
                return

    @property
    def last_session_info(self) -> dict[str, Any]:
        """Vurdering og notat fra siste økt."""
        if not self.sessions:
            return {}
        last = self.sessions[-1]
        return {"vurdering": last.get("rating"), "notat": last.get("note", "")}

    # ------------------------------------------------------------------
    # Øvelser
    # ------------------------------------------------------------------

    def _check_plan(self, plan: str) -> list[dict[str, str]]:
        if plan not in PLANS:
            raise ServiceValidationError(
                translation_domain=DOMAIN,
                translation_key="unknown_program",
                translation_placeholders={"program": plan},
            )
        return self.programs[plan]

    def _find(self, plan: str, key: str) -> dict[str, str]:
        for exercise in self._check_plan(plan):
            if exercise["key"] == key:
                return exercise
        raise ServiceValidationError(
            translation_domain=DOMAIN,
            translation_key="unknown_exercise",
            translation_placeholders={"key": key},
        )

    @callback
    def add_exercise(self, plan: str, name: str, dose: str = "", how: str = "") -> str:
        """Legg til en øvelse sist i et program. Gir tilbake nøkkelen."""
        program = self._check_plan(plan)
        name = name.strip()
        if not name:
            raise ServiceValidationError(translation_domain=DOMAIN, translation_key="missing_name")
        base = slugify(name) or "ovelse"
        existing = {exercise["key"] for exercise in program}
        key, number = base, 2
        while key in existing:
            key, number = f"{base}_{number}", number + 1
        program.append({"key": key, "name": name, "dose": dose.strip(), "how": how.strip()})
        self._changed()
        return key

    @callback
    def update_exercise(
        self,
        plan: str,
        key: str,
        *,
        name: str | None = None,
        dose: str | None = None,
        how: str | None = None,
    ) -> None:
        """Endre navn, dose eller beskrivelse på en øvelse."""
        exercise = self._find(plan, key)
        if name is not None and name.strip():
            exercise["name"] = name.strip()
        if dose is not None:
            exercise["dose"] = dose.strip()
        if how is not None:
            exercise["how"] = how.strip()
        self._changed()

    @callback
    def remove_exercise(self, plan: str, key: str) -> None:
        """Fjern en øvelse fra et program."""
        self._find(plan, key)
        self.programs[plan] = [ex for ex in self.programs[plan] if ex["key"] != key]
        for list_kind in LISTS:
            if plan is not None and self.list_plan(list_kind) == plan:
                field = self._done_field(list_kind)
                self._today[field] = [k for k in self._today.get(field, []) if k != key]
        self._changed()

    @callback
    def move_exercise(self, plan: str, key: str, previous_key: str | None) -> None:
        """Flytt en øvelse til rett etter `previous_key` (eller først)."""
        exercise = self._find(plan, key)
        program = [ex for ex in self.programs[plan] if ex["key"] != key]
        index = 0
        if previous_key is not None:
            index = next(
                (i + 1 for i, ex in enumerate(program) if ex["key"] == previous_key),
                len(program),
            )
        program.insert(index, exercise)
        self.programs[plan] = program
        self._changed()

    @callback
    def reset_programs(self) -> None:
        """Sett alle programmene tilbake til standardøvelsene."""
        self.programs = _default_programs()
        for list_kind in LISTS:
            valid = {exercise.key for exercise in self.list_exercises(list_kind)}
            field = self._done_field(list_kind)
            self._today[field] = [k for k in self._today.get(field, []) if k in valid]
        self._changed()

    # ------------------------------------------------------------------
    # Vekt, smerte og stivhet
    # ------------------------------------------------------------------

    @callback
    def log_weight(self, kg: float, source: str = "manuell") -> None:
        """Logg en vekt i kilo."""
        self.weights.append(
            {"time": dt_util.utcnow().isoformat(), "kg": round(kg, 2), "source": source}
        )
        self._changed()

    @callback
    def log_checkin(self, region: str, value: int) -> None:
        """Logg smerte i rygg/hofte eller stivhet, 0–10."""
        if region not in REGIONS:
            raise ValueError(region)
        self.checkins.append(
            {"time": dt_util.utcnow().isoformat(), "region": region, "value": int(value)}
        )
        self._changed()

    def latest_checkin(self, region: str) -> int | None:
        """Siste verdi for et område."""
        for entry in reversed(self.checkins):
            if entry["region"] == region:
                return entry["value"]
        return None

    def _checkin_values(
        self, regions: list[str], newer_than_days: float, older_than_days: float = 0
    ) -> list[int]:
        now = dt_util.utcnow()
        start = now - timedelta(days=newer_than_days)
        end = now - timedelta(days=older_than_days)
        return [
            entry["value"]
            for entry in self.checkins
            if entry["region"] in regions and start <= _parse(entry["time"]) <= end
        ]

    def pain_average(self, days: int = 7) -> float | None:
        """Snitt av smerte i rygg og hofte siste `days` dager."""
        return _mean(self._checkin_values(PAIN_REGIONS, days))

    @property
    def checked_in_today(self) -> bool:
        """Om du har registrert smerte eller stivhet i dag."""
        today = dt_util.now().date()
        return any(
            dt_util.as_local(_parse(entry["time"])).date() == today for entry in self.checkins
        )

    @property
    def latest_weight(self) -> float | None:
        """Siste registrerte vekt."""
        return self.weights[-1]["kg"] if self.weights else None

    def weight_change(self, days: int = 30) -> float | None:
        """Endring fra vekten for `days` dager siden til siste vekt."""
        if len(self.weights) < 2:
            return None
        cutoff = dt_util.utcnow() - timedelta(days=days)
        baseline = self.weights[0]
        for entry in self.weights:
            if _parse(entry["time"]) <= cutoff:
                baseline = entry
            else:
                break
        return round(self.weights[-1]["kg"] - baseline["kg"], 1)

    # ------------------------------------------------------------------
    # Gåing og vektvest
    # ------------------------------------------------------------------

    @callback
    def log_walk(self, minutes: float, vest_kg: float | None = None) -> None:
        """Logg en gåtur. Uten vestvekt brukes den som er satt."""
        minutes = round(minutes)
        vest = self.vest_kg if vest_kg is None else vest_kg
        self.walks.append(
            {
                "time": dt_util.utcnow().isoformat(),
                "minutes": minutes,
                "vest_kg": round(vest, 1),
                "source": "manuell",
            }
        )
        if (
            minutes >= WALK_CHECKS_MOBILITY_MIN
            and "gatur" in {e.key for e in self.list_exercises(LIST_MOBILITY)}
            and "gatur" not in self.list_done(LIST_MOBILITY)
        ):
            self.set_item_done("gatur", True, LIST_MOBILITY)
            return
        self._changed()

    @callback
    def set_vest_kg(self, kg: float) -> None:
        """Sett vekten på vesten du går med (0 = uten vest)."""
        self.vest_kg = round(max(0.0, kg), 1)
        self._changed()

    @callback
    def set_walk_goal(self, minutes: int) -> None:
        """Sett ukemålet for gåing i minutter."""
        self.walk_goal = max(10, int(minutes))
        self._changed()

    def _this_week(self, entries: list[dict[str, Any]]) -> list[dict[str, Any]]:
        start = _monday(dt_util.now().date())
        return [e for e in entries if dt_util.as_local(_parse(e["time"])).date() >= start]

    @property
    def walk_minutes_week(self) -> int:
        """Minutter gått denne uka."""
        return sum(w["minutes"] for w in self._this_week(self.walks))

    @property
    def walk_week_info(self) -> dict[str, Any]:
        """Antall turer, turer med vest og råd om vestvekt."""
        week = self._this_week(self.walks)
        info: dict[str, Any] = {
            "turer": len(week),
            "turer_med_vest": sum(1 for w in week if w.get("vest_kg", 0) > 0),
            "ukemal_min": self.walk_goal,
        }
        if (weight := self.latest_weight) is not None:
            info["vest_start_kg"] = round(weight * VEST_START_SHARE, 1)
            info["vest_maks_kg"] = round(weight * VEST_MAX_SHARE, 1)
        return info

    @property
    def walk_goal_reached(self) -> bool:
        """Om gåmålet for uka er nådd."""
        return self.walk_minutes_week >= self.walk_goal

    @property
    def active_minutes_week(self) -> int:
        """Gåturer pluss økter fra klokka denne uka."""
        return self.walk_minutes_week + sum(a["minutes"] for a in self._this_week(self.activities))

    @property
    def last_walk(self) -> datetime | None:
        """Tidspunkt for siste gåtur."""
        return _parse(self.walks[-1]["time"]) if self.walks else None

    @property
    def last_walk_info(self) -> dict[str, Any]:
        """Lengde og vestvekt på siste tur."""
        if not self.walks:
            return {}
        last = self.walks[-1]
        return {"minutter": last["minutes"], "vest_kg": last.get("vest_kg", 0)}

    @property
    def steps_today(self) -> int:
        """Skritt i dag."""
        return self.steps_days.get(dt_util.now().date().isoformat(), 0)

    @property
    def steps_average_7(self) -> int | None:
        """Snitt skritt per dag de 7 siste hele dagene."""
        today = dt_util.now().date()
        values = [
            self.steps_days[day.isoformat()]
            for day in (today - timedelta(days=n) for n in range(1, 8))
            if day.isoformat() in self.steps_days
        ]
        return round(sum(values) / len(values)) if values else None

    # ------------------------------------------------------------------
    # Retting i loggen (brukes av panelet)
    # ------------------------------------------------------------------

    def _log(self, kind: str) -> list[dict[str, Any]]:
        if kind not in LOG_KINDS:
            raise ServiceValidationError(
                translation_domain=DOMAIN,
                translation_key="unknown_log",
                translation_placeholders={"kind": kind},
            )
        return getattr(self, LOG_KINDS[kind])

    @staticmethod
    def _clean_fields(kind: str, fields: dict[str, Any]) -> dict[str, Any]:
        """Sjekk og gjør om feltene en oppføring kan ha."""
        clean: dict[str, Any] = {}
        for key, value in fields.items():
            if key not in LOG_FIELDS[kind]:
                continue
            if key in ("minutes", "value"):
                value = int(round(float(value)))
                if key == "value" and not 0 <= value <= 10:
                    raise ValueError("Verdien må være mellom 0 og 10")
                if key == "minutes" and not 0 < value <= 600:
                    raise ValueError("Minutter må være mellom 1 og 600")
            elif key in ("kg", "vest_kg"):
                value = round(float(value), 2)
                if key == "kg" and not WEIGHT_MIN_KG <= value <= WEIGHT_MAX_KG:
                    raise ValueError("Ugyldig vekt")
                if key == "vest_kg" and not 0 <= value <= 60:
                    raise ValueError("Ugyldig vestvekt")
            elif key == "region" and value not in REGIONS:
                raise ValueError("Ukjent område")
            elif key == "rating" and value not in (*RATINGS, None):
                raise ValueError("Ukjent vurdering")
            elif key == "level" and value not in LEVELS:
                raise ValueError("Ukjent nivå")
            elif key == "variant" and value not in (*VARIANTS, None):
                raise ValueError("Ukjent økt")
            elif key == "note":
                value = str(value).strip()[:255]
            clean[key] = value
        return clean

    @callback
    def add_entry(
        self, kind: str, fields: dict[str, Any], when: datetime | None = None
    ) -> dict[str, Any]:
        """Legg til en oppføring, også tilbake i tid."""
        log = self._log(kind)
        entry = {**LOG_DEFAULTS[kind], **self._clean_fields(kind, fields)}
        missing = [k for k in LOG_REQUIRED[kind] if entry.get(k) is None]
        if missing:
            raise ValueError(f"Mangler {', '.join(missing)}")
        entry["time"] = dt_util.as_utc(when or dt_util.utcnow()).isoformat()
        if kind == "walk":
            entry["source"] = "manuell"
        if kind == "weight":
            entry["source"] = "manuell"
        insort(log, entry, key=lambda e: e["time"])
        self._changed()
        return entry

    @callback
    def update_entry(self, kind: str, time: str, fields: dict[str, Any]) -> None:
        """Rett en oppføring."""
        for entry in self._log(kind):
            if entry["time"] == time:
                entry.update(self._clean_fields(kind, fields))
                if kind == "session" and time == self._today.get("session_time"):
                    for key in ("rating", "note"):
                        if key in entry:
                            self._today[key] = entry[key]
                self._changed()
                return
        raise ValueError("Fant ikke oppføringen")

    @callback
    def delete_entry(self, kind: str, time: str) -> None:
        """Slett en oppføring."""
        log = self._log(kind)
        remaining = [e for e in log if e["time"] != time]
        if len(remaining) == len(log):
            raise ValueError("Fant ikke oppføringen")
        log[:] = remaining
        if kind == "session" and time == self._today.get("session_time"):
            self._today.update(session_time=None)
        self._changed()

    # ------------------------------------------------------------------
    # Alt panelet trenger, i én pakke
    # ------------------------------------------------------------------

    def _exercise_rows(self, list_kind: str) -> list[dict[str, Any]]:
        done = self.list_done(list_kind)
        return [
            {
                "key": e.key,
                "name": e.name,
                "dose": e.dose,
                "how": e.how,
                "done": e.key in done,
                "details": details_for(e.key),
                "video": video_url(e.key, e.name),
            }
            for e in self.list_exercises(list_kind)
        ]

    def snapshot(self) -> dict[str, Any]:
        """Tilstand, statistikk, logg og program for panelet."""
        self._ensure_today()
        today = dt_util.now().date()
        monday = _monday(today)
        week = []
        for offset, name in enumerate(WEEKDAY_NAMES):
            day = monday + timedelta(days=offset)
            variant = self.variant_for_date(day)
            week.append(
                {
                    "date": day.isoformat(),
                    "day": name,
                    "variant": variant,
                    "title": SESSION_TITLES[self.level][variant] if variant else None,
                    "today": day == today,
                }
            )
        rec_state, rec_reason = self.recommendation()
        next_session, next_day = self.next_session()
        return {
            "settings": {
                "level": self.level,
                "program_type": self.program_type,
                "pilates": self.pilates,
                "training_days": self.training_days,
                "weekly_goal": self.weekly_goal,
                "walk_goal": self.walk_goal,
                "vest_kg": self.vest_kg,
            },
            "today": {
                "date": self._today["date"],
                "choice": self.today_choice,
                "variant": self.today_variant,
                "title": self.today_title,
                "logged": self.logged_today,
                "rating": self.rating,
                "note": self.note,
                "session": self._exercise_rows(LIST_SESSION),
                "mobility": self._exercise_rows(LIST_MOBILITY),
                "choices": [CHOICE_REST] + [v.lower() for v in self.active_variants],
            },
            "week_plan": week,
            "next": {"session": next_session, "day": next_day},
            "recommendation": {"state": rec_state, "reason": rec_reason},
            "stats": {
                "sessions_week": self.sessions_this_week,
                "sessions_total": self.sessions_total,
                "weekly_goal_reached": self.weekly_goal_reached,
                "walk_minutes_week": self.walk_minutes_week,
                "walk_goal_reached": self.walk_goal_reached,
                "active_minutes_week": self.active_minutes_week,
                "steps_today": self.steps_today,
                "steps_avg_7": self.steps_average_7,
                "latest_weight": self.latest_weight,
                "weight_change_30": self.weight_change(30),
                "pain_avg_7": self.pain_average(7),
                "mobility_streak": self.mobility_streak,
                "checked_in_today": self.checked_in_today,
                "latest": {r: self.latest_checkin(r) for r in REGIONS},
                "walk": self.walk_week_info,
            },
            "logs": {
                "sessions": self.sessions,
                "walks": self.walks,
                "checkins": self.checkins,
                "weights": self.weights,
                "activities": self.activities,
                "steps_days": self.steps_days,
            },
            "programs": self.programs,
            "meta": {
                "levels": LEVELS,
                "level_titles": LEVEL_TITLES,
                "session_titles": SESSION_TITLES,
                "program_types": PROGRAM_TYPES,
                "program_variants": PROGRAM_VARIANTS,
                "plans": PLANS,
                "day_choices": DAY_CHOICES,
                "ratings": RATINGS,
            },
        }

    # ------------------------------------------------------------------
    # Fremgang
    # ------------------------------------------------------------------

    @property
    def sessions_this_week(self) -> int:
        """Antall økter denne uka (mandag–søndag)."""
        today = dt_util.now().date()
        week_start = today - timedelta(days=today.weekday())
        return sum(
            1
            for session in self.sessions
            if dt_util.as_local(_parse(session["time"])).date() >= week_start
        )

    @property
    def weekly_goal_reached(self) -> bool:
        """Om ukemålet er nådd."""
        return self.sessions_this_week >= self.weekly_goal

    @property
    def sessions_total(self) -> int:
        """Antall økter totalt."""
        return len(self.sessions)

    @property
    def last_session(self) -> datetime | None:
        """Tidspunkt for siste økt."""
        return _parse(self.sessions[-1]["time"]) if self.sessions else None

    @property
    def mobility_streak(self) -> int:
        """Antall dager på rad med fullført mobilitet (i dag teller hvis den er gjort)."""
        days = set(self.mobility_days)
        day = dt_util.now().date()
        if day.isoformat() not in days:
            day -= timedelta(days=1)
        streak = 0
        while day.isoformat() in days:
            streak += 1
            day -= timedelta(days=1)
        return streak

    def _recent_ratings(self, count: int) -> list[str]:
        ratings = [s["rating"] for s in self.sessions if s.get("rating")]
        return ratings[-count:]

    def _level_sessions(self) -> list[dict[str, Any]]:
        """Øktene på nåværende nivå, siden du sist byttet til det."""
        result: list[dict[str, Any]] = []
        for session in reversed(self.sessions):
            if session.get("level") != self.level:
                break
            result.append(session)
        return list(reversed(result))

    def recommendation(self) -> tuple[str, str]:
        """Råd ut fra smerte, vurderinger og fremgang: (tilstand, begrunnelse)."""
        avg_7 = self.pain_average(7)
        recent_pain = self._checkin_values(PAIN_REGIONS, 7)

        # 1. Smerter som er høye over tid, eller som øker
        if avg_7 is not None and len(recent_pain) >= 3 and avg_7 >= PAIN_SEE_PHYSIO_AVG:
            return REC_SEE_PHYSIO, (
                f"Smerte og ubehag har ligget på {avg_7} av 10 i snitt siste 7 dager. "
                "Få en fysioterapeut til å se på det."
            )
        older = _mean(self._checkin_values(PAIN_REGIONS, 28, 14))
        if (
            avg_7 is not None
            and older is not None
            and avg_7 > PAIN_LOW
            and avg_7 - older >= PAIN_WORSENING_DELTA
        ):
            return REC_SEE_PHYSIO, (
                f"Smerte og ubehag har økt fra {older} for 2–4 uker siden til {avg_7} nå. "
                "Få en fysioterapeut til å se på det."
            )

        # 2. Flere tunge eller vonde økter på rad: et nivå ned
        last_three = self._recent_ratings(3)
        bad = sum(1 for r in last_three if r in ("vondt", "for_tung"))
        if LEVELS.index(self.level) > 0 and bad >= 2:
            return REC_STEP_DOWN, (
                "To av de tre siste øktene gjorde vondt eller var for tunge. Gå ned et "
                "nivå i et par uker."
            )

        # 3. En dårlig dag: ta det roligere
        vest = " Gå uten vektvest i dag." if self.vest_kg > 0 else ""
        recent = self._checkin_values(PAIN_REGIONS, 1.5)
        if recent and recent[-1] >= PAIN_EASE_OFF:
            return REC_EASE_OFF, (
                f"Smerte eller ubehag er {recent[-1]} av 10 nå. Gjør mobilitet og gåtur, og ta en "
                f"lettere økt eller hvil i dag.{vest}"
            )
        stiffness = self._checkin_values([REGION_STIFFNESS], 1.5)
        if stiffness and stiffness[-1] >= STIFFNESS_EASE_OFF:
            return REC_EASE_OFF, (
                f"Du er veldig stiv i dag. Rolig bevegelse hjelper, men hold økta lett.{vest}"
            )
        last_two = self._recent_ratings(2)
        if "vondt" in last_two or (last_two and last_two[-1] == "for_tung"):
            return REC_EASE_OFF, (
                "En av de siste øktene gjorde vondt eller var for tung. Gjør færre sett "
                "eller dropp øvelsen som provoserer."
            )

        calm = avg_7 is None or avg_7 <= PAIN_LOW
        no_bad = not any(r in ("vondt", "for_tung") for r in self._recent_ratings(5))

        # 4. Klar for neste nivå
        level_sessions = self._level_sessions()
        min_days = NEXT_LEVEL_MIN_DAYS.get(self.level)
        if (
            min_days is not None
            and len(level_sessions) >= NEXT_LEVEL_MIN_SESSIONS
            and dt_util.utcnow() - _parse(level_sessions[0]["time"]) >= timedelta(days=min_days)
            and len(self._checkin_values(PAIN_REGIONS, 14)) >= 3
            and calm
            and no_bad
        ):
            return REC_NEXT_LEVEL, (
                f"{len(level_sessions)} økter på dette nivået, lite smerte og ingen tunge "
                "økter i det siste. Du kan prøve neste nivå."
            )

        # 5. For lett: gjør øvelsene tyngre
        if calm and last_three.count("for_lett") >= 2:
            return REC_PROGRESS, (
                "Flere økter har vært for lette. Gjør én øvelse tyngre om gangen: "
                "flere reps, lengre hold eller mer motstand."
            )

        return REC_CONTINUE, ("Litt ubehag er greit hvis det har gitt seg til neste dag.")
