// Havi 360 — shadcn UI edition
let SESSION_ID        = null;
let CURRENT_USER      = null;
let SUGGESTIONS_SHOWN = false;
let CURRENT_TOOL_ID   = null;
let TOOL_SEQ          = 0;

// Reasoning text per action type
const REASONING = {
    retencion_prioritaria: "El cliente presenta señales de posible baja. Activando protocolo de retención con alta prioridad.",
    cross_sell_contextual: "Perfil elegible para productos adicionales. Evaluando oportunidades según historial crediticio.",
    remediacion_operativa: "Fricción operativa identificada. Enfocando respuesta en resolución del problema.",
    activacion_temprana:   "Cliente en etapa de activación. Promoviendo adopción de productos principales.",
    monitoreo:             "Consulta procesada correctamente. Contexto financiero analizado.",
};

// ── Suggestions ────────────────────────────────
function renderSuggestions(chips) {
    if (document.getElementById("suggestions-panel")) return;
    if (!chips || chips.length === 0) return;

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
        btn.style.animationDelay = (i * 60) + "ms";
        btn.innerHTML = '<span class="chip-icon">' + chip.icon + '</span>' + chip.text;
        btn.addEventListener("click", function() {
            hideSuggestions();
            document.getElementById("user-input").value = chip.text;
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

// ── Minimal markdown ───────────────────────────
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

// ── Bubbles ────────────────────────────────────
function addBubble(text, sender) {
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
    wrap.appendChild(bub);
    box.appendChild(wrap);
    box.scrollTop = box.scrollHeight;
}

// ── Loading indicator ──────────────────────────
function showLoading() {
    const box = document.getElementById("chat-box");
    const el  = document.createElement("div");
    el.classList.add("message", "ai-message");
    el.id = "loading";

    const av = document.createElement("div");
    av.className = "hey-avatar";
    av.textContent = "Hey";

    const dots = document.createElement("div");
    dots.classList.add("loading");
    dots.innerHTML = '<div class="dot"></div><div class="dot"></div><div class="dot"></div>';

    el.appendChild(av);
    el.appendChild(dots);
    box.appendChild(el);
    box.scrollTop = box.scrollHeight;

    CURRENT_TOOL_ID = addToolCall("load_client_profile");
}

function removeLoading() {
    document.getElementById("loading")?.remove();
}

// ── Tools panel ────────────────────────────────
function addToolCall(name) {
    const id = "tc-" + (++TOOL_SEQ);
    const content = document.getElementById("tools-content");
    const card = document.createElement("div");
    card.id = id;
    card.className = "tool-call";
    card.innerHTML =
        '<div class="tool-call-header">' +
            '<span class="tool-name">' + name + '</span>' +
            '<span class="tool-status running">Ejecutando</span>' +
        '</div>';
    content.appendChild(card);
    content.scrollTop = content.scrollHeight;
    return id;
}

function resolveToolCall(id, reasoning) {
    const card = document.getElementById(id);
    if (!card) return;

    const status = card.querySelector(".tool-status");
    status.className = "tool-status completed";
    status.innerHTML =
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><polyline points="20 6 9 17 4 12"/></svg>' +
        'Completado';

    if (reasoning) {
        const reasonEl = document.createElement("div");
        reasonEl.className = "tool-reasoning";
        reasonEl.textContent = reasoning;
        card.appendChild(reasonEl);
        document.getElementById("tools-content").scrollTop = 99999;
    }
}

// ── User badge ─────────────────────────────────
function markUser(uid, persona) {
    if (CURRENT_USER) return;
    CURRENT_USER = uid;
    const badge = document.getElementById("user-badge");
    const icons = { tecnico: "🚀", ejecutivo: "💼", empatico: "🤝" };
    const icon  = persona ? (icons[persona.estilo] || "👤") : "👤";
    const name  = persona ? persona.nombre : uid;
    badge.textContent   = icon + " " + name;
    badge.style.display = "inline-block";
}

// ── 360 badge ──────────────────────────────────
function mark360(meta) {
    if (!meta) return;
    const pb = document.getElementById("priority-badge");
    const ab = document.getElementById("action-badge");

    let p_color = "baja", p_icon = "🟢";
    if (meta.prioridad === "alta")  { p_color = "alta";  p_icon = "🔴"; }
    else if (meta.prioridad === "media") { p_color = "media"; p_icon = "🟡"; }

    pb.textContent = p_icon + " P. " + meta.prioridad;
    pb.className   = "priority-badge priority-" + p_color;
    pb.style.display = "inline-block";

    ab.textContent   = "🎯 " + meta.accion.replace(/_/g, " ");
    ab.style.display = "inline-block";
}

// ── Clear chat ─────────────────────────────────
function clearChat() {
    SESSION_ID        = null;
    CURRENT_USER      = null;
    SUGGESTIONS_SHOWN = false;
    CURRENT_TOOL_ID   = null;

    document.getElementById("chat-box").innerHTML =
        '<div class="message ai-message">' +
            '<div class="hey-avatar">Hey</div>' +
            '<div class="bubble">¡Hola! Soy <strong>Havi 360</strong>, tu asistente de Hey Banco.<br><br>Para ayudarte, dime tu ID de usuario.</div>' +
        '</div>';

    document.getElementById("tools-content").innerHTML = "";
    document.getElementById("user-badge").style.display     = "none";
    document.getElementById("priority-badge").style.display = "none";
    document.getElementById("action-badge").style.display   = "none";
}

// ── Send message ───────────────────────────────
async function sendMessage() {
    const inp  = document.getElementById("user-input");
    const text = inp.value.trim();
    if (!text) return;

    hideSuggestions();
    addBubble(text, "user");
    inp.value = "";
    showLoading();

    try {
        const r = await fetch("/chat", {
            method:  "POST",
            headers: { "Content-Type": "application/json" },
            body:    JSON.stringify({ message: text, sessionId: SESSION_ID }),
        });
        const d = await r.json();
        removeLoading();

        if (d.sessionId) SESSION_ID = d.sessionId;
        if (d.userId && !CURRENT_USER) markUser(d.userId, d.persona);

        if (d.meta_360) {
            mark360(d.meta_360);
            const reasoning = d.thinking || REASONING[d.meta_360.accion] || REASONING.monitoreo;
            resolveToolCall(CURRENT_TOOL_ID, reasoning);

            if (!SUGGESTIONS_SHOWN && d.suggestions && d.suggestions.length) {
                SUGGESTIONS_SHOWN = true;
                renderSuggestions(d.suggestions);
            }
        } else {
            resolveToolCall(CURRENT_TOOL_ID, null);
        }

        if (d.response)   addBubble(d.response, "ai");
        else if (d.error) addBubble("⚠️ " + d.error, "ai");

    } catch (err) {
        removeLoading();
        resolveToolCall(CURRENT_TOOL_ID, null);
        addBubble("No se pudo conectar al servidor.", "ai");
    }
}

// ── Event bindings ─────────────────────────────
document.getElementById("send-btn").addEventListener("click", sendMessage);
document.getElementById("user-input").addEventListener("keypress", function(e) {
    if (e.key === "Enter") sendMessage();
});
document.getElementById("clear-btn").addEventListener("click", clearChat);
