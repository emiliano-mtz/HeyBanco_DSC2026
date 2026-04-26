// ── Havi 360 Dashboard v1 ──────────────────────────────────────
let SESSION_ID        = null;
let CURRENT_UID       = null;
let donutChart        = null;
let SUGGESTIONS_SHOWN = false;

function renderSuggestions(chips) {
    if (SUGGESTIONS_SHOWN || document.getElementById("suggestions-panel")) return;
    if (!chips || chips.length === 0) return;
    SUGGESTIONS_SHOWN = true;

    const box   = document.getElementById("chat-box");
    const panel = document.createElement("div");
    panel.id = "suggestions-panel";
    panel.classList.add("suggestions-panel");

    const label = document.createElement("div");
    label.classList.add("suggestions-label");
    label.innerHTML = '<span class="suggestions-dot"></span>Sugerido para ti';
    panel.appendChild(label);

    const grid = document.createElement("div");
    grid.classList.add("suggestions-grid");

    chips.forEach(function(chip, i) {
        const btn = document.createElement("button");
        btn.classList.add("suggestion-chip");
        btn.style.animationDelay = (i * 65) + "ms";
        btn.innerHTML = '<span class="chip-icon">' + chip.icon + '</span>' + chip.text;
        btn.addEventListener("click", function() {
            hideSuggestions();
            const inp = document.getElementById("user-input");
            inp.value = chip.text;
            sendMessage();
        });
        grid.appendChild(btn);
    });

    panel.appendChild(grid);
    box.appendChild(panel);
    box.scrollTop = box.scrollHeight;
}

function hideSuggestions() {
    const panel = document.getElementById("suggestions-panel");
    if (!panel) return;
    panel.classList.add("hiding");
    panel.addEventListener("animationend", function() { panel.remove(); }, { once: true });
}

// Paleta de colores para categorías
const CAT_COLORS = {
    hogar:               "#7c5cfc",
    transporte:          "#4f8ef7",
    servicios_digitales: "#22d3a0",
    tecnologia:          "#f59e0b",
    gobierno:            "#f87171",
    supermercado:        "#34d399",
    viajes:              "#a78bfa",
    restaurante:         "#fb923c",
    transferencia:       "#94a3b8",
    entretenimiento:     "#e879f9",
    otro:                "#64748b",
};

const CAT_ICONS = {
    hogar: "🏠", transporte: "🚗", servicios_digitales: "📱",
    tecnologia: "💻", gobierno: "🏛️", supermercado: "🛒",
    viajes: "✈️", restaurante: "🍽️", transferencia: "↔️",
    entretenimiento: "🎬", otro: "💳",
};

const TIPO_ICONS = {
    compra: "🛒", deposito_oxxo: "🏪", transf_entrada: "⬇️",
    transf_salida: "⬆️", cargo_recurrente: "🔄", retiro_cajero: "🏧",
};

// ── Welcome Screen ────────────────────────────────────────
function setDemo(uid) {
    document.getElementById("welcome-input").value = uid;
    loadDashboard(uid);
}

document.getElementById("welcome-btn").addEventListener("click", () => {
    const uid = document.getElementById("welcome-input").value.trim().toUpperCase();
    if (uid) loadDashboard(uid);
});

document.getElementById("welcome-input").addEventListener("keypress", e => {
    if (e.key === "Enter") {
        const uid = document.getElementById("welcome-input").value.trim().toUpperCase();
        if (uid) loadDashboard(uid);
    }
});

function logout() {
    CURRENT_UID       = null;
    SESSION_ID        = null;
    SUGGESTIONS_SHOWN = false;
    if (donutChart) { donutChart.destroy(); donutChart = null; }
    document.getElementById("chat-box").innerHTML =
        '<div class="message ai-message">' +
            '<div class="hey-avatar">Hey</div>' +
            '<div class="bubble" id="initial-bubble">¡Hola! Soy <strong>Havi 360</strong>, tu asistente financiero.<br>Cargando tu perfil…</div>' +
        '</div>';
    document.getElementById("dashboard").classList.add("hidden");
    document.getElementById("welcome-screen").classList.remove("hidden");
    document.getElementById("welcome-input").value = "";
}

// ── Cargar Dashboard ──────────────────────────────────────
async function loadDashboard(uid) {
    CURRENT_UID = uid;

    // Mostrar el dashboard inmediatamente con skeletons
    document.getElementById("welcome-screen").classList.add("hidden");
    document.getElementById("dashboard").classList.remove("hidden");

    // Mostrar UID en el header
    document.getElementById("dash-uid").textContent = uid;

    // Cargar datos del perfil
    try {
        const res  = await fetch(`/profile?uid=${uid}`);
        const data = await res.json();

        if (data.error) {
            showChatBubble("No encontré datos para ese ID. Intenta con otro usuario.", "ai");
            return;
        }

        renderProfile(data);
        renderProducts(data.productos);
        renderChart(data.gastos_por_categoria);
        renderTransactions(data.ultimas_txns);
        renderBadges(data.meta_360);
        await initChat(uid, data);

    } catch (err) {
        console.error(err);
        showChatBubble("Error conectando con el servidor. ¿Está corriendo?", "ai");
    }
}

// ── Render Perfil ─────────────────────────────────────────
function renderProfile(data) {
    const c = data.cliente;
    document.getElementById("d-ingreso").textContent     = `$${(c.ingreso||0).toLocaleString("es-MX")} MXN`;
    document.getElementById("d-score").textContent       = c.score_buro || "—";
    document.getElementById("d-satisfaccion").textContent = c.satisfaccion ? `${c.satisfaccion}/10` : "—";
    document.getElementById("d-heypro").textContent      = c.es_hey_pro ? "✅ Activo" : "❌ No";

    // Colorear score Buró
    const scoreEl = document.getElementById("d-score");
    if (c.score_buro >= 750) scoreEl.style.color = "#22c55e";
    else if (c.score_buro >= 650) scoreEl.style.color = "#fde047";
    else scoreEl.style.color = "#f87171";
}

// ── Render Productos ─────────────────────────────────────
function renderProducts(productos) {
    const el = document.getElementById("d-products");
    if (!productos || productos.length === 0) {
        el.innerHTML = `<p style="color:var(--text-mute);font-size:0.8rem;">Sin productos registrados</p>`;
        return;
    }
    el.innerHTML = productos.map(p => {
        const utilPct = p.utilizacion ? (p.utilizacion * 100).toFixed(0) : 0;
        const utilColor = utilPct > 80 ? "#f87171" : utilPct > 50 ? "#fde047" : "#22c55e";
        const badgeClass = p.estatus === "activo" ? "" : "inactive";
        const saldoStr = `$${(p.saldo||0).toLocaleString("es-MX", {maximumFractionDigits:0})}`;
        return `
        <div class="product-item">
            <div>
                <div class="product-name">${p.tipo.replace(/_/g," ")}</div>
                ${utilPct > 0 ? `
                <div class="util-bar-wrap" style="display:flex;align-items:center;gap:6px;margin-top:4px;">
                    <div class="util-bar-bg" style="flex:1">
                        <div class="util-bar-fill" style="width:${utilPct}%;background:${utilColor}"></div>
                    </div>
                    <span style="font-size:0.65rem;color:${utilColor}">${utilPct}%</span>
                </div>` : ""}
            </div>
            <div style="display:flex;flex-direction:column;align-items:flex-end;gap:4px">
                <span class="product-saldo">${saldoStr}</span>
                <span class="product-badge ${badgeClass}">${p.estatus}</span>
            </div>
        </div>`;
    }).join("");
}

// ── Render Donut Chart ────────────────────────────────────
function renderChart(gastos) {
    if (!gastos || gastos.length === 0) return;
    const labels  = gastos.map(g => g.categoria.replace(/_/g," "));
    const values  = gastos.map(g => g.monto);
    const colors  = gastos.map(g => CAT_COLORS[g.categoria] || CAT_COLORS.otro);
    const ctx     = document.getElementById("donut-chart").getContext("2d");

    if (donutChart) donutChart.destroy();
    donutChart = new Chart(ctx, {
        type: "doughnut",
        data: { labels, datasets: [{ data: values, backgroundColor: colors, borderWidth: 0, hoverOffset: 6 }] },
        options: {
            cutout: "68%",
            plugins: {
                legend: {
                    position: "bottom",
                    labels: { color: "#71717a", font: { family: "Inter", size: 11 }, padding: 10, boxWidth: 12 }
                },
                tooltip: {
                    callbacks: {
                        label: ctx => ` $${ctx.parsed.toLocaleString("es-MX", {maximumFractionDigits:0})} MXN`
                    }
                }
            }
        }
    });
}

// ── Render Transacciones ──────────────────────────────────
function renderTransactions(txns) {
    const el = document.getElementById("d-txns");
    if (!txns || txns.length === 0) {
        el.innerHTML = `<p style="color:var(--text-mute);font-size:0.8rem;">Sin transacciones recientes</p>`;
        return;
    }
    const esGasto = tipo => ["compra","cargo_recurrente","retiro_cajero","transf_salida"].includes(tipo);
    el.innerHTML = txns.map(t => {
        const icon = CAT_ICONS[t.categoria] || TIPO_ICONS[t.tipo] || "💳";
        const gasto = esGasto(t.tipo);
        const montoStr = `${gasto ? "−" : "+"}$${(t.monto||0).toLocaleString("es-MX", {maximumFractionDigits:0})}`;
        return `
        <div class="txn-item">
            <div class="txn-icon">${icon}</div>
            <div class="txn-info">
                <div class="txn-comercio">${t.comercio}</div>
                <div class="txn-fecha">${t.fecha} · ${t.tipo.replace(/_/g," ")}</div>
            </div>
            <div class="txn-monto ${gasto ? "gasto" : "ingreso"}">${montoStr}</div>
        </div>`;
    }).join("");
}

// ── Render Badges 360 ─────────────────────────────────────
function renderBadges(meta) {
    const pb = document.getElementById("dash-priority");
    const ab = document.getElementById("dash-action");

    if (!meta) return;

    const picons = { alta: "🔴", media: "🟡", baja: "🟢" };
    pb.textContent = `${picons[meta.prioridad] || ""} P. ${meta.prioridad}`;
    pb.className   = `dash-badge priority-${meta.prioridad}`;
    pb.classList.remove("hidden");

    ab.textContent = `🎯 ${meta.accion.replace(/_/g," ")}`;
    ab.classList.remove("hidden");

    // Mostrar en el header del chat
    document.getElementById("chat-action-label").textContent = `Modo: ${meta.accion.replace(/_/g," ")}`;
}

// ── Chat ──────────────────────────────────────────────────
function md(text) {
    return text
        .replace(/\*\*(.+?)\*\*/g, "<strong>$1</strong>")
        .replace(/\*(.+?)\*/g,     "<em>$1</em>")
        .replace(/`(.+?)`/g,       "<code>$1</code>")
        .replace(/^### (.+)$/gm,   "<h4>$1</h4>")
        .replace(/^## (.+)$/gm,    "<h3>$1</h3>")
        .replace(/^- (.+)$/gm,     "<li>$1</li>")
        .replace(/(<li>[\s\S]*?<\/li>)/g, "<ul>$1</ul>")
        .replace(/\n/g, "<br>");
}

function showChatBubble(text, sender, ctas) {
    const box  = document.getElementById("chat-box");
    const wrap = document.createElement("div");
    wrap.classList.add("message", sender === "user" ? "user-message" : "ai-message");
    const av = document.createElement("div");
    if (sender === "ai") {
        av.className = "hey-avatar";
        av.textContent = "Hey";
    } else {
        av.className = "user-avatar";
        av.innerHTML = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2"/><circle cx="12" cy="7" r="4"/></svg>';
    }
    const bub = document.createElement("div");
    bub.classList.add("bubble");
    bub.innerHTML = sender === "ai" ? md(text) : text;
    wrap.appendChild(av);

    // Columna derecha: burbuja + CTAs
    const col = document.createElement("div");
    col.style.cssText = "display:flex;flex-direction:column;gap:8px;max-width:78%;";
    col.appendChild(bub);
    if (sender === "ai" && ctas && ctas.length > 0) {
        col.appendChild(renderCTAs(ctas));
    }
    wrap.appendChild(col);
    box.appendChild(wrap);
    box.scrollTop = box.scrollHeight;
}

function renderCTAs(ctas) {
    const group = document.createElement("div");
    group.classList.add("cta-group");
    ctas.forEach(cta => {
        const card = document.createElement("div");
        card.classList.add("cta-card", `cta-${cta.type}`);

        const msgBlock = cta.mensaje_asesor ? `
            <div class="cta-msg-wrap">
                <div class="cta-msg-label">Mensaje sugerido para el asesor:</div>
                <div class="cta-msg-text" id="ctamsg-${Math.random().toString(36).slice(2)}">${cta.mensaje_asesor}</div>
                <button class="cta-copy-btn" onclick="copiarMensaje(this)">Copiar mensaje</button>
            </div>` : "";

        card.innerHTML = `
            <div class="cta-top">
                <span class="cta-icon">${cta.icon}</span>
                <span class="cta-label">${cta.label}</span>
            </div>
            <div class="cta-detail">${cta.detail}</div>
            ${cta.tip ? `<div class="cta-tip">💡 ${cta.tip}</div>` : ""}
            ${msgBlock}
        `;
        group.appendChild(card);
    });
    return group;
}

function copiarMensaje(btn) {
    const texto = btn.previousElementSibling.textContent;
    navigator.clipboard.writeText(texto).then(() => {
        btn.textContent = "✓ Copiado";
        btn.classList.add("copied");
        setTimeout(() => { btn.textContent = "Copiar mensaje"; btn.classList.remove("copied"); }, 2000);
    });
}

function showLoading() {
    const box = document.getElementById("chat-box");
    const el  = document.createElement("div");
    el.classList.add("message", "ai-message"); el.id = "loading";
    const av = document.createElement("div");
    av.className = "hey-avatar"; av.textContent = "Hey";
    const dots = document.createElement("div");
    dots.className = "loading";
    dots.innerHTML = "<div class='dot'></div><div class='dot'></div><div class='dot'></div>";
    el.appendChild(av); el.appendChild(dots);
    box.appendChild(el);
    box.scrollTop = box.scrollHeight;
}
function removeLoading() { document.getElementById("loading")?.remove(); }

async function initChat(uid, data) {
    showLoading();
    try {
        const r = await fetch("/chat", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ message: uid, sessionId: SESSION_ID })
        });
        const d = await r.json();
        removeLoading();
        if (d.sessionId) SESSION_ID = d.sessionId;
        const ib = document.getElementById("initial-bubble");
        if (ib) ib.closest(".message").remove();
        if (d.response) showChatBubble(d.response, "ai", d.ctas);
        renderSuggestions(d.suggestions || []);
    } catch(err) {
        removeLoading();
        showChatBubble("Hola, ¿en qué puedo ayudarte hoy?", "ai");
    }
}

async function sendMessage() {
    const inp  = document.getElementById("user-input");
    const text = inp.value.trim();
    if (!text) return;
    hideSuggestions();
    showChatBubble(text, "user");
    inp.value = "";
    showLoading();
    try {
        const r = await fetch("/chat", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ message: text, sessionId: SESSION_ID })
        });
        const d = await r.json();
        removeLoading();
        if (d.sessionId) SESSION_ID = d.sessionId;
        if (d.meta_360 && !document.getElementById("dash-priority").classList.contains("priority-alta")) {
            renderBadges(d.meta_360);
        }
        if (d.response) showChatBubble(d.response, "ai", d.ctas);
        else if (d.error) showChatBubble("⚠️ " + d.error, "ai");
    } catch(err) {
        removeLoading();
        showChatBubble("No se pudo conectar al servidor.", "ai");
    }
}

document.getElementById("send-btn").addEventListener("click", sendMessage);
document.getElementById("user-input").addEventListener("keypress", e => {
    if (e.key === "Enter") sendMessage();
});
