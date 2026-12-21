/*
 * Treningslogg – panel i sidemenyen i Home Assistant.
 *
 * Faner: I dag, Program, Grafer, Historikk, Innstillinger.
 * Henter alt via websocket («treningslogg/subscribe») og sender endringer
 * med «treningslogg/action». Ingen eksterne biblioteker.
 */

const LEVEL_LABEL = {
  niva_1: "Nivå 1 – nybegynner",
  niva_2: "Nivå 2 – videre",
  niva_3: "Nivå 3 – viderekommen",
};
const PROGRAM_TYPE_LABEL = {
  rygg_hofte: "Rygg og hofte (A–C)",
  komplett: "Komplett (A–D)",
};
const RATING_LABEL = {
  for_lett: "For lett",
  bra: "Bra – kjente det i musklene",
  tung: "Tung, men grei",
  for_tung: "For tung",
  vondt: "Gjorde vondt",
};
const REC = {
  kontakt_fysio: { label: "Kontakt fysioterapeut", icon: "mdi:doctor", tone: "critical" },
  ned_et_niva: { label: "Gå ned et nivå", icon: "mdi:stairs-down", tone: "warning" },
  ta_det_rolig: { label: "Ta det roligere i dag", icon: "mdi:sofa-outline", tone: "warning" },
  klar_for_neste_niva: { label: "Klar for neste nivå", icon: "mdi:stairs-up", tone: "good" },
  gjor_tyngre: { label: "Gjør øvelsene tyngre", icon: "mdi:arm-flex", tone: "good" },
  fortsett: { label: "Fortsett som nå", icon: "mdi:check-circle-outline", tone: "neutral" },
};
const REGION_LABEL = { rygg: "Korsrygg", hofte: "Hofter", stivhet: "Stivhet" };
const REGIONS = ["rygg", "hofte", "stivhet"];
const WEEKDAYS = [
  ["mon", "Man"], ["tue", "Tir"], ["wed", "Ons"], ["thu", "Tor"],
  ["fri", "Fre"], ["sat", "Lør"], ["sun", "Søn"],
];
const KINDS = {
  session: "Økter",
  walk: "Gåturer",
  checkin: "Smerte og stivhet",
  weight: "Vekt",
  activity: "Klokke",
};
const KIND_LOG = {
  session: "sessions", walk: "walks", checkin: "checkins", weight: "weights", activity: "activities",
};
const TABS = [
  ["idag", "I dag", "mdi:calendar-today"],
  ["program", "Program", "mdi:clipboard-list-outline"],
  ["grafer", "Grafer", "mdi:chart-line"],
  ["historikk", "Historikk", "mdi:history"],
  ["innstillinger", "Innstillinger", "mdi:cog-outline"],
];

const esc = (v) =>
  String(v ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);
const num = (v, d = 1) => (v === null || v === undefined || Number.isNaN(v) ? "–" : Number(v).toLocaleString("nb-NO", { maximumFractionDigits: d }));
const localDate = (iso) => new Date(iso);
const dayKey = (d) => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
const fmtDate = (iso, withTime = false) => {
  const d = localDate(iso);
  const date = d.toLocaleDateString("nb-NO", { weekday: "short", day: "numeric", month: "short", year: "numeric" });
  return withTime ? `${date} ${d.toLocaleTimeString("nb-NO", { hour: "2-digit", minute: "2-digit" })}` : date;
};
const shortDate = (d) => d.toLocaleDateString("nb-NO", { day: "numeric", month: "short" });
const isoWeek = (d) => {
  const t = new Date(Date.UTC(d.getFullYear(), d.getMonth(), d.getDate()));
  const day = t.getUTCDay() || 7;
  t.setUTCDate(t.getUTCDate() + 4 - day);
  const y = new Date(Date.UTC(t.getUTCFullYear(), 0, 1));
  return Math.ceil(((t - y) / 86400000 + 1) / 7);
};
const niceMax = (v) => {
  if (v <= 0) return 1;
  const p = 10 ** Math.floor(Math.log10(v));
  for (const m of [1, 2, 2.5, 4, 5, 10]) if (m * p >= v) return m * p;
  return 10 * p;
};
const mondayOf = (d) => {
  const m = new Date(d.getFullYear(), d.getMonth(), d.getDate());
  m.setDate(m.getDate() - ((m.getDay() + 6) % 7));
  return m;
};
const planLabel = (plan) => {
  if (plan === "mobilitet") return "Daglig mobilitet";
  const level = plan.slice(0, 6);
  const v = plan.slice(-1).toUpperCase();
  return `${LEVEL_LABEL[level].split(" – ")[0]} – økt ${v === "P" ? "P (pilates)" : v}`;
};

class TreningsloggPanel extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({ mode: "open" });
    this._tab = "idag";
    this._histKind = "session";
    this._plan = null;
    this._period = 90;
    this._editing = null;
    this._editEx = null;
    this._pendingRender = false;
    this.shadowRoot.addEventListener("click", (e) => this._onClick(e));
    this.shadowRoot.addEventListener("change", (e) => this._onChange(e));
    this.shadowRoot.addEventListener("input", (e) => this._onInput(e));
    this.shadowRoot.addEventListener("focusout", () => {
      if (this._pendingRender) setTimeout(() => this._maybeRender(), 0);
    });
  }

  set hass(hass) {
    const first = !this._hass;
    this._hass = hass;
    if (first) {
      this._render();
      this._subscribe();
    }
  }

  get hass() {
    return this._hass;
  }

  set narrow(value) {
    this._narrow = value;
    if (this._data) this._maybeRender();
  }

  set panel(value) {
    this._panel = value;
  }

  connectedCallback() {
    if (this._hass && !this._unsub) this._subscribe();
  }

  disconnectedCallback() {
    if (this._unsub) {
      this._unsub.then((u) => u && u()).catch(() => {});
      this._unsub = null;
    }
  }

  _subscribe() {
    if (this._unsub || !this._hass) return;
    this._unsub = this._hass.connection
      .subscribeMessage((msg) => {
        this._data = msg.data;
        if (this._data && !this._plan) this._plan = this._defaultPlan();
        this._maybeRender();
      }, { type: "treningslogg/subscribe" })
      .catch((err) => {
        this._error = err.message || String(err);
        this._unsub = null;
        this._render();
      });
  }

  _defaultPlan() {
    const t = this._data.today;
    if (t.variant) return `${this._data.settings.level}_${t.variant.toLowerCase()}`;
    return `${this._data.settings.level}_a`;
  }

  async _call(action, data = {}) {
    try {
      return await this._hass.callWS({ type: "treningslogg/action", action, data });
    } catch (err) {
      this._toast(err.message || String(err));
      return undefined;
    }
  }

  _toast(text) {
    const el = this.shadowRoot.querySelector(".toast");
    if (!el) return;
    el.textContent = text;
    el.classList.add("show");
    clearTimeout(this._toastTimer);
    this._toastTimer = setTimeout(() => el.classList.remove("show"), 4000);
  }

  _maybeRender() {
    const active = this.shadowRoot.activeElement;
    if (active && ["INPUT", "TEXTAREA", "SELECT"].includes(active.tagName) && active.type !== "checkbox" && active.type !== "range") {
      this._pendingRender = true;
      return;
    }
    this._pendingRender = false;
    this._render();
  }

  // ------------------------------------------------------------------ rendering

  _render() {
    const dark = !!(this._hass && this._hass.themes && this._hass.themes.darkMode);
    const scrollTop = this.shadowRoot.querySelector(".content")?.scrollTop ?? 0;
    let body;
    if (this._error) {
      body = `<div class="card"><h2>Fant ikke Treningslogg</h2><p>${esc(this._error)}</p>
        <p>Sjekk at integrasjonen er satt opp under Innstillinger → Enheter og tjenester.</p></div>`;
    } else if (!this._data) {
      body = `<div class="card muted">Laster …</div>`;
    } else {
      body = {
        idag: () => this._renderToday(),
        program: () => this._renderProgram(),
        grafer: () => this._renderCharts(),
        historikk: () => this._renderHistory(),
        innstillinger: () => this._renderSettings(),
      }[this._tab]();
    }
    this.shadowRoot.innerHTML = `
      <style>${this._css(dark)}</style>
      <div class="root ${dark ? "dark" : ""}">
        <header>
          <div class="toolbar">
            ${this._narrow ? `<button class="icon-btn" data-act="menu" aria-label="Meny"><ha-icon icon="mdi:menu"></ha-icon></button>` : ""}
            <div class="title">Treningslogg</div>
          </div>
          <nav class="tabs">
            ${TABS.map(([id, label, icon]) => `<button class="tab ${this._tab === id ? "active" : ""}" data-act="tab" data-tab="${id}">
              <ha-icon icon="${icon}"></ha-icon><span>${label}</span></button>`).join("")}
          </nav>
        </header>
        <main class="content">${body}</main>
        <div class="toast" role="status"></div>
      </div>`;
    const content = this.shadowRoot.querySelector(".content");
    if (content) content.scrollTop = scrollTop;
  }

  _css(dark) {
    const series = dark ? ["#338ced", "#e76624", "#00a888"] : ["#257de0", "#f47230", "#00b894"];
    return `
      :host { display:block; height:100%; background:var(--primary-background-color); color:var(--primary-text-color);
        font-family:var(--ha-font-family-body, Roboto, sans-serif); }
      .root { --s1:${series[0]}; --s2:${series[1]}; --s3:${series[2]};
        --good:${dark ? "#0aac23" : "#008a17"}; --warn:${dark ? "#d28e05" : "#b77d00"}; --crit:${dark ? "#eb6263" : "#d03b3c"};
        display:flex; flex-direction:column; height:100%; }
      header { background:var(--app-header-background-color, var(--primary-color)); color:var(--app-header-text-color, #fff);
        position:sticky; top:0; z-index:2; }
      .toolbar { display:flex; align-items:center; gap:8px; height:56px; padding:0 12px; }
      .title { font-size:20px; font-weight:500; }
      .tabs { display:flex; overflow-x:auto; gap:2px; padding:0 8px; scrollbar-width:none; }
      .tab { background:none; border:none; color:inherit; opacity:.75; padding:10px 12px; display:flex; align-items:center;
        gap:6px; border-bottom:3px solid transparent; cursor:pointer; font:inherit; white-space:nowrap; }
      .tab.active { opacity:1; border-bottom-color:currentColor; }
      .tab ha-icon { --mdc-icon-size:20px; }
      .content { flex:1; overflow-y:auto; padding:16px; box-sizing:border-box; }
      .grid { display:grid; grid-template-columns:repeat(auto-fill, minmax(320px, 1fr)); gap:16px; align-items:start; max-width:1400px; margin:0 auto; }
      .card { background:var(--card-background-color, #fff); border-radius:var(--ha-card-border-radius, 12px);
        border:1px solid var(--divider-color, rgba(0,0,0,.12)); padding:16px; box-sizing:border-box; min-width:0; }
      .card.wide { grid-column:1 / -1; }
      .grid.masonry { display:block; columns:3 330px; column-gap:16px; }
      .grid.masonry > .card { break-inside:avoid; margin-bottom:16px; display:block; width:100%; }
      h2 { font-size:17px; font-weight:500; margin:0 0 12px; display:flex; align-items:center; gap:8px; }
      h2 ha-icon { --mdc-icon-size:20px; color:var(--secondary-text-color); }
      h3 { font-size:14px; font-weight:500; margin:16px 0 8px; color:var(--secondary-text-color); }
      p { margin:6px 0; line-height:1.45; }
      .muted { color:var(--secondary-text-color); }
      .small { font-size:13px; }
      button.btn { background:var(--primary-color); color:var(--text-primary-color, #fff); border:none; border-radius:8px;
        padding:8px 14px; font:inherit; cursor:pointer; min-height:36px; }
      button.btn.secondary { background:transparent; color:var(--primary-color); border:1px solid var(--primary-color); }
      button.btn.danger { background:transparent; color:var(--crit); border:1px solid var(--crit); }
      button.btn:disabled { opacity:.5; cursor:default; }
      .icon-btn { background:none; border:none; color:inherit; cursor:pointer; padding:6px; border-radius:50%; display:inline-flex; }
      .icon-btn:hover { background:rgba(127,127,127,.15); }
      .link-btn { background:none; border:none; color:var(--primary-color); font:inherit; font-size:14px; cursor:pointer; padding:6px 8px; border-radius:6px; }
      .link-btn:hover { background:rgba(127,127,127,.12); }
      .link-btn.danger { color:var(--crit); }
      .link-btn:disabled { color:var(--disabled-text-color, #bbb); cursor:default; background:none; }
      .icon-btn ha-icon { --mdc-icon-size:20px; }
      .row { display:flex; gap:8px; align-items:center; flex-wrap:wrap; }
      .row.between { justify-content:space-between; }
      .chips { display:flex; flex-wrap:wrap; gap:6px; }
      .chip { border:1px solid var(--divider-color, #ccc); background:transparent; color:var(--primary-text-color); border-radius:16px;
        padding:6px 12px; font:inherit; font-size:14px; cursor:pointer; }
      .chip.on { background:var(--primary-color); border-color:var(--primary-color); color:var(--text-primary-color, #fff); }
      input[type=number], input[type=text], input[type=date], textarea, select { font:inherit; color:var(--primary-text-color);
        background:var(--card-background-color, #fff); border:1px solid var(--divider-color, #ccc); border-radius:8px; padding:7px 9px; box-sizing:border-box; }
      input[type=number] { width:90px; }
      textarea { width:100%; min-height:60px; resize:vertical; }
      input[type=range] { width:100%; accent-color:var(--primary-color); }
      label.field { display:flex; flex-direction:column; gap:4px; font-size:13px; color:var(--secondary-text-color); }
      .rec { border-left:6px solid var(--secondary-text-color); }
      .rec.good { border-left-color:var(--good); } .rec.warning { border-left-color:var(--warn); } .rec.critical { border-left-color:var(--crit); }
      .rec .head { display:flex; align-items:center; gap:10px; font-size:18px; font-weight:500; }
      .rec .head ha-icon { --mdc-icon-size:28px; }
      .list { list-style:none; margin:0; padding:0; }
      .list > li { border-bottom:1px solid var(--divider-color, #eee); padding:8px 0; }
      .list > li:last-child { border-bottom:none; }
      .ex { display:flex; align-items:flex-start; gap:10px; }
      .ex input[type=checkbox] { width:22px; height:22px; margin-top:1px; accent-color:var(--primary-color); flex:none; }
      .ex details { flex:1; min-width:0; }
      .ex summary { cursor:pointer; list-style:none; }
      .ex summary::-webkit-details-marker { display:none; }
      .ex .name { font-weight:500; }
      .ex.done .name { text-decoration:line-through; color:var(--secondary-text-color); }
      .ex .dose { color:var(--secondary-text-color); font-size:13px; }
      .ex .how { font-size:14px; margin-top:6px; color:var(--secondary-text-color); }
      .ex .more { font-weight:400; font-size:12px; color:var(--primary-color); margin-left:6px; white-space:nowrap; }
      .ex details[open] .more { display:none; }
      .howto { margin-top:8px; padding:10px 12px; border-radius:10px; background:rgba(127,127,127,.08); font-size:14px; }
      .howto .sec { margin:6px 0; }
      .howto b { font-weight:500; font-size:13px; color:var(--secondary-text-color); }
      .howto p { margin:2px 0 0; }
      .howto ol { margin:4px 0 0; padding-left:20px; }
      .howto li { margin:2px 0; }
      .howto .two { display:grid; grid-template-columns:1fr 1fr; gap:10px; }
      .video { display:inline-block; margin-top:8px; font-size:14px; }
      .stats { display:grid; grid-template-columns:repeat(auto-fill, minmax(130px, 1fr)); gap:10px; }
      .stat { background:rgba(127,127,127,.08); border-radius:10px; padding:10px; }
      .stat .v { font-size:22px; font-weight:500; }
      .stat .l { font-size:12px; color:var(--secondary-text-color); }
      .bar { height:8px; background:rgba(127,127,127,.18); border-radius:4px; overflow:hidden; margin-top:6px; }
      .bar > span { display:block; height:100%; background:var(--primary-color); border-radius:4px; }
      .slider { margin:10px 0; }
      .slider .row { justify-content:space-between; }
      .slider .val { font-weight:500; min-width:2ch; text-align:right; }
      .scale { font-size:12px; color:var(--secondary-text-color); }
      table { width:100%; border-collapse:collapse; font-size:14px; }
      th, td { text-align:left; padding:7px 6px; border-bottom:1px solid var(--divider-color, #eee); vertical-align:top; }
      th { color:var(--secondary-text-color); font-weight:500; font-size:12px; }
      td.actions { white-space:nowrap; text-align:right; }
      .table-wrap { overflow-x:auto; }
      .week { display:grid; grid-template-columns:repeat(7, 1fr); gap:4px; }
      .day { border-radius:8px; padding:6px 4px; text-align:center; background:rgba(127,127,127,.08); font-size:12px; min-width:0; }
      .day.today { outline:2px solid var(--primary-color); }
      .day .d { color:var(--secondary-text-color); }
      .day .s { font-size:18px; font-weight:500; margin:2px 0; }
      .day .t { overflow:hidden; text-overflow:ellipsis; white-space:nowrap; }
      .legend { display:flex; gap:14px; flex-wrap:wrap; font-size:13px; margin-bottom:6px; color:var(--primary-text-color); }
      .legend span::before { content:""; display:inline-block; width:12px; height:3px; border-radius:2px; background:var(--c); margin-right:6px; vertical-align:middle; }
      svg.chart { width:100%; height:auto; display:block; overflow:visible; }
      svg.chart text { fill:var(--secondary-text-color); font-size:11px; font-family:inherit; }
      svg.chart .grid { stroke:var(--divider-color, #ddd); stroke-width:1; }
      svg.chart text.halo { fill:var(--primary-text-color); paint-order:stroke; stroke:var(--card-background-color, #fff); stroke-width:4px; stroke-linejoin:round; }
      svg.chart .goal { stroke:var(--secondary-text-color); stroke-width:1.5; stroke-dasharray:4 4; }
      svg.chart .hit:hover + .dot, svg.chart .dot:hover { r:6; }
      svg.chart rect.barm:hover { opacity:.8; }
      .empty { color:var(--secondary-text-color); font-size:14px; padding:20px 0; text-align:center; }
      .form { display:flex; flex-wrap:wrap; gap:10px; align-items:flex-end; margin-top:8px; }
      .edit-ex { display:flex; flex-direction:column; gap:8px; margin-top:8px; }
      .edit-ex input[type=text] { width:100%; }
      .toast { position:fixed; left:50%; bottom:24px; transform:translateX(-50%) translateY(120px); background:#323232; color:#fff;
        padding:10px 16px; border-radius:8px; transition:transform .25s; max-width:90%; z-index:5; font-size:14px; }
      .toast.show { transform:translateX(-50%) translateY(0); }
      a { color:var(--primary-color); }
      @media (max-width:600px) { .content { padding:10px; } .tab ha-icon { display:none; } .tab { padding:10px 10px; font-size:14px; } }
    `;
  }

  // ---------------------------------------------------------------- I dag

  _renderToday() {
    const d = this._data;
    const t = d.today;
    const s = d.stats;
    const rec = REC[d.recommendation.state] || REC.fortsett;
    const doneCount = t.session.filter((e) => e.done).length;
    const mobDone = t.mobility.filter((e) => e.done).length;
    const choiceLabel = (c) => (c === "hvile" ? "Hvile" : c === "p" ? "Pilates" : `Økt ${c.toUpperCase()}`);
    const walk = s.walk || {};
    return `<div class="grid masonry">
      <div class="card rec ${rec.tone}">
        <div class="head"><ha-icon icon="${rec.icon}"></ha-icon>${esc(rec.label)}</div>
        <p>${esc(d.recommendation.reason)}</p>
        <div class="stats" style="margin-top:12px">
          ${this._stat(`${s.sessions_week} / ${d.settings.weekly_goal}`, "Økter denne uka")}
          ${this._stat(`${s.walk_minutes_week} / ${d.settings.walk_goal}`, "Gåminutter uka")}
          ${this._stat(num(s.pain_avg_7), "Plager snitt 7 d")}
          ${this._stat(s.mobility_streak, "Mobilitet på rad")}
        </div>
      </div>

      <div class="card">
        <h2><ha-icon icon="mdi:clipboard-pulse-outline"></ha-icon>Daglig sjekk ${s.checked_in_today ? `<span class="muted small">· registrert i dag</span>` : ""}</h2>
        <div class="scale">0 ingenting · 1–3 lett ubehag · 4–6 tydelig vondt · 7–10 sterke smerter</div>
        ${REGIONS.map((r) => {
          const v = s.latest[r] ?? 0;
          return `<div class="slider"><div class="row"><span>${REGION_LABEL[r]}</span><span class="val" id="val-${r}">${s.latest[r] ?? "–"}</span></div>
            <input type="range" min="0" max="10" step="1" value="${v}" data-change="checkin" data-region="${r}" aria-label="${REGION_LABEL[r]}"></div>`;
        }).join("")}
        <p class="muted small">Flytt glideren for å registrere dagens verdi.</p>
      </div>

      <div class="card">
        <div class="row between"><h2><ha-icon icon="mdi:dumbbell"></ha-icon>${esc(t.title || "Hviledag")}</h2>
          <span class="muted small">${t.session.length ? `${doneCount} / ${t.session.length}` : ""}</span></div>
        <div class="chips" style="margin-bottom:10px">
          ${t.choices.map((c) => `<button class="chip ${t.choice === c ? "on" : ""}" data-act="choose" data-choice="${c}" ${t.logged ? "disabled" : ""}>${choiceLabel(c)}</button>`).join("")}
        </div>
        ${t.session.length ? this._exerciseList(t.session, "okt") : `<p class="muted">Hviledag: gjør mobiliteten og gå en tur. Velg en økt over hvis du vil trene likevel.</p>`}
        <div class="row" style="margin-top:12px">
          ${t.logged ? `<span class="muted">✓ Økta er registrert</span>` : t.session.length ? `<button class="btn" data-act="complete">Fullfør økt</button>` : ""}
          ${t.logged || doneCount ? `<button class="btn secondary" data-act="reset">Nullstill</button>` : ""}
        </div>
        <h3>Hvordan var økta?</h3>
        <div class="chips">
          ${Object.entries(RATING_LABEL).map(([k, l]) => `<button class="chip ${t.rating === k ? "on" : ""}" data-act="rate" data-rating="${k}">${l}</button>`).join("")}
        </div>
        <div style="margin-top:10px"><textarea id="note" placeholder="Notat, f.eks. «kjente det godt i setet»">${esc(t.note)}</textarea>
          <div class="row" style="margin-top:6px"><button class="btn secondary" data-act="save-note">Lagre notat</button></div></div>
      </div>

      <div class="card">
        <div class="row between"><h2><ha-icon icon="mdi:yoga"></ha-icon>Daglig mobilitet</h2>
          <span class="muted small">${mobDone} / ${t.mobility.length}</span></div>
        ${this._exerciseList(t.mobility, "mobilitet")}
      </div>

      <div class="card">
        <h2><ha-icon icon="mdi:walk"></ha-icon>Gåing</h2>
        <div class="row between"><span>${s.walk_minutes_week} av ${d.settings.walk_goal} min denne uka</span>
          <span class="muted small">${walk.turer ?? 0} turer${walk.turer_med_vest ? `, ${walk.turer_med_vest} med vest` : ""}</span></div>
        <div class="bar"><span style="width:${Math.min(100, (100 * s.walk_minutes_week) / Math.max(1, d.settings.walk_goal))}%"></span></div>
        <div class="form">
          <label class="field">Minutter<input type="number" id="walk-min" min="1" max="600" value="30"></label>
          <label class="field">Vektvest (kg)<input type="number" id="walk-vest" min="0" max="40" step="0.5" value="${d.settings.vest_kg}"></label>
          <button class="btn" data-act="log-walk">Registrer tur</button>
        </div>
        ${walk.vest_start_kg !== undefined ? `<p class="muted small">Vektvest: start med rundt ${num(walk.vest_start_kg)} kg, og gå ikke over ${num(walk.vest_maks_kg)} kg før ryggen har tålt det i flere uker.</p>` : ""}
        <div class="stats" style="margin-top:10px">
          ${this._stat(num(s.steps_today, 0), "Skritt i dag")}
          ${this._stat(num(s.steps_avg_7, 0), "Snitt 7 dager")}
          ${this._stat(s.active_minutes_week, "Aktive min uka")}
        </div>
      </div>

      <div class="card">
        <h2><ha-icon icon="mdi:scale-bathroom"></ha-icon>Vekt</h2>
        <div class="stats">
          ${this._stat(s.latest_weight !== null ? `${num(s.latest_weight)} kg` : "–", "Siste")}
          ${this._stat(s.weight_change_30 !== null ? `${s.weight_change_30 > 0 ? "+" : ""}${num(s.weight_change_30)} kg` : "–", "Endring 30 d")}
        </div>
        <div class="form"><label class="field">Vekt (kg)<input type="number" id="weight" min="30" max="250" step="0.1" value="${s.latest_weight ?? ""}"></label>
          <button class="btn" data-act="log-weight">Lagre</button></div>
      </div>
    </div>`;
  }

  _stat(value, label) {
    return `<div class="stat"><div class="v">${esc(value)}</div><div class="l">${esc(label)}</div></div>`;
  }

  _exerciseList(items, list) {
    return `<ul class="list">${items.map((e) => `<li><div class="ex ${e.done ? "done" : ""}">
      <input type="checkbox" ${e.done ? "checked" : ""} data-change="check" data-list="${list}" data-key="${esc(e.key)}" aria-label="${esc(e.name)}">
      <details><summary><div class="name">${esc(e.name)} <span class="more">Slik gjør du den</span></div><div class="dose">${esc(e.dose)}</div></summary>
      ${this._howTo(e)}</details></div></li>`).join("")}</ul>`;
  }

  _howTo(e) {
    const d = e.details;
    let html = e.how ? `<div class="how">${esc(e.how)}</div>` : "";
    if (d) {
      html += `<div class="howto">
        <div class="sec"><b>Utgangsstilling</b><p>${esc(d.utgang)}</p></div>
        <div class="sec"><b>Utførelse</b><ol>${d.steg.map((x) => `<li>${esc(x)}</li>`).join("")}</ol></div>
        <div class="sec"><b>Kjenn det i</b><p>${esc(d.kjenn)}</p></div>
        <div class="sec"><b>Unngå</b><p>${esc(d.feil)}</p></div>
        <div class="two"><div class="sec"><b>Lettere</b><p>${esc(d.lettere)}</p></div>
          <div class="sec"><b>Tyngre</b><p>${esc(d.tyngre)}</p></div></div>
      </div>`;
    }
    if (e.video) html += `<a class="video" href="${esc(e.video)}" target="_blank" rel="noopener">Se video av øvelsen (søk på YouTube)</a>`;
    return html;
  }

  // -------------------------------------------------------------- Program

  _renderProgram() {
    const d = this._data;
    const st = d.settings;
    const plan = this._plan;
    const exercises = d.programs[plan] || [];
    return `<div class="grid">
      <div class="card">
        <h2><ha-icon icon="mdi:stairs-up"></ha-icon>Nivå og program</h2>
        <h3>Nivå</h3>
        <div class="chips">${d.meta.levels.map((l) => `<button class="chip ${st.level === l ? "on" : ""}" data-act="level" data-level="${l}">${LEVEL_LABEL[l]}</button>`).join("")}</div>
        <h3>Programtype</h3>
        <div class="chips">${d.meta.program_types.map((p) => `<button class="chip ${st.program_type === p ? "on" : ""}" data-act="ptype" data-ptype="${p}">${PROGRAM_TYPE_LABEL[p]}</button>`).join("")}
          <button class="chip ${st.pilates ? "on" : ""}" data-act="pilates">Pilates i rundgangen</button></div>
        <h3>Treningsdager</h3>
        <div class="chips">${WEEKDAYS.map(([c, l]) => `<button class="chip ${st.training_days.includes(c) ? "on" : ""}" data-act="day" data-day="${c}">${l}</button>`).join("")}</div>
        <p class="muted small">Øktene går på rundgang over dagene og fortsetter fra uke til uke. Nivå 1 tåler 3–6 dager, nivå 2 3–5 og nivå 3 3–4.</p>
        <div class="form">
          <label class="field">Ukemål økter<input type="number" id="goal" min="1" max="7" value="${st.weekly_goal}"></label>
          <label class="field">Ukemål gåing (min)<input type="number" id="walk-goal" min="10" max="1000" step="10" value="${st.walk_goal}"></label>
          <button class="btn secondary" data-act="save-goals">Lagre mål</button>
        </div>
      </div>

      <div class="card">
        <h2><ha-icon icon="mdi:calendar-week"></ha-icon>Denne uka</h2>
        <div class="week">${d.week_plan.map((w) => `<div class="day ${w.today ? "today" : ""}" title="${esc(w.title || "Hvile – mobilitet og gåtur")}">
          <div class="d">${esc(w.day.slice(0, 3))}</div><div class="s">${w.variant ? esc(w.variant) : "–"}</div>
          <div class="t">${esc(w.title || "Hvile")}</div></div>`).join("")}</div>
        <ul class="list" style="margin-top:10px">${d.week_plan.filter((w) => w.variant).map((w) => `<li><b>${esc(w.day[0].toUpperCase() + w.day.slice(1))}:</b> Økt ${esc(w.variant)} – ${esc(w.title)}</li>`).join("")}</ul>
      </div>

      <div class="card wide">
        <div class="row between"><h2><ha-icon icon="mdi:format-list-checks"></ha-icon>Øvelser</h2>
          <select data-change="plan" aria-label="Velg økt">${d.meta.plans.map((p) => `<option value="${p}" ${p === plan ? "selected" : ""}>${planLabel(p)}</option>`).join("")}</select></div>
        <ul class="list">${exercises.map((e, i) => this._exerciseEditRow(plan, e, i, exercises)).join("") || `<li class="empty">Ingen øvelser.</li>`}</ul>
        <h3>Legg til øvelse i ${esc(planLabel(plan))}</h3>
        <div class="edit-ex">
          <input type="text" id="new-name" placeholder="Navn, f.eks. Hip thrust">
          <input type="text" id="new-dose" placeholder="Sett og reps, f.eks. 3 × 10">
          <textarea id="new-how" placeholder="Slik gjør du den"></textarea>
          <div class="row"><button class="btn" data-act="ex-add">Legg til</button>
            <button class="btn danger" data-act="ex-reset" style="margin-left:auto">Gjenopprett standardøvelser</button></div>
        </div>
      </div>
    </div>`;
  }

  _exerciseEditRow(plan, e, i, all) {
    const id = `${plan}:${e.key}`;
    if (this._editEx === id) {
      return `<li><div class="edit-ex">
        <input type="text" id="ed-name" value="${esc(e.name)}" aria-label="Navn">
        <input type="text" id="ed-dose" value="${esc(e.dose)}" aria-label="Sett og reps">
        <textarea id="ed-how" aria-label="Slik gjør du den">${esc(e.how)}</textarea>
        <div class="row"><button class="btn" data-act="ex-save" data-key="${esc(e.key)}">Lagre</button>
          <button class="btn secondary" data-act="ex-cancel">Avbryt</button></div></div></li>`;
    }
    return `<li><div class="row between">
      <div style="min-width:0;flex:1"><div><b>${esc(e.name)}</b> <span class="muted small">${esc(e.dose)}</span></div>
        ${e.how ? `<div class="muted small">${esc(e.how)}</div>` : ""}</div>
      <div class="row" style="flex:none">
        <button class="link-btn" title="Flytt opp" aria-label="Flytt opp" data-act="ex-move" data-key="${esc(e.key)}" ${i === 0 ? "disabled" : ""}>↑</button>
        <button class="link-btn" title="Flytt ned" aria-label="Flytt ned" data-act="ex-move" data-key="${esc(e.key)}" data-down="1" ${i === all.length - 1 ? "disabled" : ""}>↓</button>
        <button class="link-btn" data-act="ex-edit" data-key="${esc(e.key)}">Endre</button>
        <button class="link-btn danger" data-act="ex-remove" data-key="${esc(e.key)}">Slett</button>
      </div></div></li>`;
  }

  // --------------------------------------------------------------- Grafer

  _renderCharts() {
    const d = this._data;
    const days = this._period;
    const now = new Date();
    const start = new Date(now.getFullYear(), now.getMonth(), now.getDate() - days + 1);
    const inRange = (iso) => localDate(iso) >= start;

    // Vekt
    const weights = d.logs.weights.filter((w) => inRange(w.time)).map((w) => ({ x: localDate(w.time), y: w.kg }));

    // Smerte og stivhet: glidende snitt over 7 dager (viser trenden)
    const perDay = {};
    for (const c of d.logs.checkins) {
      const k = `${c.region}|${dayKey(localDate(c.time))}`;
      (perDay[k] ||= []).push(c.value);
    }
    const painSeries = REGIONS.map((r, i) => {
      const points = [];
      for (let t = new Date(start); t <= now; t.setDate(t.getDate() + 1)) {
        const vals = [];
        for (let back = 0; back < 7; back++) {
          const day = new Date(t.getFullYear(), t.getMonth(), t.getDate() - back);
          vals.push(...(perDay[`${r}|${dayKey(day)}`] || []));
        }
        if (perDay[`${r}|${dayKey(t)}`] && vals.length) {
          points.push({ x: new Date(t.getFullYear(), t.getMonth(), t.getDate(), 12), y: vals.reduce((a, b) => a + b, 0) / vals.length });
        }
      }
      return { name: REGION_LABEL[r], color: `var(--s${i + 1})`, points };
    });

    // Per uke
    const weeks = Math.min(52, Math.max(4, Math.ceil(days / 7)));
    const firstMonday = mondayOf(now);
    firstMonday.setDate(firstMonday.getDate() - 7 * (weeks - 1));
    const weekIdx = (iso) => Math.floor((mondayOf(localDate(iso)) - firstMonday) / (7 * 86400000) + 0.01);
    const weekBars = (entries, value) => {
      const bars = Array.from({ length: weeks }, (_, i) => {
        const m = new Date(firstMonday); m.setDate(m.getDate() + 7 * i);
        return { label: `u${isoWeek(m)}`, value: 0, title: `Uke ${isoWeek(m)}` };
      });
      for (const e of entries) {
        const i = weekIdx(e.time);
        if (i >= 0 && i < weeks) bars[i].value += value(e);
      }
      return bars;
    };
    const sessionBars = weekBars(d.logs.sessions, () => 1);
    sessionBars.forEach((b) => (b.title = `${b.title}: ${b.value} økter`));
    const walkBars = weekBars(d.logs.walks, (w) => w.minutes);
    walkBars.forEach((b) => (b.title = `${b.title}: ${b.value} min`));

    // Skritt per dag
    const stepDays = Math.min(days, 60);
    const stepBars = Array.from({ length: stepDays }, (_, i) => {
      const day = new Date(now.getFullYear(), now.getMonth(), now.getDate() - stepDays + 1 + i);
      const v = d.logs.steps_days[dayKey(day)] || 0;
      return { label: i % Math.ceil(stepDays / 6) === 0 ? shortDate(day) : "", value: v, title: `${shortDate(day)}: ${v.toLocaleString("nb-NO")} skritt` };
    });

    // Vurderinger
    const ratingCounts = Object.keys(RATING_LABEL).map((k) => ({
      label: RATING_LABEL[k], value: d.logs.sessions.filter((s) => s.rating === k && inRange(s.time)).length,
    }));

    return `<div class="row" style="margin:0 auto 12px; max-width:1400px">
        <span class="muted">Periode:</span>
        <div class="chips">${[[30, "30 dager"], [90, "90 dager"], [365, "1 år"]].map(([v, l]) => `<button class="chip ${this._period === v ? "on" : ""}" data-act="period" data-days="${v}">${l}</button>`).join("")}</div>
      </div>
      <div class="grid">
      <div class="card"><h2><ha-icon icon="mdi:clipboard-pulse-outline"></ha-icon>Smerte og stivhet</h2><p class="muted small">Snitt siste 7 dager, 0–10.</p>
        <div class="legend">${painSeries.map((s) => `<span style="--c:${s.color}">${s.name}</span>`).join("")}</div>
        ${this._lineChart(painSeries, { yMin: 0, yMax: 10, start, end: now, unit: "" })}</div>
      <div class="card"><h2><ha-icon icon="mdi:scale-bathroom"></ha-icon>Vekt</h2>
        ${this._lineChart([{ name: "Vekt", color: "var(--s1)", points: weights }], { start, end: now, unit: " kg", pad: 1 })}</div>
      <div class="card"><h2><ha-icon icon="mdi:dumbbell"></ha-icon>Økter per uke</h2>
        ${this._barChart(sessionBars, { goal: d.settings.weekly_goal, goalLabel: "Ukemål" })}</div>
      <div class="card"><h2><ha-icon icon="mdi:walk"></ha-icon>Gåing per uke (min)</h2>
        ${this._barChart(walkBars, { goal: d.settings.walk_goal, goalLabel: "Gåmål" })}</div>
      <div class="card"><h2><ha-icon icon="mdi:shoe-print"></ha-icon>Skritt per dag</h2>
        ${this._barChart(stepBars, {})}</div>
      <div class="card"><h2><ha-icon icon="mdi:emoticon-outline"></ha-icon>Hvordan øktene kjentes</h2>
        ${this._hBars(ratingCounts)}</div>
    </div>`;
  }

  _lineChart(series, { yMin, yMax, start, end, unit = "", pad = 0 }) {
    const pts = series.flatMap((s) => s.points);
    if (!pts.length) return `<div class="empty">Ingen data i perioden ennå.</div>`;
    const W = 420, H = 200, L = 32, R = 8, T = 12, B = 24;
    let lo = yMin ?? Math.min(...pts.map((p) => p.y)) - pad;
    let hi = yMax ?? Math.max(...pts.map((p) => p.y)) + pad;
    if (hi - lo < 1) { hi += 0.5; lo -= 0.5; }
    const x0 = start.getTime(), x1 = Math.max(end.getTime(), x0 + 86400000);
    const X = (d) => L + ((d.getTime() - x0) / (x1 - x0)) * (W - L - R);
    const Y = (v) => T + (1 - (v - lo) / (hi - lo)) * (H - T - B);
    const ticks = Array.from({ length: 5 }, (_, i) => lo + ((hi - lo) * i) / 4);
    const xt = [start, new Date((x0 + x1) / 2), end];
    let svg = `<svg class="chart" viewBox="0 0 ${W} ${H}" role="img">`;
    svg += ticks.map((v) => `<line class="grid" x1="${L}" x2="${W - R}" y1="${Y(v)}" y2="${Y(v)}"/><text x="${L - 6}" y="${Y(v) + 4}" text-anchor="end">${num(v, hi - lo < 5 ? 1 : 0)}</text>`).join("");
    svg += xt.map((d, i) => `<text x="${X(d)}" y="${H - 6}" text-anchor="${["start", "middle", "end"][i]}">${shortDate(d)}</text>`).join("");
    for (const s of series) {
      if (!s.points.length) continue;
      const path = s.points.map((p, i) => `${i ? "L" : "M"}${X(p.x).toFixed(1)},${Y(p.y).toFixed(1)}`).join("");
      svg += `<path d="${path}" fill="none" stroke="${s.color}" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"/>`;
      const few = s.points.length <= 40;
      svg += s.points.map((p) => `<circle class="dot" cx="${X(p.x).toFixed(1)}" cy="${Y(p.y).toFixed(1)}" r="${few ? 4 : 6}"
        fill="${few ? s.color : "transparent"}" stroke="${few ? "var(--card-background-color,#fff)" : "none"}" stroke-width="2">
        <title>${esc(s.name)} ${shortDate(p.x)}: ${num(p.y)}${unit}</title></circle>`).join("");
    }
    return `${svg}</svg>`;
  }

  _barChart(bars, { goal, goalLabel }) {
    if (!bars.some((b) => b.value > 0)) return `<div class="empty">Ingen data i perioden ennå.</div>`;
    const W = 420, H = 180, L = 32, R = 8, T = 16, B = 24;
    const hi = niceMax(Math.max(goal || 0, ...bars.map((b) => b.value)) * 1.05);
    const Y = (v) => T + (1 - v / hi) * (H - T - B);
    const step = (W - L - R) / bars.length;
    const bw = Math.max(2, step - 2);
    const ticks = [0, hi / 2, hi];
    let svg = `<svg class="chart" viewBox="0 0 ${W} ${H}" role="img">`;
    svg += ticks.map((v) => `<line class="grid" x1="${L}" x2="${W - R}" y1="${Y(v)}" y2="${Y(v)}"/><text x="${L - 6}" y="${Y(v) + 4}" text-anchor="end">${num(v, 0)}</text>`).join("");
    svg += bars.map((b, i) => {
      const x = L + i * step + 1;
      const h = Math.max(0, Y(0) - Y(b.value));
      const r = Math.min(4, bw / 2, h);
      return `<g><rect class="barm" x="${x.toFixed(1)}" y="${Y(b.value).toFixed(1)}" width="${bw.toFixed(1)}" height="${h.toFixed(1)}" rx="${r}" fill="var(--s1)"><title>${esc(b.title || `${b.label}: ${b.value}`)}</title></rect>
        ${b.label ? `<text x="${(x + bw / 2).toFixed(1)}" y="${H - 6}" text-anchor="middle">${esc(b.label)}</text>` : ""}</g>`;
    }).join("");
    if (goal) svg += `<line class="goal" x1="${L}" x2="${W - R}" y1="${Y(goal)}" y2="${Y(goal)}"/><text class="halo" x="${W - R}" y="${Y(goal) - 4}" text-anchor="end">${esc(goalLabel)} ${num(goal, 0)}</text>`;
    return `${svg}</svg>`;
  }

  _hBars(items) {
    const max = Math.max(1, ...items.map((i) => i.value));
    if (!items.some((i) => i.value)) return `<div class="empty">Ingen vurderte økter i perioden ennå.</div>`;
    return items.map((i) => `<div style="margin:8px 0"><div class="row between small"><span>${esc(i.label)}</span><b>${i.value}</b></div>
      <div class="bar"><span style="width:${(100 * i.value) / max}%;background:var(--s1)"></span></div></div>`).join("");
  }

  // ------------------------------------------------------------ Historikk

  _renderHistory() {
    const d = this._data;
    const kind = this._histKind;
    const rows = [...d.logs[KIND_LOG[kind]]].reverse();
    const head = {
      session: ["Dato", "Nivå", "Økt", "Vurdering", "Notat"],
      walk: ["Dato", "Minutter", "Vest (kg)", "Kilde"],
      checkin: ["Dato", "Område", "Verdi"],
      weight: ["Dato", "Vekt (kg)", "Kilde"],
      activity: ["Dato", "Minutter", "Kilde"],
    }[kind];
    const cells = (e) => ({
      session: [fmtDate(e.time), (LEVEL_LABEL[e.level] || "–").split(" – ")[0], e.variant ? `Økt ${e.variant}` : "–", RATING_LABEL[e.rating] || "–", e.note || ""],
      walk: [fmtDate(e.time, true), e.minutes, num(e.vest_kg || 0), e.source || ""],
      checkin: [fmtDate(e.time, true), REGION_LABEL[e.region] || e.region, e.value],
      weight: [fmtDate(e.time, true), num(e.kg), e.source || ""],
      activity: [fmtDate(e.time, true), e.minutes, e.source || ""],
    })[kind];
    return `<div class="grid"><div class="card wide">
      <div class="row between">
        <div class="chips">${Object.entries(KINDS).map(([k, l]) => `<button class="chip ${kind === k ? "on" : ""}" data-act="hist" data-kind="${k}">${l} (${d.logs[KIND_LOG[k]].length})</button>`).join("")}</div>
        <button class="btn secondary" data-act="csv"><ha-icon icon="mdi:download" style="--mdc-icon-size:18px"></ha-icon> Last ned CSV</button>
      </div>
      <h3>Legg til</h3>${this._addForm(kind)}
      <div class="table-wrap" style="margin-top:12px">${rows.length ? `<table>
        <thead><tr>${head.map((h) => `<th>${h}</th>`).join("")}<th></th></tr></thead>
        <tbody>${rows.map((e) => (this._editing === `${kind}|${e.time}` ? this._editRow(kind, e, head.length) : `<tr>${cells(e).map((c) => `<td>${esc(c)}</td>`).join("")}
          <td class="actions"><button class="link-btn" data-act="edit" data-time="${esc(e.time)}">Rett</button>
          <button class="link-btn danger" data-act="delete" data-time="${esc(e.time)}">Slett</button></td></tr>`)).join("")}</tbody>
      </table>` : `<div class="empty">Ingen oppføringer ennå.</div>`}</div>
    </div></div>`;
  }

  _fieldsFor(kind, e = {}) {
    const ratingSel = `<select id="f-rating"><option value="">Ingen</option>${Object.entries(RATING_LABEL).map(([k, l]) => `<option value="${k}" ${e.rating === k ? "selected" : ""}>${l}</option>`).join("")}</select>`;
    return {
      session: `<label class="field">Nivå<select id="f-level">${Object.entries(LEVEL_LABEL).map(([k, l]) => `<option value="${k}" ${(e.level || this._data.settings.level) === k ? "selected" : ""}>${l}</option>`).join("")}</select></label>
        <label class="field">Økt<select id="f-variant">${["A", "B", "C", "D", "P"].map((v) => `<option ${e.variant === v ? "selected" : ""}>${v}</option>`).join("")}</select></label>
        <label class="field">Vurdering${ratingSel}</label>
        <label class="field">Notat<input type="text" id="f-note" value="${esc(e.note || "")}"></label>`,
      walk: `<label class="field">Minutter<input type="number" id="f-minutes" min="1" max="600" value="${e.minutes ?? 30}"></label>
        <label class="field">Vest (kg)<input type="number" id="f-vest" min="0" max="40" step="0.5" value="${e.vest_kg ?? this._data.settings.vest_kg}"></label>`,
      checkin: `<label class="field">Område<select id="f-region">${REGIONS.map((r) => `<option value="${r}" ${e.region === r ? "selected" : ""}>${REGION_LABEL[r]}</option>`).join("")}</select></label>
        <label class="field">Verdi (0–10)<input type="number" id="f-value" min="0" max="10" value="${e.value ?? 0}"></label>`,
      weight: `<label class="field">Vekt (kg)<input type="number" id="f-kg" min="30" max="250" step="0.1" value="${e.kg ?? this._data.stats.latest_weight ?? ""}"></label>`,
      activity: `<label class="field">Minutter<input type="number" id="f-minutes" min="1" max="600" value="${e.minutes ?? 30}"></label>`,
    }[kind];
  }

  _readFields(kind) {
    const q = (id) => this.shadowRoot.getElementById(id)?.value;
    return {
      session: { level: q("f-level"), variant: q("f-variant"), rating: q("f-rating") || null, note: q("f-note") || "" },
      walk: { minutes: Number(q("f-minutes")), vest_kg: Number(q("f-vest") || 0) },
      checkin: { region: q("f-region"), value: Number(q("f-value")) },
      weight: { kg: Number(q("f-kg")) },
      activity: { minutes: Number(q("f-minutes")) },
    }[kind];
  }

  _addForm(kind) {
    const today = dayKey(new Date());
    return `<div class="form"><label class="field">Dato<input type="date" id="f-date" value="${today}" max="${today}"></label>
      ${this._fieldsFor(kind)}<button class="btn" data-act="add-entry">Legg til</button></div>`;
  }

  _editRow(kind, e, cols) {
    return `<tr><td colspan="${cols + 1}"><div class="muted small">${fmtDate(e.time, true)}</div>
      <div class="form">${this._fieldsFor(kind, e)}
      <button class="btn" data-act="save-entry" data-time="${esc(e.time)}">Lagre</button>
      <button class="btn secondary" data-act="cancel-edit">Avbryt</button></div></td></tr>`;
  }

  _csv() {
    const d = this._data;
    const cols = ["type", "dato", "tid", "nivå", "økt", "vurdering", "notat", "minutter", "vest_kg", "område", "verdi", "vekt_kg", "kilde"];
    const lines = [cols.join(";")];
    const cell = (v) => {
      const s = String(v ?? "");
      return /[;"\n]/.test(s) ? `"${s.replace(/"/g, '""')}"` : s;
    };
    for (const [kind, label] of Object.entries(KINDS)) {
      for (const e of d.logs[KIND_LOG[kind]]) {
        const t = localDate(e.time);
        const row = {
          type: label, dato: dayKey(t), tid: t.toLocaleTimeString("nb-NO", { hour: "2-digit", minute: "2-digit" }),
          nivå: e.level ? LEVEL_LABEL[e.level] : "", økt: e.variant || "", vurdering: RATING_LABEL[e.rating] || "",
          notat: e.note || "", minutter: e.minutes ?? "", vest_kg: e.vest_kg ?? "", område: REGION_LABEL[e.region] || "",
          verdi: e.value ?? "", vekt_kg: e.kg ?? "", kilde: e.source || "",
        };
        lines.push(cols.map((c) => cell(row[c])).join(";"));
      }
    }
    for (const [day, steps] of Object.entries(d.logs.steps_days)) {
      lines.push(cols.map((c) => cell({ type: "Skritt", dato: day, verdi: steps }[c])).join(";"));
    }
    const blob = new Blob(["\ufeff" + lines.join("\n")], { type: "text/csv;charset=utf-8" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `treningslogg-${dayKey(new Date())}.csv`;
    document.body.appendChild(a);
    a.click();
    a.remove();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  }

  // -------------------------------------------------------- Innstillinger

  _renderSettings() {
    const d = this._data;
    const states = Object.values(this._hass.states).filter((s) => s.entity_id.startsWith("sensor."));
    const list = (id, filter) => `<datalist id="${id}">${states.filter(filter).map((s) => `<option value="${s.entity_id}">${esc(s.attributes.friendly_name || "")}</option>`).join("")}</datalist>`;
    const field = (key, label, help, listId) => {
      const val = d.sensors[key] || "";
      const st = val ? this._hass.states[val] : null;
      return `<label class="field">${label}<input type="text" id="s-${key}" list="${listId}" value="${esc(val)}" placeholder="sensor.…" style="width:100%"></label>
        <p class="muted small">${help}${val ? ` Nå: ${st ? `${esc(st.state)} ${esc(st.attributes.unit_of_measurement || "")}` : "finnes ikke"}` : ""}</p>`;
    };
    return `<div class="grid">
      <div class="card">
        <h2><ha-icon icon="mdi:access-point"></ha-icon>Sensorer</h2>
        ${field("weight_sensor", "Vektsensor", "Hver ny måling legges inn i vektloggen.", "dl-weight")}
        ${field("steps_sensor", "Skrittsensor", "Gir skritt i dag. Virker med dagstellere og tellere som bare øker.", "dl-steps")}
        <label class="row"><input type="checkbox" id="s-steps_daily" ${d.sensors.steps_daily ? "checked" : ""}> Skrittsensoren nullstilles hver natt</label>
        <p class="muted small">Slå på hvis sensoren starter på 0 hver dag. La den stå av hvis den bare øker til klokka startes på nytt.</p>
        ${field("activity_sensor", "Aktivitetssensor fra klokka", "F.eks. «Activity state» fra Wear OS. Økter på minst 5 min teller som aktive minutter.", "dl-activity")}
        ${list("dl-weight", (s) => s.attributes.device_class === "weight")}
        ${list("dl-steps", (s) => /step|skritt/i.test(s.entity_id))}
        ${list("dl-activity", (s) => /activity|aktivitet/i.test(s.entity_id))}
        <div class="row"><button class="btn" data-act="save-sensors">Lagre sensorer</button></div>
        <p class="muted small">Integrasjonen lastes inn på nytt når du lagrer. Tøm et felt for å slutte å bruke sensoren.</p>
      </div>
      <div class="card">
        <h2><ha-icon icon="mdi:information-outline"></ha-icon>Om Treningslogg</h2>
        <p>Økter totalt: <b>${d.stats.sessions_total}</b> · gåturer: <b>${d.logs.walks.length}</b> · målinger: <b>${d.logs.checkins.length}</b></p>
        <p class="muted small">Dette er et treningsverktøy, ikke medisinsk behandling. Kontakt lege eller legevakt (116 117) ved feber, nummenhet eller kraftsvikt i beina, problemer med vannlating eller avføring, sterke nattesmerter, eller smerter som blir stadig verre.</p>
        <p><a href="https://github.com/Fervere/Rygg-rehab" target="_blank" rel="noopener">Dokumentasjon på GitHub</a></p>
      </div>
    </div>`;
  }

  // -------------------------------------------------------------- hendelser

  _onInput(e) {
    const el = e.target;
    if (el.dataset.change === "checkin") {
      const v = this.shadowRoot.getElementById(`val-${el.dataset.region}`);
      if (v) v.textContent = el.value;
    }
  }

  async _onChange(e) {
    const el = e.target;
    switch (el.dataset.change) {
      case "check":
        await this._call("check", { key: el.dataset.key, done: el.checked, list: el.dataset.list });
        break;
      case "checkin":
        await this._call("log_checkin", { region: el.dataset.region, value: Number(el.value) });
        this._toast(`${REGION_LABEL[el.dataset.region]}: ${el.value} registrert`);
        break;
      case "plan":
        this._plan = el.value;
        this._editEx = null;
        this._render();
        break;
      default:
    }
  }

  async _onClick(e) {
    const el = e.target.closest("[data-act]");
    if (!el || el.disabled) return;
    const ds = el.dataset;
    const val = (id) => this.shadowRoot.getElementById(id)?.value;
    const d = this._data;
    switch (ds.act) {
      case "menu":
        this.dispatchEvent(new Event("hass-toggle-menu", { bubbles: true, composed: true }));
        break;
      case "tab":
        this._tab = ds.tab;
        this._render();
        break;
      case "choose":
        await this._call("choose_today", { choice: ds.choice });
        break;
      case "complete":
        await this._call("complete");
        break;
      case "reset":
        if (confirm("Fjerne hakene i dag og angre dagens økt?")) await this._call("reset_today");
        break;
      case "rate":
        await this._call("set_rating", { rating: ds.rating });
        break;
      case "save-note":
        await this._call("set_note", { note: val("note") || "" });
        this._toast("Notat lagret");
        break;
      case "log-walk": {
        const minutes = Number(val("walk-min"));
        const vest = Number(val("walk-vest") || 0);
        if (!(minutes > 0)) return this._toast("Skriv inn antall minutter");
        if (vest !== d.settings.vest_kg) await this._call("set_vest", { kg: vest });
        await this._call("log_walk", { minutes });
        this._toast(`Gåtur på ${minutes} min registrert`);
        break;
      }
      case "log-weight": {
        const kg = Number(val("weight"));
        if (!(kg > 0)) return this._toast("Skriv inn vekten");
        await this._call("log_weight", { kg });
        this._toast(`${num(kg)} kg registrert`);
        break;
      }
      case "level":
        await this._call("set_level", { level: ds.level });
        this._plan = `${ds.level}_${this._plan?.slice(-1) || "a"}`;
        break;
      case "ptype":
        await this._call("set_program_type", { program_type: ds.ptype });
        break;
      case "pilates":
        await this._call("set_pilates", { enabled: !d.settings.pilates });
        break;
      case "day": {
        const days = new Set(d.settings.training_days);
        days.has(ds.day) ? days.delete(ds.day) : days.add(ds.day);
        if (!days.size) return this._toast("Velg minst én dag");
        await this._call("set_training_days", { days: [...days] });
        break;
      }
      case "save-goals":
        await this._call("set_weekly_goal", { goal: Number(val("goal")) });
        await this._call("set_walk_goal", { minutes: Number(val("walk-goal")) });
        this._toast("Mål lagret");
        break;
      case "ex-add": {
        const name = (val("new-name") || "").trim();
        if (!name) return this._toast("Øvelsen må ha et navn");
        await this._call("exercise_add", { plan: this._plan, name, dose: val("new-dose") || "", how: val("new-how") || "" });
        this._toast(`${name} lagt til`);
        break;
      }
      case "ex-edit":
        this._editEx = `${this._plan}:${ds.key}`;
        this._render();
        break;
      case "ex-cancel":
        this._editEx = null;
        this._render();
        break;
      case "ex-save":
        this._editEx = null;
        await this._call("exercise_update", { plan: this._plan, key: ds.key, name: val("ed-name"), dose: val("ed-dose"), how: val("ed-how") });
        break;
      case "ex-remove":
        if (confirm("Slette øvelsen fra denne økta?")) await this._call("exercise_remove", { plan: this._plan, key: ds.key });
        break;
      case "ex-move": {
        const list = d.programs[this._plan].map((x) => x.key);
        const i = list.indexOf(ds.key);
        const previous = ds.down ? list[i + 1] : i >= 2 ? list[i - 2] : null;
        await this._call("exercise_move", { plan: this._plan, key: ds.key, previous });
        break;
      }
      case "ex-reset":
        if (confirm("Sette alle øktene tilbake til standardøvelsene? Egne øvelser forsvinner. Loggen beholdes.")) await this._call("exercise_reset");
        break;
      case "period":
        this._period = Number(ds.days);
        this._render();
        break;
      case "hist":
        this._histKind = ds.kind;
        this._editing = null;
        this._render();
        break;
      case "csv":
        this._csv();
        break;
      case "add-entry":
        await this._call("add_entry", { kind: this._histKind, when: val("f-date"), fields: this._readFields(this._histKind) });
        this._toast("Lagt til");
        break;
      case "edit":
        this._editing = `${this._histKind}|${ds.time}`;
        this._render();
        break;
      case "cancel-edit":
        this._editing = null;
        this._render();
        break;
      case "save-entry": {
        const fields = this._readFields(this._histKind);
        this._editing = null;
        await this._call("update_entry", { kind: this._histKind, time: ds.time, fields });
        break;
      }
      case "delete":
        if (confirm("Slette denne oppføringen?")) await this._call("delete_entry", { kind: this._histKind, time: ds.time });
        break;
      case "save-sensors":
        await this._call("set_sensors", {
          weight_sensor: (val("s-weight_sensor") || "").trim(),
          steps_sensor: (val("s-steps_sensor") || "").trim(),
          steps_daily: !!this.shadowRoot.getElementById("s-steps_daily")?.checked,
          activity_sensor: (val("s-activity_sensor") || "").trim(),
        });
        this._toast("Sensorer lagret");
        break;
      default:
    }
    return undefined;
  }
}

customElements.define("treningslogg-panel", TreningsloggPanel);
