import asyncio
from playwright.async_api import async_playwright, Playwright, BrowserContext, Page
from src.config import HEADLESS, STATE_FILE

# Geolocalização padrão em São Paulo - Brasil (Conformidade com regulamentação BR)
GEO_SP = {"latitude": -23.55052, "longitude": -46.633308}

class BrowserManager:
    def __init__(self, headless: bool = HEADLESS):
        self.headless = headless
        self.playwright: Playwright | None = None
        self.context: BrowserContext | None = None
        self.page: Page | None = None

    async def start(self) -> Page:
        self.playwright = await async_playwright().start()
        
        # Lança Chromium
        browser = await self.playwright.chromium.launch(
            headless=self.headless,
            args=[
                "--disable-blink-features=AutomationControlled",
                "--no-sandbox"
            ]
        )

        # Prepara contexto de navegação com geolocalização e permissões
        context_args = {
            "viewport": {"width": 1366, "height": 768},
            "permissions": ["geolocation"],
            "geolocation": GEO_SP,
            "user_agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36"
        }

        # Se houver sessão salva (state.json), carrega automaticamente
        if STATE_FILE.exists():
            context_args["storage_state"] = str(STATE_FILE)
            print(f"[Browser] Carregando sessão salva de '{STATE_FILE}'...")
        else:
            print("[Browser] Nenhuma sessão salva encontrada. Iniciando novo contexto.")

        self.context = await browser.new_context(**context_args)
        self.page = await self.context.new_page()
        return self.page

    async def save_state(self):
        """Salva a sessão atual (cookies, localStorage) em state.json."""
        if self.context:
            await self.context.storage_state(path=str(STATE_FILE))
            print(f"[Browser] Estado da sessão salvo com sucesso em '{STATE_FILE}'.")

    async def close(self):
        if self.context:
            await self.context.close()
        if self.playwright:
            await self.playwright.stop()
        print("[Browser] Navegador encerrado.")
