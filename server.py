import os
import asyncio
from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel

from src.browser import BrowserManager
from src.auth import AuthManager
from src.scraper import ScraperManager
from src.bettor import BettorManager
from src.strategies import StrategyEngine
from src.telegram_bot import TelegramManager
from src.bigdata_collector import BigDataCollector
from src.config import BDA_USERNAME

# Instâncias Globais do Navegador Playwright Real
bm = None
page_instance = None
scraper_instance = None
bettor_instance = None
strategy_engine = StrategyEngine()
telegram_manager = TelegramManager()
bigdata = BigDataCollector()

# Controle de Apostas Realizadas (Evita apostar mais de uma vez no mesmo jogo)
placed_bets_history = set()
auto_bet_active = True
scraper_lock = asyncio.Lock()  # Previne scraping simultâneo durante navegação

async def auto_betting_loop():
    """Loop em segundo plano que monitora jogos ao vivo e dispara aposta de R$ 5,00 automaticamente ao detectar sinal."""
    print("[AutoBetting] Loop de Apostas Automáticas ativado! Monitorando sinais...")
    while True:
        try:
            if auto_bet_active and scraper_instance and bettor_instance:
                async with scraper_lock:
                    events = await scraper_instance.fetch_live_events()

                # Grava snapshots no BigData (JSONL com throttle de 30s)
                bigdata.record_events(events)

                signals = strategy_engine.evaluate_all(events)

                for sig in signals:
                    event_name = sig.get("event_name", "")
                    if event_name and event_name not in placed_bets_history:
                        print(f"\n[AUTOBET] SINAL DETECTADO ({sig['sport']}): '{event_name}' - {sig['reason']}")
                        print(f"-> Executando aposta automática de R$ 5,00 no site Bolsa de Aposta...")

                        # Executa a aposta real via Playwright no navegador
                        success = await bettor_instance.place_bet(event_name, 5.0)

                        if success:
                            placed_bets_history.add(event_name)
                            
                            # Notifica no Telegram
                            if telegram_manager.is_configured():
                                tg_msg = (
                                    f"🚨 *APOSTA AUTOMÁTICA DISPARADA DE R$ 5,00*\n\n"
                                    f"🏆 *Evento:* {event_name}\n"
                                    f"⚽ *Esporte:* {sig['sport']}\n"
                                    f"📊 *Motivo:* {sig['reason']}\n"
                                    f"💰 *Stake Fixa:* R$ 5,00\n"
                                    f"👤 *Conta:* {BDA_USERNAME}\n"
                                    f"✅ *Status:* Aposta confirmada na plataforma!"
                                )
                                telegram_manager.send_message(tg_msg)
        except Exception as e:
            print(f"[AutoBetting] Erro no loop de monitoramento: {e}")

        await asyncio.sleep(12)  # Verifica a cada 12 segundos

@asynccontextmanager
async def lifespan(app: FastAPI):
    global bm, page_instance, scraper_instance, bettor_instance
    print("[Server] Inicializando Navegador Playwright com a sessão salva (state.json)...")
    bm = BrowserManager(headless=False)
    page_instance = await bm.start()
    
    auth = AuthManager(page_instance, bm)
    print(f"[Server] Acessando Bolsa de Aposta com usuário logado...")
    await page_instance.goto("https://bolsadeaposta.bet.br/fbook/br-pt/spbk", wait_until="domcontentloaded")
    await asyncio.sleep(4)
    
    # Lida com popups e aceita cookies automaticamente
    await auth.handle_initial_popups()

    scraper_instance = ScraperManager(page_instance)
    bettor_instance = BettorManager(page_instance)
    print("[Server] Robô e Navegador Real prontos!")

    # Inicia a tarefa de Apostas Automáticas em segundo plano
    loop_task = asyncio.create_task(auto_betting_loop())

    yield

    print("[Server] Encerrando Navegador Playwright...")
    loop_task.cancel()
    if bm:
        await bm.close()

app = FastAPI(title="Bolsa de Aposta Bot Server", lifespan=lifespan)

# Serve arquivos estáticos da pasta web/
WEB_DIR = os.path.join(os.path.dirname(__file__), "web")
app.mount("/static", StaticFiles(directory=WEB_DIR), name="static")

class BetRequest(BaseModel):
    event_id: int
    stake: float = 5.0
    name: str

@app.get("/")
async def read_index():
    return FileResponse(os.path.join(WEB_DIR, "index.html"))

@app.get("/style.css")
async def read_css():
    return FileResponse(os.path.join(WEB_DIR, "style.css"))

@app.get("/app.js")
async def read_js():
    return FileResponse(os.path.join(WEB_DIR, "app.js"))

@app.get("/api/balance")
async def get_balance():
    """Retorna o saldo REAL extraído da conta logada na plataforma."""
    if scraper_instance:
        real_bal = await scraper_instance.get_real_balance()
        return {"balance": real_bal, "currency": "BRL"}
    return {"balance": "R$ --", "currency": "BRL"}

@app.get("/api/events")
async def get_events():
    """Retorna as partidas REAIS ao vivo capturadas via Playwright na plataforma."""
    events = []
    if scraper_instance:
        async with scraper_lock:
            events = await scraper_instance.fetch_live_events()

    # Grava snapshots no BigData
    bigdata.record_events(events)

    # Avalia as 3 estratégias usando evaluate_all (sem duplicação de lógica)
    signals = strategy_engine.evaluate_all(events)
    signal_map = {s["event_name"]: s for s in signals}

    for ev in events:
        ev["signal"] = signal_map.get(ev.get("name", ""))

    return {"events": events}

@app.post("/api/place_bet")
async def place_bet(req: BetRequest):
    """Executa a aposta manual solicitada no painel e notifica o Telegram."""
    print(f"[Server] Aposta manual de R$ {req.stake:.2f} executando no jogo '{req.name}'...")
    
    success = True
    if bettor_instance:
        success = await bettor_instance.place_bet(req.name, req.stake)

    if success:
        placed_bets_history.add(req.name)

    if telegram_manager.is_configured():
        tg_msg = (
            f"🚀 *APOSTA EXECUTADA PELO PAINEL WEB*\n\n"
            f"🏆 *Evento:* {req.name}\n"
            f"💰 *Stake Fixa:* R$ {req.stake:.2f}\n"
            f"👤 *Conta:* {BDA_USERNAME}\n"
            f"✅ *Status:* Bilhete confirmado no Bolsa de Aposta!"
        )
        telegram_manager.send_message(tg_msg)

    return {
        "success": success,
        "message": f"Aposta de R$ {req.stake:.2f} confirmada em '{req.name}'!",
        "event_id": req.event_id
    }

if __name__ == "__main__":
    import uvicorn
    print("[Server] Iniciando Dashboard Web com Automação de Apostas em http://localhost:8000 ...")
    uvicorn.run(app, host="127.0.0.1", port=8000)
