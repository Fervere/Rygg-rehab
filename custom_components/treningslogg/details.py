"""Utfyllende beskrivelser av standardøvelsene.

Hver øvelse har utgangsstilling, utførelse steg for steg, hvor du skal kjenne
det, vanlige feil, en lettere og en tyngre variant, og et søkeord for video.
Beskrivelsene hentes ut fra øvelsens nøkkel, så de følger med også når du har
endret navn eller sett og reps. Egne øvelser har bare sin egen korte tekst.
"""

from __future__ import annotations

from typing import Any, Final


def _d(
    utgang: str,
    steg: list[str],
    kjenn: str,
    feil: str,
    lettere: str,
    tyngre: str,
    video: str,
) -> dict[str, Any]:
    return {
        "utgang": utgang,
        "steg": steg,
        "kjenn": kjenn,
        "feil": feil,
        "lettere": lettere,
        "tyngre": tyngre,
        "video": video,
    }


_BRIDGE = _d(
    "Ligg på ryggen med bøyde knær, føttene flatt i gulvet i hoftebreddes avstand og "
    "armene langs siden.",
    [
        "Stram magen lett og trykk hælene ned i gulvet.",
        "Klem setet og løft hoften til du har en rett linje fra knær til skuldre.",
        "Hold på toppen, og senk rolig ned igjen.",
    ],
    "Setet og baksiden av lårene.",
    "Å løfte så høyt at du svaier i korsryggen, eller å presse med tærne slik at "
    "forsiden av lårene tar over.",
    "Løft bare halvveis opp.",
    "Hold lenger på toppen, legg en strikk rundt knærne, eller gå videre til ettbeins hofteløft.",
    "glute bridge exercise",
)

_BIRD_DOG = _d(
    "Stå på alle fire med hendene under skuldrene og knærne under hoftene. Rett rygg og "
    "blikket ned mot gulvet.",
    [
        "Stram magen lett, som om du skal tåle et lite dytt.",
        "Strekk høyre arm fram og venstre bein bak til begge er vannrette.",
        "Hold, før arm og bein rolig tilbake, og bytt side.",
    ],
    "Ryggstrekkerne, setet og skulderen, uten at det gjør vondt i korsryggen.",
    "Å løfte beinet for høyt slik at du svaier, eller å vri hoften opp mot taket.",
    "Strekk bare armen eller bare beinet.",
    "Hold lenger i ytterstilling, eller tegn små firkanter med hånd og fot.",
    "bird dog exercise mcgill",
)

_CLAMSHELL = _d(
    "Ligg på siden med hodet på armen, knærne bøyd omtrent 45 grader og hælene samlet. "
    "Hoftene stablet rett over hverandre.",
    [
        "Hold hælene sammen og løft øverste kne så langt du klarer uten at hoften ruller bakover.",
        "Hold kort på toppen.",
        "Senk rolig ned.",
    ],
    "Utsiden av setet, bak hofteleddet.",
    "Å rulle overkroppen og hoften bakover for å få kneet høyere opp.",
    "Gjør mindre bevegelser.",
    "Legg en strikk rundt knærne, eller hold 3 sekunder på toppen.",
    "clamshell exercise",
)

_SIDE_LEG = _d(
    "Ligg på siden med nederste kne bøyd for støtte og øverste bein strakt, litt bak "
    "kroppen. Tærne peker lett ned mot gulvet.",
    [
        "Stram magen lett.",
        "Løft det øverste beinet rolig opp, ledet av hælen.",
        "Senk sakte uten å hvile beinet helt ned mellom gjentakelsene.",
    ],
    "Utsiden av hofta og setet.",
    "Å la beinet gli fram foran kroppen, eller å vri tærne opp mot taket. Da tar "
    "hoftebøyeren over.",
    "Gjør kortere bevegelser.",
    "Legg en strikk rundt anklene, eller hold 2 sekunder på toppen.",
    "side lying hip abduction",
)

_SIDE_PLANK = _d(
    "Ligg på siden med albuen rett under skulderen og underarmen i gulvet.",
    [
        "Stram magen og setet.",
        "Løft hoften til du har en rett linje gjennom kroppen.",
        "Hold, pust rolig, og senk kontrollert.",
    ],
    "Siden av magen og utsiden av hofta.",
    "Å la hoften synke eller skyve den bakover, eller å trekke skulderen opp mot øret.",
    "Støtt på knærne i stedet for føttene.",
    "Løft det øverste beinet, eller strekk den frie armen mot taket.",
    "side plank mcgill",
)

_DEAD_BUG = _d(
    "Ligg på ryggen med armene rett opp mot taket og hofter og knær bøyd 90 grader.",
    [
        "Pust ut og press korsryggen forsiktig ned mot gulvet.",
        "Senk motsatt arm og bein rolig mot gulvet mens korsryggen holder kontakten.",
        "Før tilbake, og bytt side.",
    ],
    "Dype magemuskler.",
    "Å gå så langt at korsryggen slipper gulvet, eller å holde pusten.",
    "Senk bare hælen, eller bare armen.",
    "Strekk beinet helt ut, eller hold en lett manual i hendene.",
    "dead bug exercise",
)

_PALLOF = _d(
    "Stå sidelengs til et festepunkt med strikken i brysthøyde. Hold strikken med "
    "begge hender inntil brystet, føttene i hoftebreddes avstand og myke knær.",
    [
        "Stram magen og setet.",
        "Press hendene rett fram til armene er strake, uten å la kroppen vri seg mot festet.",
        "Hold 2 sekunder, og før hendene tilbake.",
    ],
    "Siden av magen. Ryggen skal kjennes stabil.",
    "Å la skuldrene eller hoftene vri seg, eller å lene seg bort fra festet.",
    "Bruk lettere strikk eller stå nærmere festet.",
    "Bruk tyngre strikk, stå på ett kne, eller ta sidesteg ut og inn.",
    "pallof press",
)

_ROW = _d(
    "Stå eller sitt med rett rygg og strikken festet foran deg i brysthøyde.",
    [
        "Trekk skuldrene lett ned og bak.",
        "Trekk albuene bakover langs kroppen til hendene er ved ribbeina.",
        "Klem skulderbladene sammen, og slipp rolig fram.",
    ],
    "Mellom skulderbladene og bak på skuldrene.",
    "Å trekke skuldrene opp mot ørene, eller å lene seg bakover.",
    "Bruk lettere strikk.",
    "Bruk tyngre strikk, eller hold 2 sekunder bakerst.",
    "band row exercise",
)

_PUSHUP = _d(
    "Hendene litt bredere enn skuldrene, kroppen rett som en planke.",
    [
        "Stram magen og setet.",
        "Senk brystet mot underlaget med albuene omtrent 45 grader ut fra kroppen.",
        "Press deg opp igjen.",
    ],
    "Brystet, skuldrene og baksiden av armene.",
    "Å la hoften synke slik at du svaier i korsryggen.",
    "Gjør dem mot en vegg eller en høyere benk.",
    "Senk deg langsommere, eller legg føttene høyere.",
    "push up proper form",
)

_HUNDRED = _d(
    "Ligg på ryggen. Løft hode og skuldre så vidt fra gulvet med blikket mot knærne.",
    [
        "Hold bena i lufta.",
        "Pump strake armer korte, raske slag opp og ned ved siden av kroppen.",
        "Pust inn over 5 slag og ut over 5 slag. Det er én runde.",
    ],
    "Magen.",
    "Å la korsryggen slippe gulvet, eller å stramme nakken.",
    "Hold knærne bøyd 90 grader, eller hvil hodet i gulvet.",
    "Strekk bena skrått opp, og senk dem litt lavere.",
    "pilates hundred",
)

_SWIM = _d(
    "Ligg på magen med strake armer over hodet og strake bein. Pannen svever så vidt over gulvet.",
    [
        "Stram magen lett, så korsryggen ikke svaier.",
        "Løft armer og bein litt fra gulvet.",
        "Plask vekselvis med motsatt arm og bein i små, raske bevegelser.",
    ],
    "Ryggstrekkerne, setet og baksiden av skuldrene.",
    "Å kaste hodet bakover, eller å løfte bena så høyt at korsryggen klemmes.",
    "Løft bare armene, eller bare bena.",
    "Gjør flere runder, eller hold lenger.",
    "pilates swimming",
)

_CARRY = _d(
    "Stå oppreist med en tung manual eller kettlebell i hånden.",
    [
        "Stram magen og trekk skuldrene lett ned.",
        "Gå med rolige, korte steg uten å lene deg mot vekten.",
        "Snu og bytt hånd.",
    ],
    "Siden av magen motsatt vekten, og grepet.",
    "Å lene seg til siden, eller å la skulderen henge.",
    "Bruk lettere vekt eller kortere strekning.",
    "Bruk tyngre vekt eller lengre strekning.",
    "suitcase carry",
)

_COPENHAGEN = _d(
    "Ligg på siden med underarmen i gulvet. Det øverste beinet hviler på en benk, det "
    "nederste beinet ligger under benken.",
    [
        "Press det øverste beinet ned i benken og løft hoften opp til en rett linje.",
        "Det nederste beinet kan følge med opp mot benken.",
        "Hold, og senk kontrollert.",
    ],
    "Innsiden av låret på beinet som ligger på benken, og siden av magen.",
    "Å la hoften synke, eller å vri overkroppen.",
    "Kortere hold.",
    "Gå fra kne til ankel på benken.",
    "copenhagen adductor plank",
)

_RDL = _d(
    "Stå med føttene i hoftebreddes avstand og vekten foran lårene. Myke knær.",
    [
        "Skyv hoften rett bakover mens overkroppen lener seg fram med rett rygg.",
        "Hold vekten nær beina til du kjenner strekk bak på lårene.",
        "Press hoften fram og reis deg opp. Klem setet på toppen.",
    ],
    "Baksiden av lårene og setet. Ryggen skal kjennes stabil, ikke sliten.",
    "Å runde ryggen, eller å bøye knærne så mye at det blir en knebøy.",
    "Bruk lett vekt, eller øv med kosteskaft langs ryggen.",
    "Bruk tyngre vekt, eller gjør den på ett bein.",
    "romanian deadlift form",
)

_SQUAT = _d(
    "Stå med føttene litt bredere enn hoftene og en vekt inntil brystet.",
    [
        "Skyv hoften bak og ned som om du skal sette deg.",
        "Hold knærne i samme retning som tærne og brystet oppe.",
        "Press deg opp gjennom hele foten.",
    ],
    "Forsiden av lårene og setet.",
    "Å la knærne falle innover, eller å runde ryggen nederst.",
    "Sett deg ned på en benk, eller gjør den uten vekt.",
    "Bruk tyngre vekt, eller hold 2 sekunder nederst.",
    "goblet squat form",
)

_STEP_UP = _d(
    "Stå foran en stabil kasse eller benk med én fot oppå.",
    [
        "Len deg lett fram og press deg opp med hælen på foten som står oppe.",
        "Stå helt oppreist på toppen.",
        "Senk deg kontrollert ned på samme bein.",
    ],
    "Setet og forsiden av låret på beinet som står oppe.",
    "Å sparke fra med det nederste beinet, eller å la kneet falle innover.",
    "Bruk lavere kasse.",
    "Bruk høyere kasse, eller hold manualer.",
    "step up exercise",
)

_SPLIT = _d(
    "Stå i lang skrittstilling med vekten fordelt på begge bein.",
    [
        "Senk bakre kne rett ned mot gulvet med overkroppen oppreist.",
        "Fremre kne skal peke samme vei som tærne.",
        "Press deg opp gjennom fremre fot.",
    ],
    "Setet og forsiden av fremre lår.",
    "Å la fremre kne falle innover, eller å lene seg langt fram.",
    "Gå kortere ned, eller hold deg i noe.",
    "Hold manualer, eller sett bakre fot på en benk (bulgarsk utfall).",
    "split squat form",
)

_BAND_WALK = _d(
    "Strikk rundt knærne eller anklene. Stå med lett bøyde knær og hofter, i en halv knebøy.",
    [
        "Ta et rolig steg til siden med strikken stram hele tiden.",
        "Følg etter med den andre foten, men ikke helt inn.",
        "Gå like mange steg tilbake.",
    ],
    "Utsiden av setet.",
    "Å vippe overkroppen fra side til side, eller å la knærne falle innover.",
    "Bruk lettere strikk eller kortere steg.",
    "Bruk tyngre strikk, eller flytt strikken ned til føttene.",
    "lateral band walk",
)

_PLANK = _d(
    "Albuene rett under skuldrene, underarmene i gulvet og bena strake bak.",
    [
        "Stram mage og sete.",
        "Løft kroppen til en rett linje fra hode til hæler.",
        "Hold, og pust rolig.",
    ],
    "Magen.",
    "Å svaie i korsryggen, eller å løfte setet høyt.",
    "Stå på knærne.",
    "Hold lenger, eller løft ett bein.",
    "plank exercise form",
)

_BACK_EXT = _d(
    "Ligg på magen med hendene ved tinningene eller armene langs siden.",
    [
        "Stram setet lett.",
        "Løft brystet rolig fra gulvet med blikket ned.",
        "Hold kort, og senk ned igjen.",
    ],
    "Ryggstrekkerne langs ryggraden.",
    "Å kaste hodet bakover, eller å løfte så høyt at korsryggen klemmes.",
    "Ha armene langs siden, og løft bare litt.",
    "Hold armene strake fram.",
    "prone back extension",
)

DETAILS: Final[dict[str, dict[str, Any]]] = {
    # ------------------------------------------------------------- Nivå 1
    "hofteloft": _BRIDGE,
    "hofteloft_hold": _BRIDGE,
    "clamshell": _CLAMSHELL,
    "clamshell_strikk": _CLAMSHELL,
    "bird_dog": _BIRD_DOG,
    "bird_dog_c": _BIRD_DOG,
    "bird_dog_hold": _BIRD_DOG,
    "mageliggende_beinloft": _d(
        "Ligg på magen med en pute under hoften og pannen på hendene.",
        [
            "Stram magen lett.",
            "Løft ett strakt bein noen centimeter fra gulvet ved å klemme setet.",
            "Hold 2 sekunder, og senk rolig.",
        ],
        "Setet.",
        "Å løfte så høyt at korsryggen svaier, eller å vri hoften.",
        "Løft bare litt.",
        "Hold lenger, eller ta på en lett ankelvekt.",
        "prone hip extension",
    ),
    "mcgill_curl_up": _d(
        "Ligg på ryggen med ett kne bøyd og det andre beinet strakt. Hendene under "
        "korsryggen, så den beholder sin naturlige svai.",
        [
            "Stram magen lett.",
            "Løft hode og skuldre så vidt fra gulvet som én enhet, uten å bøye nakken.",
            "Hold 10 sekunder, pust rolig, og senk.",
            "Bytt bein halvveis.",
        ],
        "Magen, uten belastning i korsryggen.",
        "Å runde ryggen som i en sit-up, eller å dra i nakken.",
        "Løft bare hodet.",
        "Løft albuene litt fra gulvet, eller hold lenger.",
        "mcgill curl up",
    ),
    "sidebeinloft": _SIDE_LEG,
    "sideplanke_kne": _SIDE_PLANK,
    "sideplanke": _SIDE_PLANK,
    "dead_bug_hael": _DEAD_BUG,
    "dead_bug": _DEAD_BUG,
    "dead_bug_vekt": _DEAD_BUG,
    "reis_fra_stol": _d(
        "Sitt ytterst på en stol med føttene i hoftebreddes avstand og armene i kors.",
        [
            "Len overkroppen fram fra hofta med rett rygg.",
            "Press deg opp gjennom hælene til du står helt oppreist.",
            "Sett deg kontrollert ned igjen.",
        ],
        "Setet og forsiden av lårene.",
        "Å svinge overkroppen for å komme opp, eller å la knærne falle innover.",
        "Bruk en høyere stol, eller ta litt hjelp av armene.",
        "Sett deg langsommere ned, eller hold en vekt.",
        "sit to stand exercise",
    ),
    "puteklem": _d(
        "Ligg på ryggen med bøyde knær og en pute eller ball mellom knærne.",
        [
            "Klem knærne mot puten.",
            "Hold 5 sekunder.",
            "Slipp rolig.",
        ],
        "Innsiden av lårene.",
        "Å holde pusten, eller å løfte hoften.",
        "Klem lettere.",
        "Klem hardere, eller hold lenger.",
        "adductor squeeze exercise",
    ),
    "sidesteg_lett": _BAND_WALK,
    "sidesteg_strikk": _BAND_WALK,
    "monster_walk": _d(
        "Strikk rundt anklene eller føttene. Stå i halv knebøy med rett rygg.",
        [
            "Gå diagonalt fram med korte steg, og hold strikken stram.",
            "Gå like mange steg diagonalt bakover.",
            "Knærne peker samme vei som tærne hele veien.",
        ],
        "Utsiden av setet.",
        "Å la knærne falle innover, eller å reise seg opp underveis.",
        "Bruk lettere strikk.",
        "Bruk tyngre strikk, eller gå dypere ned.",
        "monster walk band",
    ),
    "brystloft": _BACK_EXT,
    "rygghev_gulv": _BACK_EXT,
    "pallof_lett": _PALLOF,
    "pallof_press": _PALLOF,
    "pallof_sidesteg": _PALLOF,
    "roing_strikk": _ROW,
    "armhevinger_benk": _PUSHUP,
    "armhevinger": _PUSHUP,
    "pull_apart": _d(
        "Stå oppreist og hold strikken foran brystet med strake armer i skulderhøyde.",
        [
            "Trekk skuldrene lett ned.",
            "Trekk strikken fra hverandre til hendene er ut til siden.",
            "Klem skulderbladene sammen, og slipp rolig tilbake.",
        ],
        "Bak på skuldrene og mellom skulderbladene.",
        "Å trekke skuldrene opp mot ørene, eller å svaie i korsryggen.",
        "Bruk lettere strikk, eller hold bredere grep.",
        "Bruk tyngre strikk, eller hold 2 sekunder ute.",
        "band pull apart",
    ),
    "veggengel": _d(
        "Stå med rygg, bakhode og sete mot veggen og føttene litt ut fra veggen. Armene "
        "bøyd 90 grader mot veggen, som «hendene opp».",
        [
            "Press korsryggen lett mot veggen.",
            "Skyv armene opp langs veggen så langt du klarer med kontakt.",
            "Før dem ned igjen.",
        ],
        "Mellom skulderbladene. Brystet åpnes.",
        "Å svaie i korsryggen for å nå lenger opp.",
        "Gjør det liggende på gulvet.",
        "Hold 2 sekunder øverst.",
        "wall angel exercise",
    ),
    "rask_gange": _d(
        "Gode sko, gjerne ute.",
        [
            "Gå så raskt at du blir litt andpusten, men fortsatt kan prate.",
            "Rett deg opp og la armene svinge.",
        ],
        "Pulsen går opp. Ryggen kjennes ofte bedre etterpå.",
        "Å gå i et tempo som gjør vondt i ryggen eller hofta.",
        "Gå roligere eller kortere.",
        "Gå i bakker, eller bruk vektvest når ryggen tåler det.",
        "brisk walking technique",
    ),
    # ------------------------------------------------------------- Nivå 2
    "ettbeins_hofteloft": _d(
        "Ligg på ryggen med ett kne bøyd og foten i gulvet. Det andre beinet er strakt "
        "eller bøyd i lufta.",
        [
            "Press hælen ned og klem setet.",
            "Løft hoften til en rett linje, og hold bekkenet vannrett.",
            "Senk rolig.",
        ],
        "Setet og baksiden av låret på beinet som står i gulvet.",
        "Å la hoften synke ned på den siden som ikke står i gulvet.",
        "Gjør vanlig hofteløft med begge føttene i gulvet.",
        "Legg skuldrene på en benk.",
        "single leg glute bridge",
    ),
    "splitt_kneboy": _SPLIT,
    "bulgarsk_utfall": _SPLIT,
    "rumensk_markloft": _RDL,
    "ettbeins_rdl": _d(
        "Stå på ett bein med myk kne og vekten i motsatt hånd.",
        [
            "Len overkroppen fram mens det frie beinet går bak, som en vippe.",
            "Hold ryggen rett og hoftene vannrette.",
            "Reis deg når du kjenner strekk bak på låret.",
        ],
        "Baksiden av låret og setet på standbeinet. Balansen trenes også.",
        "Å runde ryggen, eller å vri hoften opp mot taket.",
        "Ha tåa på det frie beinet lett i gulvet, eller hold deg i noe.",
        "Bruk tyngre vekt.",
        "single leg romanian deadlift",
    ),
    "step_up": _STEP_UP,
    "step_up_vekt": _STEP_UP,
    "planke": _PLANK,
    "kneloft_strikk": _d(
        "Stå oppreist med en strikk rundt føttene, og hold deg i noe for balansen.",
        [
            "Stram magen.",
            "Løft ett kne til hoftehøyde uten å lene deg bakover.",
            "Senk sakte, på 3 sekunder.",
        ],
        "Forsiden av hofta (hoftebøyeren).",
        "Å lene seg bakover, eller å slippe beinet ned fort.",
        "Gjør den uten strikk.",
        "Bruk tyngre strikk, eller hold 2 sekunder oppe.",
        "standing hip flexor march band",
    ),
    "koffertbaering": _CARRY,
    "koffertbaering_tung": _CARRY,
    "farmer_walk": _d(
        "Stå oppreist med en tung vekt i hver hånd.",
        [
            "Stram magen og trekk skuldrene lett ned og bak.",
            "Gå med rolige, korte steg.",
            "Sett vektene ned med rett rygg, som i et markløft.",
        ],
        "Hele kjernen, skuldrene og grepet.",
        "Å runde ryggen når du løfter vektene opp eller setter dem ned.",
        "Bruk lettere vekter.",
        "Bruk tyngre vekter eller lengre strekning.",
        "farmer walk exercise",
    ),
    "hip_thrust": _d(
        "Sitt på gulvet med skulderbladene mot en benk eller sofa. Bøyde knær, føttene "
        "flatt i gulvet.",
        [
            "Hold haken litt inn og stram magen.",
            "Press hælene ned og løft hoften til en rett linje fra knær til skuldre.",
            "Klem setet på toppen, og senk kontrollert.",
        ],
        "Setet.",
        "Å svaie i korsryggen på toppen, eller å kaste hodet bakover.",
        "Gjør vanlig hofteløft på gulvet.",
        "Legg vekt over hoftene, eller gjør den på ett bein.",
        "hip thrust form",
    ),
    "hip_thrust_vekt": _d(
        "Som hip thrust, med en vektstang, manual eller kettlebell over hoftene og gjerne "
        "en pute under.",
        [
            "Hold vekten stødig med hendene.",
            "Løft til rett linje og klem setet i 1 sekund.",
            "Senk kontrollert.",
        ],
        "Setet.",
        "Å svaie i korsryggen på toppen.",
        "Bruk lettere vekt.",
        "Bruk tyngre vekt.",
        "barbell hip thrust form",
    ),
    "copenhagen_kne": _COPENHAGEN,
    "copenhagen_lang": _COPENHAGEN,
    "goblet_benk": _SQUAT,
    "goblet_kneboy": _SQUAT,
    "roing_manual": _d(
        "Ett kne og én hånd på en benk, ryggen rett og vannrett. Manualen i den andre hånden.",
        [
            "Trekk manualen opp mot hoften med albuen inntil kroppen.",
            "Klem skulderbladet bakover på toppen.",
            "Senk rolig.",
        ],
        "Den store ryggmuskelen og mellom skulderbladene.",
        "Å vri overkroppen for å få vekten opp.",
        "Bruk lettere manual.",
        "Bruk tyngre manual, eller hold 1 sekund på toppen.",
        "one arm dumbbell row",
    ),
    "skulderpress": _d(
        "Stå med føttene i hoftebreddes avstand og manualene i skulderhøyde.",
        [
            "Stram mage og sete.",
            "Press manualene rett opp til armene er strake.",
            "Senk rolig til skuldrene.",
        ],
        "Skuldrene og baksiden av armene.",
        "Å svaie i korsryggen eller lene seg bakover når du presser.",
        "Sitt med ryggstøtte, eller bruk lettere vekt.",
        "Bruk tyngre vekt, eller press én arm om gangen.",
        "standing dumbbell shoulder press",
    ),
    "face_pull": _d(
        "Strikken festet i hodehøyde. Hold i hver ende med tommelen mot deg.",
        [
            "Trekk strikken mot ansiktet med albuene høyt og ut til siden.",
            "Drei hendene bakover til de er ved ørene.",
            "Slipp rolig fram.",
        ],
        "Bak på skuldrene og øvre rygg.",
        "Å lene seg bakover, eller å trekke med nakken.",
        "Bruk lettere strikk.",
        "Bruk tyngre strikk, eller hold 2 sekunder bakerst.",
        "face pull band",
    ),
    "intervaller_kort": _d(
        "Sykkel, ellipsemaskin eller romaskin. Varm opp i 5 minutter.",
        [
            "Kjør 1 minutt hardt, så du blir godt andpusten.",
            "Kjør 1 minutt rolig.",
            "Gjenta 6 ganger, og avslutt med 5 minutter rolig.",
        ],
        "Pust og puls. Beina kan bli slitne.",
        "Å bruke romaskin med rund rygg. Velg sykkel hvis ryggen er sår.",
        "Kortere harde drag, eller færre.",
        "Flere drag, eller hardere.",
        "interval training bike",
    ),
    # ------------------------------------------------------------- Nivå 3
    "markloft": _d(
        "Stå med føttene i hoftebreddes avstand og vekten midt over foten, tett inntil leggene.",
        [
            "Skyv hoften bak, bøy knærne og ta tak med rett rygg og brystet fram.",
            "Stram magen, pust inn og press gulvet bort til du står oppreist.",
            "Senk vekten ved å skyve hoften bak først, med vekten tett inntil beina.",
        ],
        "Setet, baksiden av lårene og ryggstrekkerne, som jobber for å holde ryggen rett.",
        "Å runde ryggen, eller å la vekten komme langt ut fra kroppen.",
        "Løft fra en forhøyning, eller bruk kettlebell.",
        "Øk vekten gradvis, rundt 2,5–5 kg om gangen.",
        "deadlift form beginner",
    ),
    "sideplanke_beinloft": _d(
        "Full sideplanke med albuen under skulderen og bena strake.",
        [
            "Hold hoften oppe i en rett linje.",
            "Løft det øverste beinet rolig opp og ned.",
            "Hold hoften helt stille hele veien.",
        ],
        "Siden av magen og utsiden av hofta på begge sider.",
        "Å la hoften synke når beinet løftes.",
        "Gjør vanlig sideplanke.",
        "Hold beinet oppe i 2 sekunder hver gang.",
        "side plank leg raise",
    ),
    "utrulling": _d(
        "Stå på knærne med et ab-hjul eller en treningsball foran deg.",
        [
            "Stram mage og sete.",
            "Rull rolig fram med rett rygg, bare så langt du klarer uten å svaie.",
            "Trekk deg tilbake med magen.",
        ],
        "Magen. Mye arbeid uten at ryggen bøyes.",
        "Å svaie i korsryggen, eller å løfte setet høyt når du ruller tilbake.",
        "Rull kortere, eller bruk ball.",
        "Rull lenger ut.",
        "ab wheel rollout from knees",
    ),
    "rygghev_benk": _d(
        "Ligg i en 45-graders rygghevbenk med hoftene mot puten og hælene festet.",
        [
            "Senk overkroppen med rett rygg ved å bøye i hofta.",
            "Løft opp til kroppen er en rett linje, og klem setet.",
            "Ikke svai forbi rett linje.",
        ],
        "Setet, baksiden av lårene og ryggstrekkerne.",
        "Å svaie bakover på toppen, eller å runde ryggen nederst.",
        "Gjør rygghev på gulvet.",
        "Hold en vektskive mot brystet.",
        "45 degree back extension",
    ),
    "hollow_hold": _d(
        "Ligg på ryggen med armene over hodet og bena strake.",
        [
            "Press korsryggen ned i gulvet.",
            "Løft skuldre, armer og bein litt fra gulvet, så kroppen blir som en båt.",
            "Hold, og pust rolig.",
        ],
        "Magen.",
        "Å la korsryggen slippe gulvet.",
        "Bøy knærne, eller ha armene langs siden.",
        "Senk bena lavere, eller hold lenger.",
        "hollow body hold",
    ),
    "nedtrekk": _d(
        "Heng i en stang med grepet litt bredere enn skuldrene, eller sitt i nedtrekksapparat.",
        [
            "Trekk skuldrene ned og bak først.",
            "Trekk brystet opp mot stanga, eller stanga ned mot brystet.",
            "Senk kontrollert til strake armer.",
        ],
        "Den store ryggmuskelen og armene.",
        "Å svinge med kroppen, eller å dra med nakken.",
        "Bruk strikk som hjelp, eller nedtrekk med lettere vekt.",
        "Senk langsommere, eller legg på vekt.",
        "pull up progression",
    ),
    "benkpress": _d(
        "Ligg på en benk med føttene i gulvet og skulderbladene trukket sammen.",
        [
            "Senk vekten kontrollert ned mot nedre del av brystet.",
            "Press opp igjen til strake armer.",
            "Behold kontakten med benken med sete og skuldre.",
        ],
        "Brystet, skuldrene og baksiden av armene.",
        "Å løfte setet fra benken, eller å sprette vekten av brystet.",
        "Gjør armhevinger, eller bruk manualer med lett vekt.",
        "Øk vekten gradvis.",
        "bench press form",
    ),
    "roing_bryststotte": _d(
        "Ligg med brystet mot en skrå benk og en manual i hver hånd.",
        [
            "Trekk albuene bakover og opp.",
            "Klem skulderbladene sammen.",
            "Senk rolig.",
        ],
        "Øvre rygg og mellom skulderbladene. Korsryggen hviler.",
        "Å løfte brystet fra benken for å få vekten opp.",
        "Bruk lettere manualer.",
        "Bruk tyngre manualer, eller hold 1 sekund på toppen.",
        "chest supported dumbbell row",
    ),
    "skulderpress_kne": _d(
        "Stå på ett kne med det andre beinet foran. Manualen i hånden på samme side som "
        "kneet i gulvet.",
        [
            "Stram setet på kne-siden, så du ikke svaier.",
            "Press manualen rett opp.",
            "Senk rolig.",
        ],
        "Skulderen og siden av magen.",
        "Å lene seg til siden eller bakover.",
        "Bruk lettere manual.",
        "Bruk tyngre manual.",
        "half kneeling single arm press",
    ),
    "intervaller_4x4": _d(
        "Løping, sykkel, bakkegange eller ski. Varm opp i 10 minutter.",
        [
            "Hold et tempo i 4 minutter der du bare klarer korte setninger.",
            "Ta 3 minutter rolig mellom dragene.",
            "Gjenta 4 ganger, og avslutt rolig.",
        ],
        "Pust og puls.",
        "Å starte for hardt, så de siste dragene blir mye tyngre.",
        "Bakkegange i stedet for løping, eller 3 drag.",
        "Litt raskere tempo, eller bakker.",
        "4x4 interval training",
    ),
    # ------------------------------------------------------------ Pilates
    "pust_bekkenvipp": _d(
        "Ligg på ryggen med bøyde knær og føttene i gulvet.",
        [
            "Pust inn mot sidene av ribbeina.",
            "Pust ut og vipp bekkenet så korsryggen så vidt presses mot gulvet.",
            "Pust inn og slipp tilbake.",
        ],
        "Dype magemuskler. Korsryggen blir varm og myk.",
        "Å presse hardt, eller å løfte hoften.",
        "Gjør mindre bevegelser.",
        "Hold 3 sekunder i hver stilling.",
        "pilates pelvic tilt breathing",
    ),
    "knefall": _d(
        "Ligg på ryggen med bøyde knær og føttene i gulvet.",
        [
            "Hold bekkenet stille og magen lett stram.",
            "Løft ett kne til 90 grader, og sett foten ned igjen.",
            "Bytt bein.",
        ],
        "Dype magemuskler, som holder bekkenet stille.",
        "Å la bekkenet vippe eller korsryggen svaie.",
        "Gjør mindre bevegelser.",
        "Løft begge bena til 90 grader, og senk dem vekselvis.",
        "pilates knee folds",
    ),
    "skulderbro_rull": _d(
        "Ligg på ryggen med bøyde knær, føttene i gulvet og armene langs siden.",
        [
            "Pust ut og rull bekkenet opp fra halebenet, en virvel om gangen.",
            "Stopp når du hviler på skulderbladene.",
            "Rull rolig ned igjen, virvel for virvel.",
        ],
        "Setet og baksiden av lårene. Ryggen beveger seg mykt.",
        "Å løfte alt på en gang, eller å gå så høyt at du svaier.",
        "Rull bare halvveis opp.",
        "Hold på toppen og løft ett bein (skulderbro med beinløft).",
        "pilates bridge spine articulation",
    ),
    "skulderbro_beinloft": _BRIDGE,
    "skulderbro_strakt": _BRIDGE,
    "side_kick_lett": _d(
        "Ligg på siden med hodet på armen og bena litt fram for kroppen.",
        [
            "Stram magen og løft det øverste beinet til hoftehøyde.",
            "Sving beinet rolig fram og tilbake.",
            "Hold overkroppen helt stille.",
        ],
        "Utsiden av hofta og setet.",
        "Å svaie når beinet går bak, eller å rulle overkroppen.",
        "Gjør kortere sving.",
        "Sving lenger, og hold på ytterpunktene.",
        "pilates side kick",
    ),
    "side_kick": _d(
        "Ligg på siden med hodet på armen og bena litt fram for kroppen.",
        [
            "Løft det øverste beinet til hoftehøyde.",
            "Spark rolig fram to ganger, og før beinet langt bak.",
            "Hold overkroppen stille.",
        ],
        "Utsiden av hofta, setet og siden av magen.",
        "Å svaie i korsryggen når beinet går bak.",
        "Gjør kortere sving.",
        "Gjør flere runder.",
        "pilates side kick series",
    ),
    "svomming_lett": _d(
        "Ligg på magen med pannen på et sammenbrettet håndkle og armene strake over hodet.",
        [
            "Stram magen lett.",
            "Løft armene vekselvis så vidt fra gulvet.",
            "Hold nakken lang.",
        ],
        "Bak på skuldrene og øvre rygg.",
        "Å løfte hodet, eller å svaie.",
        "Løft én arm om gangen sakte.",
        "Ta med bena også (svømming).",
        "pilates prone arm lifts",
    ),
    "svomming": _SWIM,
    "svomming_3": _SWIM,
    "barnestilling": _d(
        "Sitt på knærne med setet mot hælene.",
        [
            "Len overkroppen fram til pannen hviler mot gulvet eller en pute.",
            "Strekk armene fram, eller la dem ligge langs kroppen.",
            "Pust rolig inn mot korsryggen.",
        ],
        "Strekk og avslapning i korsryggen og hoftene.",
        "Å presse ned i en stilling som gjør vondt.",
        "Ha en pute mellom setet og hælene.",
        "Gå med hendene til den ene siden for strekk i siden.",
        "child's pose",
    ),
    "hundred_mod": _HUNDRED,
    "hundred": _HUNDRED,
    "enkelt_beinstrekk": _d(
        "Ligg på ryggen med hode og skuldre løftet og bena i 90 grader.",
        [
            "Trekk ett kne inn mot brystet med hendene.",
            "Strekk det andre beinet skrått opp.",
            "Bytt bein i rolig rytme.",
        ],
        "Magen.",
        "Å la korsryggen slippe gulvet, eller å dra i nakken.",
        "Strekk beinet høyere opp, eller hvil hodet.",
        "Senk beinet lavere.",
        "pilates single leg stretch",
    ),
    "dobbelt_beinstrekk": _d(
        "Ligg på ryggen med hode og skuldre løftet og knærne inn mot brystet.",
        [
            "Pust inn og strekk armer og bein ut samtidig.",
            "Pust ut, sirkle armene rundt og trekk knærne inn igjen.",
            "Hold korsryggen mot gulvet.",
        ],
        "Magen.",
        "Å strekke bena så lavt at korsryggen slipper.",
        "Strekk bena høyere opp.",
        "Strekk bena lavere.",
        "pilates double leg stretch",
    ),
    "svanen_lett": _d(
        "Ligg på magen med hendene under skuldrene og albuene inntil kroppen.",
        [
            "Stram magen lett.",
            "Løft brystet rolig med ryggmusklene, ikke ved å presse med armene.",
            "Senk rolig ned igjen.",
        ],
        "Ryggstrekkerne.",
        "Å kaste hodet bakover, eller å presse deg høyt opp med armene.",
        "Løft bare litt.",
        "Løft hendene fra gulvet.",
        "pilates swan prep",
    ),
    "leg_pull_front": _d(
        "Høy planke på strake armer, med hendene under skuldrene.",
        [
            "Stram mage og sete.",
            "Løft ett strakt bein litt opp, og senk det.",
            "Bytt bein, og hold hoften stille.",
        ],
        "Magen, setet og skuldrene.",
        "Å la hoften synke eller vri seg.",
        "Gjør vanlig planke.",
        "Hold beinet oppe i 2 sekunder.",
        "pilates leg pull front",
    ),
    "side_bend": _d(
        "Sitt på siden med støtte på én hånd og bena stablet.",
        [
            "Press deg opp i sideplanke med strak arm.",
            "Før den frie armen over hodet i en bue.",
            "Senk hoften kontrollert ned igjen.",
        ],
        "Siden av magen og skulderen.",
        "Å la skulderen synke inn.",
        "Gjør den fra kne.",
        "Gjør flere, og hold på toppen.",
        "pilates side bend",
    ),
    # ----------------------------------------------------- Daglig mobilitet
    "katt_ku": _d(
        "Stå på alle fire med hendene under skuldrene og knærne under hoftene.",
        [
            "Pust ut og rund ryggen opp mot taket med haken mot brystet.",
            "Pust inn og senk ryggen med blikket lett fram.",
            "Beveg deg rolig, bare så langt det kjennes greit.",
        ],
        "Myk bevegelse i hele ryggen.",
        "Å presse inn i smerte, eller å gå fort.",
        "Gjør mindre bevegelser.",
        "Hold et par sekunder i hver ytterstilling.",
        "cat cow stretch",
    ),
    "apen_bok": _d(
        "Ligg på siden med bøyde knær og armene strake fram, håndflatene mot hverandre.",
        [
            "Løft den øverste armen og åpne den bakover i en bue.",
            "Følg hånden med blikket.",
            "Før armen tilbake.",
        ],
        "Rotasjon og strekk i brystryggen og brystet.",
        "Å la knærne gli fra hverandre, eller å vri korsryggen.",
        "Åpne bare halvveis.",
        "Hold 3 sekunder åpent.",
        "open book stretch thoracic",
    ),
    "hofte_90_90": _d(
        "Sitt på gulvet med fremre bein bøyd 90 grader foran deg og bakre bein bøyd 90 "
        "grader ut til siden.",
        [
            "Sitt oppreist med rett rygg.",
            "Len deg rolig fram over fremre legg til du kjenner strekk.",
            "Hold og pust, og bytt side.",
        ],
        "Strekk i setet og hofta på fremre bein.",
        "Å runde ryggen for å komme lenger fram.",
        "Sitt på en pute.",
        "Len deg lenger fram, eller vri overkroppen mot bakre bein.",
        "90 90 hip stretch",
    ),
    "hoftehengsel": _d(
        "Stå med føttene i hoftebreddes avstand. Hold et kosteskaft langs ryggen så det "
        "ligger mot bakhodet, mellom skulderbladene og mot korsryggen.",
        [
            "Skyv hoften bakover med myke knær.",
            "Len overkroppen fram uten at skaftet slipper noen av de tre punktene.",
            "Press hoften fram og reis deg.",
        ],
        "Strekk bak på lårene. Det lærer deg å bøye i hofta i stedet for ryggen.",
        "Å runde ryggen, slik at skaftet slipper korsryggen eller bakhodet.",
        "Gå kortere ned.",
        "Gjør det på ett bein.",
        "hip hinge dowel drill",
    ),
    "gatur": _d(
        "Gode sko. Gjerne ute og i dagslys.",
        [
            "Gå i rolig til middels tempo.",
            "Rett deg opp og la armene svinge fritt.",
            "Registrer turen for å følge gåmålet.",
        ],
        "De fleste kjenner ryggen løsne under og etter turen.",
        "Å gå mye lenger enn vanlig på én gang. Øk gradvis.",
        "Gå 10 minutter, gjerne flere ganger om dagen.",
        "Gå lenger, raskere, i bakker, eller med vektvest.",
        "walking for back pain",
    ),
}


def details_for(key: str) -> dict[str, Any] | None:
    """Utfyllende beskrivelse for en standardøvelse, eller None for egne øvelser."""
    return DETAILS.get(key)


def details_text(key: str) -> str:
    """Beskrivelsen som ren tekst (til avkryssingslisten i Home Assistant)."""
    det = DETAILS.get(key)
    if det is None:
        return ""
    lines = [f"Utgangsstilling: {det['utgang']}", ""]
    lines += [f"{n}. {s}" for n, s in enumerate(det["steg"], 1)]
    lines += [
        "",
        f"Kjenn det i: {det['kjenn']}",
        f"Unngå: {det['feil']}",
        f"Lettere: {det['lettere']}",
        f"Tyngre: {det['tyngre']}",
    ]
    return "\n".join(lines)


def video_url(key: str, name: str) -> str:
    """Lenke til videosøk for øvelsen."""
    det = DETAILS.get(key)
    query = det["video"] if det else name
    return "https://www.youtube.com/results?search_query=" + query.replace(" ", "+")
