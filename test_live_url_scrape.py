import asyncio
from playwright.async_api import async_playwright
from src.config import STATE_FILE

URLS = {
    "Futebol": "https://bolsadeaposta.bet.br/fbook/br-pt/spbk/Futebol?selectedSportTab=LiveEvents",
    "Basquete": "https://bolsadeaposta.bet.br/fbook/br-pt/spbk/Basquete?selectedSportTab=LiveEvents",
    "Tênis": "https://bolsadeaposta.bet.br/fbook/br-pt/spbk/T%C3%AAnis?selectedSportTab=LiveEvents"
}

async def test_exact_urls():
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=False)
        context_args = {
            "viewport": {"width": 1366, "height": 768},
            "permissions": ["geolocation"],
            "geolocation": {"latitude": -23.55052, "longitude": -46.633308}
        }
        if STATE_FILE.exists():
            context_args["storage_state"] = str(STATE_FILE)

        context = await browser.new_context(**context_args)
        page = await context.new_page()

        for sport_name, url in URLS.items():
            print(f"\n=======================================================")
            print(f"[ScrapeURL] Navegando para {sport_name} Ao Vivo:")
            print(f"[URL]: {url}")
            print("=======================================================")

            await page.goto(url, wait_until="domcontentloaded")
            await asyncio.sleep(5)

            # Procura iFrames filhas (fssb.io)
            spbk_frame = None
            for f in page.frames:
                if "fssb.io" in f.url:
                    spbk_frame = f
                    break

            if spbk_frame:
                print(f"[ScrapeURL] Frame do Sportsbook conectada: {spbk_frame.url[:70]}")
                try:
                    await spbk_frame.wait_for_selector('body', timeout=5000)
                    await asyncio.sleep(2)
                    nodes = await spbk_frame.locator('div[class*="event"], div[class*="match"], div[class*="game"]').all()
                    print(f"[ScrapeURL] Total de elementos de jogos na iframe: {len(nodes)}")

                    extracted = []
                    for idx, n in enumerate(nodes[:20]):
                        txt = (await n.inner_text()).strip()
                        lines = [l.strip() for l in txt.split("\n") if l.strip()]
                        if len(lines) >= 2:
                            extracted.append(" | ".join(lines[:4]))

                    print(f"[ScrapeURL] Amostra de jogos {sport_name} capturados ({len(extracted)}):")
                    for ex in extracted[:5]:
                        print(f"  -> {ex}")
                except Exception as e:
                    print(f"[ScrapeURL] Erro ao ler iframe: {e}")

            # Salva screenshot
            filename = f"live_{sport_name.lower()}_screenshot.png"
            await page.screenshot(path=filename)
            print(f"[ScrapeURL] Screenshot salva em {filename}")

        await browser.close()

if __name__ == "__main__":
    asyncio.run(test_exact_urls())
