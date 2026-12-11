let currentTab = 'all';
let autoTradeEnabled = true;
let allEventsData = [];

document.addEventListener("DOMContentLoaded", () => {
    fetchData();
    setInterval(fetchData, 8000); // Atualiza a cada 8 segundos
});

async function fetchData() {
    try {
        // 1. Busca Saldo da Conta
        const balRes = await fetch('/api/balance');
        const balData = await balRes.json();
        if (balData.balance) {
            document.getElementById("userBalance").innerText = balData.balance;
        }

        // 2. Busca Eventos e Sinais das 3 Estratégias
        const evRes = await fetch('/api/events');
        const evData = await evRes.json();
        allEventsData = evData.events || [];

        renderEvents();
        updateCounts(allEventsData);
    } catch (err) {
        console.error("Erro ao buscar dados da API:", err);
    }
}

function filterTab(tabName) {
    currentTab = tabName;
    document.querySelectorAll('.tab-btn').forEach(btn => btn.classList.remove('active'));
    document.querySelector(`.tab-btn[data-tab="${tabName}"]`).classList.add('active');
    renderEvents();
}

function renderEvents() {
    const grid = document.getElementById("eventsGrid");
    grid.innerHTML = "";

    let filtered = allEventsData;

    if (currentTab === 'futebol') {
        filtered = allEventsData.filter(e => e.sport.toLowerCase().includes('futebol') || e.sport.toLowerCase().includes('soccer'));
    } else if (currentTab === 'basquete') {
        filtered = allEventsData.filter(e => e.sport.toLowerCase().includes('basquete') || e.sport.toLowerCase().includes('basketball'));
    } else if (currentTab === 'tenis') {
        filtered = allEventsData.filter(e => e.sport.toLowerCase().includes('tênis') || e.sport.toLowerCase().includes('tenis'));
    } else if (currentTab === 'signals') {
        filtered = allEventsData.filter(e => e.signal != null);
    }

    if (filtered.length === 0) {
        grid.innerHTML = `
            <div style="grid-column: 1/-1; text-align: center; padding: 40px; color: #94a3b8;">
                <i class="fa-solid fa-radar" style="font-size: 32px; margin-bottom: 12px; opacity: 0.5;"></i>
                <p>Nenhuma partida encontrada nesta categoria no momento.</p>
            </div>
        `;
        return;
    }

    filtered.forEach(ev => {
        const hasSignal = ev.signal != null;
        const card = document.createElement("div");
        card.className = `event-card ${hasSignal ? 'signal-triggered' : ''}`;

        const iconMap = {
            "Futebol": "fa-futbol",
            "Basquete": "fa-basketball",
            "Tênis": "fa-table-tennis-paddle-ball"
        };
        const icon = iconMap[ev.sport] || "fa-trophy";

        let scoreDisplay = ev.score || "0 - 0";
        let statusDisplay = ev.status || ev.minute || "Ao Vivo";

        card.innerHTML = `
            <div class="event-header">
                <span class="league-tag"><i class="fa-solid ${icon}"></i> ${ev.league || ev.sport}</span>
                <span class="live-badge"><i class="fa-solid fa-circle" style="font-size: 7px;"></i> ${statusDisplay}</span>
            </div>

            <div class="match-teams">
                <div class="team-row">
                    <span>${ev.home_team}</span>
                    <span class="team-score">${scoreDisplay.split('-')[0].trim()}</span>
                </div>
                <div class="team-row">
                    <span>${ev.away_team}</span>
                    <span class="team-score">${(scoreDisplay.split('-')[1] || '0').trim()}</span>
                </div>
            </div>

            ${hasSignal ? `
                <div class="signal-banner">
                    <i class="fa-solid fa-fire-flame-curved" style="color: #00ff9d; font-size: 16px;"></i>
                    <div>
                        <strong>SINAL DISPARADO (${ev.signal.sport})</strong>
                        <div style="font-size: 11px; opacity: 0.9;">${ev.signal.reason}</div>
                    </div>
                </div>
            ` : ''}

            <div class="odds-row">
                <button class="odd-btn">
                    <span>Back (A Favor)</span>
                    <span class="odd-val">${ev.odd_back || 1.30}</span>
                </button>
            </div>

            <button class="bet-now-btn" onclick="triggerBet(${ev.id}, '${ev.name}', ${hasSignal})">
                <i class="fa-solid fa-play"></i> ${hasSignal ? 'APOSTAR R$ 5,00 (AUTO)' : 'Apostar R$ 5,00'}
            </button>
        `;

        grid.appendChild(card);
    });
}

function updateCounts(events) {
    document.getElementById("countAll").innerText = events.length;
    document.getElementById("countFutebol").innerText = events.filter(e => e.sport.toLowerCase().includes('futebol')).length;
    document.getElementById("countBasquete").innerText = events.filter(e => e.sport.toLowerCase().includes('basquete')).length;
    document.getElementById("countTenis").innerText = events.filter(e => e.sport.toLowerCase().includes('tênis') || e.sport.toLowerCase().includes('tenis')).length;
    document.getElementById("countSignals").innerText = events.filter(e => e.signal != null).length;
}

async function toggleAutoTrade() {
    autoTradeEnabled = document.getElementById("autoTradeSwitch").checked;
    const tag = document.getElementById("autoStatusTag");
    if (autoTradeEnabled) {
        tag.innerText = "LIGADO";
        tag.className = "status-tag active";
        addLog("[SISTEMA] Robô Automático ATIVADO para entradas de R$ 5,00.", "success");
    } else {
        tag.innerText = "DESLIGADO";
        tag.className = "status-tag";
        addLog("[SISTEMA] Robô Automático PAUSADO pelo usuário.", "warning");
    }
}

async function triggerBet(eventId, eventName, isSignal) {
    addLog(`[APOSTA] Enviando aposta de R$ 5,00 no jogo '${eventName}'...`, "system");
    try {
        const res = await fetch('/api/place_bet', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ event_id: eventId, stake: 5.0, name: eventName })
        });
        const data = await res.json();
        if (data.success) {
            addLog(`✅ [SUCESSO] Aposta de R$ 5,00 confirmada em '${eventName}'! Notificação enviada ao Telegram.`, "success");
        } else {
            addLog(`❌ [FALHA] Não foi possível concluir a aposta: ${data.message}`, "warning");
        }
    } catch (e) {
        addLog(`❌ [ERRO] Falha ao comunicar com o servidor: ${e}`, "warning");
    }
}

function addLog(msg, type = "item") {
    const consoleBody = document.getElementById("consoleLogs");
    const p = document.createElement("p");
    p.className = `log-item ${type}`;
    p.innerText = `${new Date().toLocaleTimeString()} ${msg}`;
    consoleBody.appendChild(p);
    consoleBody.scrollTop = consoleBody.scrollHeight;
}
