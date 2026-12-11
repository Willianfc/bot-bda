import asyncio
from playwright.async_api import async_playwright
from src.config import BDA_URL, STATE_FILE

async def inspect_all_frames():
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

        print(f"[FrameInspect] Acessando {BDA_URL}...")
        await page.goto(BDA_URL, wait_until="domcontentloaded")
        await asyncio.sleep(6)

        # 1. Extrai Saldo Real
        try:
            balance_btn = page.locator('button:has-text("R$"), text="R$"').first
            if await balance_btn.is_visible():
                print(f"[REAL BALANCE]: {await balance_btn.inner_text()}")
        except Exception:
            pass

        print(f"\n[FrameInspect] Total de frames carregadas: {len(page.frames)}")
        for idx, f in enumerate(page.frames):
            print(f"\n--- Frame [{idx}]: {f.url[:100]} ---")
            try:
                # Procura texto contendo times ou partidas
                elements = await f.locator('a, div, p, span, button').all()
                matches = []
                for el in elements:
                    txt = (await el.inner_text()).strip()
                    if len(txt) > 5 and (" vs " in txt.lower() or " - " in txt) and len(txt) < 80:
                        matches.append(txt.replace("\n", " "))
                print(f"  Total de partidas reais encontradas nesta frame: {len(matches)}")
                for m in matches[:5]:
                    print(f"    -> {m}")
            except Exception as e:
                print(f"  Erro ao ler frame: {e}")

        await browser.close()

if __name__ == "__main__":
    asyncio.run(inspect_all_frames())
