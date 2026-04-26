/* ── Havi 360 — Centro de Impacto JS ── */

// ── Fallback demo data (used if API is unavailable) ──────────────
const DEMO = {
    generado_en: new Date().toISOString(),
    periodo: "últimos 30 días",
    hero: {
        dinero_retenido_mxn: 18200000,
        dinero_retenido_fmt: "$18.2M MXN",
        oportunidad_cross_sell_mxn: 6400000,
        oportunidad_cross_sell_fmt: "$6.4M MXN",
        tickets_evitables: 3150,
        pct_llamadas_evitables: 42,
        usuarios_priorizados: 15026,
        total_impacto_mxn: 25742000,
        total_impacto_fmt: "$25.7M MXN",
    },
    segmentos: [
        { nombre: "retencion_prioritaria", usuarios: 1524, accion: "Prevenir fuga de clientes",     kpi: "Churn evitado / Volumen retenido",    color: "red",    impacto_fmt: "$18.2M MXN", impacto_mxn: 18200000, desc: "Clientes de alto valor con señales activas de churn" },
        { nombre: "remediacion_operativa", usuarios: 2180, accion: "Resolver fricción transaccional",kpi: "Tickets evitados / Ahorro operativo",  color: "orange", impacto_fmt: "$141.8K MXN",impacto_mxn: 141750,   desc: "Usuarios con fallas transaccionales recurrentes" },
        { nombre: "cross_sell_contextual", usuarios: 1890, accion: "Activar productos relevantes",  kpi: "Ingreso incremental / Adopción",       color: "blue",   impacto_fmt: "$6.4M MXN",  impacto_mxn: 6400000,  desc: "Clientes con perfil financiero apto para nuevos productos" },
        { nombre: "soporte_asistido",      usuarios: 4210, accion: "Autoservicio inteligente",      kpi: "Resolución en 1er contacto",           color: "purple", impacto_fmt: "68% auto",   impacto_mxn: 94500,    desc: "Usuarios con dudas resolubles sin escalar a agente humano" },
        { nombre: "monitoreo",             usuarios: 5222, accion: "Monitoreo preventivo",          kpi: "NPS proactivo / Prevención",           color: "green",  impacto_fmt: "Base estable",impacto_mxn: 0,       desc: "Clientes sanos monitoreados para anticipar señales" },
    ],
    retencion:  { usuarios: 1524, impacto_mxn: 18200000, prob_churn_promedio: 0.18 },
    operativa:  { usuarios: 2180, tickets_evitables: 3150, ahorro_mxn: 141750 },
    cross_sell: { usuarios_elegibles: 1890, oportunidad_mxn: 6400000 },
    soporte:    { usuarios: 4210, autoservicio_pct: 68 },
};

// ── State ───────────────────────────────────────────────────────
let _data = null;

// ── Format helpers ───────────────────────────────────────────────
function fmtMXN(v) {
    if (v >= 1e6) return `$${(v / 1e6).toFixed(1)}M MXN`;
    if (v >= 1e3) return `$${(v / 1e3).toFixed(0)}K MXN`;
    return `$${v.toLocaleString('es-MX')} MXN`;
}
function fmtNum(v) {
    return v.toLocaleString('es-MX');
}

// ── Segment color map ─────────────────────────────────────────────
const SEG_COLOR = {
    red:    { css: "var(--red)",    hex: "#f87171" },
    orange: { css: "var(--orange)", hex: "#fb923c" },
    blue:   { css: "var(--blue)",   hex: "#60a5fa" },
    purple: { css: "var(--purple)", hex: "#a78bfa" },
    green:  { css: "var(--green)",  hex: "#22c55e" },
};

const SEG_LABEL = {
    retencion_prioritaria: "Retención",
    remediacion_operativa: "Remediación",
    cross_sell_contextual: "Cross-sell",
    soporte_asistido:      "Soporte",
    monitoreo:             "Monitoreo",
};

// ── Render hero cards ─────────────────────────────────────────────
function renderHero(d) {
    const h = d.hero;

    document.getElementById("hc-retenido").textContent   = h.dinero_retenido_fmt;
    document.getElementById("hc-crossell").textContent   = h.oportunidad_cross_sell_fmt;
    document.getElementById("hc-tickets").textContent    = fmtNum(h.tickets_evitables);
    document.getElementById("hc-tickets-sub").textContent = `−${h.pct_llamadas_evitables}% llamadas evitables`;
    document.getElementById("hc-usuarios").textContent   = fmtNum(h.usuarios_priorizados);

    const periodoEl = document.getElementById("hero-periodo");
    periodoEl.textContent = `Motor 360° · ${d.periodo} · ${fmtNum(h.usuarios_priorizados)} usuarios analizados`;

    const totalEl = document.getElementById("hero-total");
    document.getElementById("hero-total-val").textContent = h.total_impacto_fmt;
    totalEl.style.display = "flex";
}

// ── Render segment cards ──────────────────────────────────────────
function renderSegmentos(segs) {
    const grid = document.getElementById("seg-grid");
    grid.innerHTML = "";
    segs.forEach((s, i) => {
        const c = s.color || "green";
        const label = SEG_LABEL[s.nombre] || s.nombre;
        const card = document.createElement("div");
        card.className = `seg-card seg--${c}`;
        card.style.animationDelay = `${i * 0.06}s`;
        card.innerHTML = `
            <div class="sc-nombre">${label}</div>
            <div class="sc-usuarios">${fmtNum(s.usuarios)}</div>
            <div class="sc-usuarios-label">usuarios</div>
            <div class="sc-divider"></div>
            <div class="sc-accion">${s.accion}</div>
            <div class="sc-kpi">${s.kpi}</div>
            <div class="sc-impacto">${s.impacto_fmt}</div>
            <div class="sc-desc">${s.desc}</div>
        `;
        grid.appendChild(card);
    });
}

// ── Simulator ─────────────────────────────────────────────────────
function initSimulator(d) {
    // Base rates derived from actual data
    const baseRet  = d.retencion?.impacto_mxn       || d.hero.dinero_retenido_mxn;
    const baseXS   = d.cross_sell?.oportunidad_mxn  || d.hero.oportunidad_cross_sell_mxn;
    const baseUsers = d.hero.usuarios_priorizados || 15026;

    const perUserRet = baseRet / baseUsers;
    const perUserXS  = baseXS  / (d.cross_sell?.usuarios_elegibles || 1890);

    function recalc() {
        const usuarios    = parseInt(document.getElementById("sl-usuarios").value);
        const adopcionPct = parseInt(document.getElementById("sl-adopcion").value) / 100;
        const intervPct   = parseInt(document.getElementById("sl-intervencion").value) / 100;
        const xsPct       = parseInt(document.getElementById("sl-crossell").value) / 100;
        const ticketCost  = parseInt(document.getElementById("sl-ticket").value);

        const active = usuarios * adopcionPct;

        // Retención: usuarios activos * % churn esperado (14%) * tasa intervención * valor por usuario
        const retPct  = 0.14;
        const simRet  = active * retPct * intervPct * perUserRet * 0.6;

        // Cross-sell
        const simXS   = active * xsPct * perUserXS * 0.5;

        // Operativo: 22% de usuarios activos tienen fallas, 35% generan ticket
        const failRate = 0.22;
        const simOps  = active * failRate * 0.35 * ticketCost;

        const simTotal = simRet + simXS + simOps;

        document.getElementById("sim-ret").textContent   = fmtMXN(simRet);
        document.getElementById("sim-xs").textContent    = fmtMXN(simXS);
        document.getElementById("sim-ops").textContent   = fmtMXN(simOps);
        document.getElementById("sim-total").textContent = fmtMXN(simTotal);
    }

    // Label updates
    document.getElementById("sl-usuarios").addEventListener("input", e => {
        document.getElementById("v-usuarios").textContent = fmtNum(parseInt(e.target.value));
        recalc();
    });
    document.getElementById("sl-adopcion").addEventListener("input", e => {
        document.getElementById("v-adopcion").textContent = e.target.value + "%";
        recalc();
    });
    document.getElementById("sl-intervencion").addEventListener("input", e => {
        document.getElementById("v-intervencion").textContent = e.target.value + "%";
        recalc();
    });
    document.getElementById("sl-crossell").addEventListener("input", e => {
        document.getElementById("v-crossell").textContent = e.target.value + "%";
        recalc();
    });
    document.getElementById("sl-ticket").addEventListener("input", e => {
        document.getElementById("v-ticket").textContent = "$" + e.target.value;
        recalc();
    });

    recalc(); // initial render
}

// ── Main render ───────────────────────────────────────────────────
function render(d) {
    _data = d;
    renderHero(d);
    renderSegmentos(d.segmentos);
    initSimulator(d);
}

// ── Fetch & bootstrap ─────────────────────────────────────────────
async function init() {
    try {
        const res = await fetch("/api/impacto");
        if (!res.ok) throw new Error(`HTTP ${res.status}`);
        const data = await res.json();
        if (data.error) throw new Error(data.error);
        render(data);
    } catch (err) {
        console.warn("[impacto] API error, using demo data:", err.message);
        render(DEMO);
    }
}

document.addEventListener("DOMContentLoaded", init);
