"""Script de diagnóstico rápido - inspeciona o HTML real da iframe fssb.io"""
import asyncio, sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
from playwright.async_api import async_playwright
from pathlib import Path

STATE = Path("state.json")
URL = "https://bolsadeaposta.bet.br/fbook/br-pt/spbk/Futebol?selectedSportTab=LiveEvents"

async def test():
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=False)
        ctx_args = {
            "viewport": {"width": 1366, "height": 768},
            "permissions": ["geolocation"],
            "geolocation": {"latitude": -23.55052, "longitude": -46.633308}
        }
        if STATE.exists():
            ctx_args["storage_state"] = str(STATE)

        ctx = await browser.new_context(**ctx_args)
        page = await ctx.new_page()

        print(f"[Diag] Abrindo {URL}")
        await page.goto(URL, wait_until="domcontentloaded")
        await asyncio.sleep(3)

        # Handle location popup
        for sel in [
            'a:has-text("Continuar usando a localização via endereço IP")',
            'a:has-text("Continuar usando")',
        ]:
            try:
                btn = page.locator(sel).first
                if await btn.is_visible(timeout=2000):
                    await btn.click()
                    print(f"[Diag] Clicou: {sel}")
                    await asyncio.sleep(4)
                    break
            except Exception:
                pass

        await asyncio.sleep(3)
        frames = page.frames
        print(f"\n[Diag] {len(frames)} frames encontradas:")
        for i, f in enumerate(frames):
            print(f"  [{i}] {f.url[:100]}")

        # Encontra fssb.io
        fssb = None
        for f in frames:
            if "fssb.io" in f.url:
                fssb = f
                break

        if not fssb:
            print("[Diag] ERRO: fssb.io nao encontrada - salvando screenshot")
            await page.screenshot(path="diag2.png")
            await browser.close()
            return

        print(f"\n[Diag] fssb.io: {fssb.url[:100]}")

        # Inspecionar seletores na iframe
        for sel in ["a", "li", "div"]:
            nodes = await fssb.locator(sel).all()
            print(f"\n[Diag] Seletor '{sel}': {len(nodes)} elementos")
            count = 0
            for n in nodes[:100]:
                try:
                    if await n.is_visible():
                        txt = (await n.inner_text()).strip()
                        if txt and 8 < len(txt) < 180:
                            print(f"   {count}: {repr(txt[:120])}")
                            count += 1
                            if count >= 10:
                                break
                except Exception:
                    pass

        await browser.close()
        print("[Diag] Concluido!")

asyncio.run(test())
