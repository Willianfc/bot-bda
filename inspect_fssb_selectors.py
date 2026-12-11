import asyncio
from playwright.async_api import async_playwright
from src.config import BDA_URL, STATE_FILE

async def inspect_fssb():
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

        print(f"[InspectFSSB] Acessando {BDA_URL}...")
        await page.goto(BDA_URL, wait_until="domcontentloaded")
        await asyncio.sleep(7)

        # Encontra a iframe do fssb.io
        fssb_frame = None
        for f in page.frames:
            if "fssb.io" in f.url:
                fssb_frame = f
                break

        if not fssb_frame:
            print("[InspectFSSB] ERRO: Iframe fssb.io não encontrada!")
            await browser.close()
            return

        print(f"[InspectFSSB] Iframe encontrada: {fssb_frame.url[:80]}")
        await fssb_frame.wait_for_selector('body', timeout=10000)
        await asyncio.sleep(3)

        # Procura por elementos que contêm odds, placar ou nomes de times
        print("\n--- EXTRAINDO MATCH CARDS DA IFRAME FSSB.IO ---")
        
        # Tenta variados seletores comuns de sportsbook
        event_nodes = await fssb_frame.locator('.bi-event-row, .event-row, [data-test*="event"], .sportsbook-event, div[class*="event-item"]').all()
        if len(event_nodes) == 0:
            # Tenta busca ampla por containers de texto que possuem dois nomes de times
            event_nodes = await fssb_frame.locator('div, section, article').all()

        real_matches = []
        for idx, node in enumerate(event_nodes):
            try:
                if await node.is_visible():
                    txt = (await node.inner_text()).strip()
                    lines = [l.strip() for l in txt.split("\n") if l.strip()]
                    # Verifica se tem padrão de partida (ex: 2 times, odds ou placar)
                    if len(lines) >= 3 and any(c.isdigit() for c in txt) and ("vs" in txt.lower() or len(lines) >= 4):
                        if not any(x in txt.lower() for x in ["termo", "política", "direitos", "download", "cookie"]):
                            real_matches.append({
                                "id": len(real_matches) + 1,
                                "raw": " | ".join(lines[:6])
                            })
            except Exception:
                continue

        print(f"[InspectFSSB] Total de partidas reais encontradas: {len(real_matches)}")
        for rm in real_matches[:15]:
            print(f"  Game #{rm['id']}: {rm['raw']}")

        await browser.close()

if __name__ == "__main__":
    asyncio.run(inspect_fssb())
