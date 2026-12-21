"""Konstanter og treningsprogram for Treningslogg.

Programmet er laget for rygg og hofte, med mest vekt på setet, utsiden og
innsiden av hofta og ryggstrekkerne, og litt mage og kjerne. Ideene er hentet fra:

- McGills «Big 3» (curl-up, sideplanke, bird dog): utholdenhet i kjernen uten
  belastet fremoverbøy.
- Studier der seteøvelser (gluteus medius og maximus) ble lagt til ryggtrening.
- Trinnvis Copenhagen-progresjon for innsiden av hofta (fra kne til langt bein).
- Hoftehengsel og bæreøvelser for å lære ryggvennlig løfting i hverdagen.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Final

DOMAIN: Final = "treningslogg"

SIGNAL_UPDATED: Final = "treningslogg_updated"
PANEL_URL: Final = "treningslogg"
PANEL_STATIC_URL: Final = "/treningslogg_static"

STORAGE_VERSION: Final = 1

CONF_WEIGHT_SENSOR: Final = "weight_sensor"
CONF_START_LEVEL: Final = "start_level"
CONF_PROGRAM_TYPE: Final = "program_type"
CONF_STEPS_SENSOR: Final = "steps_sensor"
CONF_STEPS_DAILY: Final = "steps_daily"
CONF_ACTIVITY_SENSOR: Final = "activity_sensor"

# Nivåer
LEVEL_1: Final = "niva_1"
LEVEL_2: Final = "niva_2"
LEVEL_3: Final = "niva_3"
LEVELS: Final = [LEVEL_1, LEVEL_2, LEVEL_3]
LEVEL_TITLES: Final = {
    LEVEL_1: "Nivå 1 – nybegynner",
    LEVEL_2: "Nivå 2 – videre",
    LEVEL_3: "Nivå 3 – viderekommen",
}

# Øktene i hvert nivå. Fordeles på treningsdagene i rekkefølge A, B, C.
VARIANT_A: Final = "A"
VARIANT_B: Final = "B"
VARIANT_C: Final = "C"
VARIANT_D: Final = "D"
VARIANT_P: Final = "P"  # pilates, kan slås på i tillegg
VARIANTS: Final = [VARIANT_A, VARIANT_B, VARIANT_C, VARIANT_D, VARIANT_P]

# Programtype: rygg og hofte (økt A–C) eller komplett (økt A–D, med overkropp
# og kondisjon i økt D)
PROGRAM_BACK_HIP: Final = "rygg_hofte"
PROGRAM_COMPLETE: Final = "komplett"
PROGRAM_TYPES: Final = [PROGRAM_BACK_HIP, PROGRAM_COMPLETE]
PROGRAM_VARIANTS: Final = {
    PROGRAM_BACK_HIP: [VARIANT_A, VARIANT_B, VARIANT_C],
    PROGRAM_COMPLETE: [VARIANT_A, VARIANT_B, VARIANT_C, VARIANT_D],
}

# Valg for «Dagens økt»
CHOICE_REST: Final = "hvile"
DAY_CHOICES: Final = [CHOICE_REST, "a", "b", "c", "d", "p"]

# Verdier for sensoren «Neste økt»
NEXT_SESSIONS: Final = ["okt_a", "okt_b", "okt_c", "okt_d", "okt_p"]

WEEKDAYS: Final = ["mon", "tue", "wed", "thu", "fri", "sat", "sun"]
WEEKDAY_NAMES: Final = ["mandag", "tirsdag", "onsdag", "torsdag", "fredag", "lørdag", "søndag"]
DEFAULT_TRAINING_DAYS: Final = ["mon", "wed", "fri"]

WEIGHT_MIN_KG: Final = 30.0
WEIGHT_MAX_KG: Final = 250.0

# Vurdering av økta
RATINGS: Final = ["for_lett", "bra", "tung", "for_tung", "vondt"]
NOTE_MAX_LENGTH: Final = 255

# De to avkryssingslistene
LIST_SESSION: Final = "okt"
LIST_MOBILITY: Final = "mobilitet"
LISTS: Final = [LIST_SESSION, LIST_MOBILITY]

# Daglig sjekk: smerte i rygg og hofte, og stivhet (0–10)
REGION_BACK: Final = "rygg"
REGION_HIP: Final = "hofte"
REGION_STIFFNESS: Final = "stivhet"
REGIONS: Final = [REGION_BACK, REGION_HIP, REGION_STIFFNESS]
PAIN_REGIONS: Final = [REGION_BACK, REGION_HIP]

DEFAULT_WEEKLY_GOAL: Final = 3

# Gåing og vektvest
DEFAULT_WALK_GOAL_MIN: Final = 150  # minutter i uka
VEST_START_SHARE: Final = 0.05  # start med ca. 5 % av kroppsvekten
VEST_MAX_SHARE: Final = 0.10  # forsiktig øvre grense
WALK_CHECKS_MOBILITY_MIN: Final = 10  # så lang tur huker av «Gåtur» i mobiliteten
WATCH_MIN_EXERCISE_MIN: Final = 5  # kortere klokkeøkter regnes ikke med
WATCH_EXERCISE_STATES: Final = ["exercise", "exercising", "trening"]

# Anbefaling ut fra smerte, vurderinger og fremgang
REC_SEE_PHYSIO: Final = "kontakt_fysio"
REC_STEP_DOWN: Final = "ned_et_niva"
REC_EASE_OFF: Final = "ta_det_rolig"
REC_NEXT_LEVEL: Final = "klar_for_neste_niva"
REC_PROGRESS: Final = "gjor_tyngre"
REC_CONTINUE: Final = "fortsett"
RECOMMENDATIONS: Final = [
    REC_SEE_PHYSIO,
    REC_STEP_DOWN,
    REC_EASE_OFF,
    REC_NEXT_LEVEL,
    REC_PROGRESS,
    REC_CONTINUE,
]


@dataclass(frozen=True, slots=True)
class Exercise:
    """En øvelse i en økt."""

    key: str
    name: str
    dose: str
    how: str


def plan_key(level: str, variant: str) -> str:
    """Nøkkelen til programmet for en økt, f.eks. «niva_2_b»."""
    return f"{level}_{variant.lower()}"


PLAN_MOBILITY: Final = "mobilitet"
PLANS: Final = [plan_key(level, v) for level in LEVELS for v in VARIANTS] + [PLAN_MOBILITY]

SESSION_TITLES: Final[dict[str, dict[str, str]]] = {
    LEVEL_1: {
        "A": "Sete og rygg",
        "B": "Hofte og kjerne",
        "C": "Helkropp, lett",
        "D": "Overkropp og holdning",
        "P": "Pilates og kontroll",
    },
    LEVEL_2: {
        "A": "Sete og bein",
        "B": "Bakside og rygg",
        "C": "Hofte og kjerne",
        "D": "Overkropp og kondisjon",
        "P": "Pilates og kontroll",
    },
    LEVEL_3: {
        "A": "Tung bakside",
        "B": "Sete og rygg",
        "C": "Bein og kjerne",
        "D": "Overkropp og kondisjon",
        "P": "Pilates og kontroll",
    },
}

E = Exercise

EXERCISES: Final[dict[str, tuple[Exercise, ...]]] = {
    # ---------------------------------------------------------------- Nivå 1
    "niva_1_a": (
        E(
            "hofteloft",
            "Hofteløft",
            "3 × 10–12",
            "Ligg på ryggen med bøyde knær. Klem setet og løft hoften til rett linje fra "
            "knær til skuldre. Hold 2 sek, senk rolig. Ikke svai i korsryggen.",
        ),
        E(
            "clamshell",
            "Clamshell",
            "3 × 12–15 per side",
            "Ligg på siden med bøyde knær og hælene samlet. Løft øverste kne uten å rulle "
            "hoften bakover. Trener utsiden av hofta.",
        ),
        E(
            "bird_dog",
            "Bird dog",
            "3 × 8 per side",
            "På alle fire. Strekk motsatt arm og bein, hold 3 sek med rett rygg. "
            "Del av McGills «Big 3».",
        ),
        E(
            "mageliggende_beinloft",
            "Mageliggende beinløft",
            "2 × 8 per side",
            "Ligg på magen med en pute under hoften. Løft ett strakt bein noen centimeter "
            "med setet, uten å svaie. Hold 2 sek.",
        ),
        E(
            "mcgill_curl_up",
            "McGill curl-up",
            "3 × 5, hold 10 sek",
            "Ett kne bøyd, hendene under korsryggen. Løft hode og skuldre så vidt fra "
            "gulvet uten å runde korsryggen. Del av McGills «Big 3».",
        ),
    ),
    "niva_1_b": (
        E(
            "sidebeinloft",
            "Sideliggende beinløft",
            "3 × 10–12 per side",
            "Ligg på siden med strakt øverste bein litt bak kroppen og tærne litt ned. "
            "Løft rolig. Trener utsiden av hofta.",
        ),
        E(
            "sideplanke_kne",
            "Sideplanke på knærne",
            "3 × 20–30 sek per side",
            "Albuen under skulderen, rett linje fra knær til skuldre. Ikke la hoften synke.",
        ),
        E(
            "dead_bug_hael",
            "Dead bug, hælberøring",
            "3 × 8 per side",
            "Ligg på ryggen med hofter og knær bøyd 90 grader. Senk én hæl rolig mot "
            "gulvet og tilbake mens korsryggen holdes mot gulvet.",
        ),
        E(
            "reis_fra_stol",
            "Reis deg fra stol",
            "3 × 10",
            "Sitt ytterst på stolen. Len deg fram fra hofta og reis deg uten å bruke armene. "
            "Sett deg kontrollert.",
        ),
        E(
            "puteklem",
            "Klem pute mellom knærne",
            "3 × 10, hold 5 sek",
            "Ligg på ryggen med bøyde knær og en pute mellom knærne. Klem i 5 sek og slipp "
            "rolig. Trener innsiden av hofta.",
        ),
    ),
    "niva_1_c": (
        E(
            "hofteloft_hold",
            "Hofteløft med hold",
            "3 × 6, hold 5 sek",
            "Som hofteløft, men hold 5 sek på toppen med setet klemt.",
        ),
        E(
            "sidesteg_lett",
            "Sidesteg med lett strikk",
            "2 × 10 steg hver vei",
            "Strikk rundt knærne, lett bøyd i knærne, tærne rett frem. Små, rolige steg.",
        ),
        E(
            "brystloft",
            "Mageliggende brystløft",
            "2 × 8, hold 2 sek",
            "Ligg på magen med armene langs siden og blikket ned. Løft brystet så vidt fra "
            "gulvet. Trener ryggstrekkerne forsiktig.",
        ),
        E(
            "pallof_lett",
            "Pallof press med lett strikk",
            "2 × 10 per side",
            "Strikk festet i brysthøyde på siden. Press hendene rett frem og hold 2 sek uten "
            "å vri kroppen.",
        ),
        E(
            "bird_dog_c",
            "Bird dog",
            "3 × 8 per side",
            "På alle fire. Strekk motsatt arm og bein, hold 3 sek med rett rygg.",
        ),
    ),
    "niva_1_d": (
        E(
            "roing_strikk",
            "Roing med strikk",
            "3 × 12",
            "Strikk festet i brysthøyde. Trekk albuene bakover langs kroppen og klem "
            "skulderbladene sammen. Rett rygg.",
        ),
        E(
            "armhevinger_benk",
            "Armhevinger mot vegg eller benk",
            "3 × 10",
            "Hendene på vegg eller benkekant, kroppen rett som en planke. Jo lavere "
            "støtte, jo tyngre.",
        ),
        E(
            "pull_apart",
            "Strikk fra hverandre",
            "3 × 15",
            "Hold strikken foran brystet med strake armer, og trekk den fra hverandre til "
            "hendene er ut til siden. Bra for holdningen.",
        ),
        E(
            "veggengel",
            "Veggengel",
            "2 × 10",
            "Rygg og bakhode mot veggen, armene bøyd som i «hendene opp». Skyv armene opp "
            "og ned langs veggen uten å svaie i korsryggen.",
        ),
        E(
            "rask_gange",
            "Rask gange",
            "15 min",
            "Så raskt at du blir litt andpusten, men fortsatt kan prate.",
        ),
    ),
    # ---------------------------------------------------------------- Nivå 2
    "niva_2_a": (
        E(
            "ettbeins_hofteloft",
            "Ettbeins hofteløft",
            "3 × 8–10 per side",
            "Den andre foten i lufta. Klem setet, hoften holdes vannrett.",
        ),
        E(
            "splitt_kneboy",
            "Splitt-knebøy",
            "3 × 8–10 per side",
            "Bakre kne ned mot gulvet, overkroppen oppreist.",
        ),
        E(
            "sidesteg_strikk",
            "Sidesteg med strikk",
            "3 × 10 steg hver vei",
            "Strikk rundt knærne, lett bøyd i knærne, tærne rett frem.",
        ),
        E(
            "sideplanke",
            "Full sideplanke",
            "3 × 20–40 sek per side",
            "Rett linje fra føtter til skuldre, albuen under skulderen.",
        ),
        E(
            "dead_bug",
            "Dead bug",
            "3 × 8 per side",
            "Korsryggen presset mot gulvet. Senk motsatt arm og bein sakte.",
        ),
        E(
            "pallof_press",
            "Pallof press",
            "3 × 10 per side",
            "Strikk festet i brysthøyde på siden. Press hendene rett frem og hold 2 sek uten "
            "å vri kroppen. Trener ryggen i å stå imot rotasjon.",
        ),
    ),
    "niva_2_b": (
        E(
            "rumensk_markloft",
            "Rumensk markløft",
            "3 × 8–10",
            "Skyv hoften bakover med rett rygg og vekten nær beina, til du kjenner baksiden "
            "av lårene. Reis deg ved å skyve hoften fram.",
        ),
        E(
            "step_up",
            "Step-up",
            "3 × 8–10 per side",
            "Kne- eller benkehøyde. Press opp med hælen, kontroller ned.",
        ),
        E(
            "clamshell_strikk",
            "Clamshell med strikk",
            "3 × 15 per side",
            "Strikk rundt knærne, hoften ruller ikke bakover.",
        ),
        E(
            "bird_dog_hold",
            "Bird dog med hold",
            "3 × 8 per side",
            "Hold 5 sek i ytterstilling, ryggen rett.",
        ),
        E(
            "planke",
            "Planke",
            "3 × 30–45 sek",
            "Albuer under skuldrene, stram mage og sete.",
        ),
        E(
            "kneloft_strikk",
            "Stående kneløft med strikk",
            "2 × 10 per side",
            "Strikk rundt føttene. Løft kneet til hoftehøyde og senk sakte på 3 sek.",
        ),
        E(
            "koffertbaering",
            "Koffertbæring",
            "3 × 30 m per side",
            "Tung vekt i én hånd. Gå rett og oppreist uten å lene deg. Styrker sidene av kjernen.",
        ),
    ),
    "niva_2_c": (
        E(
            "hip_thrust",
            "Hip thrust",
            "3 × 10",
            "Skulderbladene mot en benk eller sofa, føttene i gulvet. Løft hoften til rett "
            "linje fra knær til skuldre og klem setet.",
        ),
        E(
            "copenhagen_kne",
            "Copenhagen planke på kne",
            "3 × 15–20 sek per side",
            "Sideplanke med øverste kne på en benk og nederste bein under benken. Løft "
            "hoften og hold. Trener innsiden av hofta.",
        ),
        E(
            "goblet_benk",
            "Goblet knebøy til benk",
            "3 × 10",
            "Vekt foran brystet. Sett deg ned til du så vidt berører benken, rett rygg, reis deg.",
        ),
        E(
            "rygghev_gulv",
            "Rygghev på gulv",
            "3 × 10",
            "Ligg på magen med hendene ved tinningene. Løft brystet rolig med setet aktivt, "
            "hold 2 sek. Ikke svai mer enn det som kjennes greit.",
        ),
        E(
            "farmer_walk",
            "Gårdsbærer",
            "3 × 30 m",
            "Tung vekt i hver hånd. Gå oppreist med rolige steg og stram kjerne.",
        ),
    ),
    "niva_2_d": (
        E(
            "roing_manual",
            "Roing med manual, én arm",
            "3 × 10 per side",
            "Ett kne og én hånd på benken, rett rygg. Trekk manualen mot hoften.",
        ),
        E(
            "armhevinger",
            "Armhevinger",
            "3 × 8–12",
            "Kroppen rett som en planke, stram mage og sete. Gjør dem på knærne om nødvendig.",
        ),
        E(
            "skulderpress",
            "Skulderpress med manualer",
            "3 × 10",
            "Stående med stram mage og sete. Press rett opp uten å svaie i korsryggen.",
        ),
        E(
            "face_pull",
            "Face pull med strikk",
            "3 × 15",
            "Strikk festet i hodehøyde. Trekk mot ansiktet med albuene høyt og ut til "
            "siden. Styrker øvre rygg og skuldre.",
        ),
        E(
            "intervaller_kort",
            "Intervaller på sykkel eller romaskin",
            "6 × 1 min",
            "1 min hardt, 1 min rolig. Varm opp 5 min først. Romaskin bare hvis ryggen "
            "tåler det godt.",
        ),
    ),
    # ---------------------------------------------------------------- Nivå 3
    "niva_3_a": (
        E(
            "markloft",
            "Markløft (kettlebell eller stang)",
            "4 × 6–8",
            "Start lett. Skyv hoften bakover med rett rygg og vekten nær beina, press "
            "gulvet bort og reis deg. Øk vekten gradvis.",
        ),
        E(
            "bulgarsk_utfall",
            "Bulgarsk utfall",
            "3 × 8 per side",
            "Bakre fot på en benk. Senk bakre kne mot gulvet med overkroppen litt fram.",
        ),
        E(
            "copenhagen_lang",
            "Copenhagen planke, langt bein",
            "3 × 20 sek per side",
            "Som Copenhagen på kne, men med ankelen på benken. Gå tilbake til kne-varianten "
            "hvis det blir for mye.",
        ),
        E(
            "sideplanke_beinloft",
            "Sideplanke med beinløft",
            "3 × 8 per side",
            "Hold full sideplanke og løft øverste bein rolig opp og ned.",
        ),
        E(
            "utrulling",
            "Utrulling fra knærne",
            "3 × 8",
            "Med ab-hjul eller ball. Rull rolig fram med stram mage og nøytral rygg, bare så "
            "langt du klarer uten å svaie.",
        ),
    ),
    "niva_3_b": (
        E(
            "hip_thrust_vekt",
            "Hip thrust med vekt",
            "4 × 8",
            "Vekt over hoftene. Løft til rett linje og klem setet i 1 sek på toppen.",
        ),
        E(
            "ettbeins_rdl",
            "Ettbeins rumensk markløft",
            "3 × 8 per side",
            "Vekt i motsatt hånd. Len deg fram på ett bein med rett rygg til du kjenner "
            "baksiden av låret, og reis deg.",
        ),
        E(
            "rygghev_benk",
            "Rygghev på benk (45 grader)",
            "3 × 10–12",
            "Hoftene mot puten. Senk overkroppen med rett rygg og løft til rett linje. Hold "
            "en vekt mot brystet når det blir lett.",
        ),
        E(
            "pallof_sidesteg",
            "Pallof press med sidesteg",
            "3 × 8 per side",
            "Hold strikken ut fra brystet og ta rolige sidesteg ut og inn uten å vri kroppen.",
        ),
        E(
            "koffertbaering_tung",
            "Koffertbæring, tung",
            "3 × 30 m per side",
            "Så tung vekt at du må jobbe for å holde deg rett.",
        ),
    ),
    "niva_3_c": (
        E(
            "goblet_kneboy",
            "Goblet knebøy",
            "4 × 8",
            "Vekt foran brystet. Gå så dypt du klarer med rett rygg.",
        ),
        E(
            "step_up_vekt",
            "Step-up med vekt",
            "3 × 8 per side",
            "Høy kasse eller benk, manualer i hendene. Kontroller ned.",
        ),
        E(
            "monster_walk",
            "Monster walk med tung strikk",
            "3 × 12 steg hver vei",
            "Strikk rundt anklene eller føttene. Gå diagonalt fram og tilbake i halv knebøy.",
        ),
        E(
            "dead_bug_vekt",
            "Dead bug med vekt",
            "3 × 8 per side",
            "Hold en lett manual i hendene. Korsryggen presset mot gulvet hele tiden.",
        ),
        E(
            "hollow_hold",
            "Hollow hold",
            "3 × 20 sek",
            "Ligg på ryggen, press korsryggen i gulvet og løft skuldre og bein litt. Bøy "
            "knærne hvis korsryggen slipper.",
        ),
    ),
    "niva_3_d": (
        E(
            "nedtrekk",
            "Pull-ups eller nedtrekk",
            "4 × 6–10",
            "Bruk strikk som hjelp om nødvendig. Trekk brystet mot stanga med skuldrene "
            "nede og bak.",
        ),
        E(
            "benkpress",
            "Benkpress eller armhevinger med vekt",
            "4 × 8",
            "Skulderbladene samlet, føttene i gulvet. Senk kontrollert.",
        ),
        E(
            "roing_bryststotte",
            "Roing med brystet mot benk",
            "3 × 10",
            "Ligg med brystet mot en skrå benk og ro med manualer. Avlaster korsryggen.",
        ),
        E(
            "skulderpress_kne",
            "Skulderpress i halvt knestående",
            "3 × 8 per side",
            "Ett kne i gulvet, stram setet på samme side. Press manualen rett opp uten å lene deg.",
        ),
        E(
            "intervaller_4x4",
            "Intervaller 4 × 4",
            "4 × 4 min",
            "4 min hardt (du klarer bare korte setninger), 3 min rolig. Løping, sykkel, "
            "bakkegange eller ski.",
        ),
    ),
    # --------------------------------------------------------------- Pilates
    "niva_1_p": (
        E(
            "pust_bekkenvipp",
            "Pust og bekkenvipp",
            "10 rolige",
            "Ligg på ryggen med bøyde knær. Pust ut og vipp bekkenet så korsryggen så vidt "
            "presses mot gulvet, pust inn og slipp. Rolig og kontrollert.",
        ),
        E(
            "knefall",
            "Knefall",
            "2 × 8 per side",
            "Ligg på ryggen med bøyde knær. Hold korsryggen rolig og løft ett kne til 90 "
            "grader og ned igjen, vekselvis.",
        ),
        E(
            "skulderbro_rull",
            "Skulderbro, virvel for virvel",
            "2 × 8",
            "Ligg på ryggen med bøyde knær. Rull ryggen rolig opp fra halebenet til "
            "skulderbladene, og ned igjen like rolig.",
        ),
        E(
            "side_kick_lett",
            "Sideliggende benpendel",
            "2 × 8 per side",
            "Ligg på siden med stram mage. Sving øverste bein rolig fram og tilbake uten at "
            "overkroppen beveger seg.",
        ),
        E(
            "svomming_lett",
            "Mageliggende armsvømming",
            "2 × 10",
            "Ligg på magen med pannen på et håndkle. Løft armene vekselvis så vidt fra "
            "gulvet mens du holder magen lett aktiv.",
        ),
        E(
            "barnestilling",
            "Barnestilling",
            "30–60 sek",
            "Sitt på hælene og len overkroppen fram med armene strakt. Pust rolig.",
        ),
    ),
    "niva_2_p": (
        E(
            "hundred_mod",
            "The hundred, enkel",
            "5–10 runder à 10 pust",
            "Ligg på ryggen med knærne bøyd 90 grader og hodet løftet. Pump strake armer "
            "opp og ned, 5 pust inn og 5 ut per runde.",
        ),
        E(
            "enkelt_beinstrekk",
            "Enkelt beinstrekk",
            "2 × 10 per side",
            "Hode og skuldre løftet. Trekk ett kne inn mot brystet mens det andre beinet "
            "strekkes skrått opp, og bytt.",
        ),
        E(
            "skulderbro_beinloft",
            "Skulderbro med beinløft",
            "2 × 6 per side",
            "Hold hoften oppe i skulderbro og løft ett strakt bein opp og ned uten at hoften "
            "synker.",
        ),
        E(
            "side_kick",
            "Side kick",
            "2 × 10 per side",
            "Ligg på siden med hodet på armen. Spark øverste bein rolig fram to ganger og "
            "før det langt bak, uten å svaie.",
        ),
        E(
            "svomming",
            "Svømming",
            "2 × 20",
            "Ligg på magen og løft armer og bein litt fra gulvet. Plask vekselvis med motsatt "
            "arm og bein, med lang nakke.",
        ),
        E(
            "svanen_lett",
            "Svanen, forberedende",
            "2 × 6",
            "Ligg på magen med hendene under skuldrene. Løft brystet rolig med ryggmusklene, "
            "ikke ved å presse med armene.",
        ),
    ),
    "niva_3_p": (
        E(
            "hundred",
            "The hundred",
            "10 runder à 10 pust",
            "Som enkel variant, men med bena strakt skrått opp. Bøy knærne hvis korsryggen "
            "slipper gulvet.",
        ),
        E(
            "dobbelt_beinstrekk",
            "Dobbelt beinstrekk",
            "2 × 8",
            "Hode og skuldre løftet. Strekk armer og bein ut samtidig, sirkle armene og "
            "trekk alt inn igjen.",
        ),
        E(
            "leg_pull_front",
            "Planke med beinløft",
            "2 × 6 per side",
            "Høy planke på strake armer. Løft ett strakt bein og senk det uten at hoften vrir seg.",
        ),
        E(
            "side_bend",
            "Sidebøy",
            "2 × 5 per side",
            "Sitt på siden med støtte på hånden. Løft hoften opp i sideplanke med armen over "
            "hodet, og senk kontrollert.",
        ),
        E(
            "skulderbro_strakt",
            "Skulderbro med strakt bein",
            "2 × 8 per side",
            "Ett bein strakt i lufta. Løft og senk hoften med det andre beinet, rolig og "
            "kontrollert.",
        ),
        E(
            "svomming_3",
            "Svømming",
            "3 × 20",
            "Ligg på magen og plask vekselvis med motsatt arm og bein, med lang nakke og aktiv "
            "mage.",
        ),
    ),
    # ------------------------------------------------------ Daglig mobilitet
    PLAN_MOBILITY: (
        E(
            "katt_ku",
            "Katt–ku",
            "10 rolige",
            "På alle fire. Rund ryggen rolig opp mot taket, og senk den ned igjen. Hold deg "
            "innenfor det som ikke gjør vondt.",
        ),
        E(
            "apen_bok",
            "Åpen bok",
            "8 per side",
            "Ligg på siden med bøyde knær og armene strakt fram. Åpne den øverste armen bakover "
            "og følg med blikket. Gir bevegelse i brystryggen.",
        ),
        E(
            "hofte_90_90",
            "90/90 hoftestrekk",
            "30–60 sek per side",
            "Sitt med begge knær bøyd 90 grader, det ene foran og det andre til siden. Len "
            "deg rolig fram med rett rygg. Gjerne litt lenger på venstre side.",
        ),
        E(
            "hoftehengsel",
            "Hoftehengsel med kosteskaft",
            "2 × 10",
            "Kosteskaftet langs ryggen mot bakhodet, mellom skulderbladene og korsryggen. "
            "Bøy i hoftene med myke knær uten at skaftet slipper. Lærer deg å løfte "
            "skånsomt for ryggen.",
        ),
        E(
            "gatur",
            "Gåtur",
            "20–30 min",
            "Rolig til middels tempo. Gåing er noe av det beste du kan gjøre for en vond "
            "rygg. Lengre tur på hviledager. Registrer turen for å følge gåmålet.",
        ),
    ),
}

del E
