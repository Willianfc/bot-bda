"""
Diagnóstico: descobre a URL da API REST que o site fssb.io usa para buscar eventos ao vivo.
Intercepta as requisições de rede da iframe.
"""
import asyncio, sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
from playwright.async_api import async_playwright
from pathlib import Path
import json

STATE = Path("state.json")
URL_MAIN = "https://bolsadeaposta.bet.br/fbook/br-pt/spbk?selectedDefaultTab=Live&selectedLiveSport=1"

captured_api_calls = []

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

        # Intercepta TODAS as chamadas de rede
        async def on_request(req):
            url = req.url
            if "fssb.io" in url and any(k in url for k in ["live", "event", "sport", "market", "api"]):
                print(f"[NET] {req.method} {url[:120]}")
                captured_api_calls.append(url)

        page.on("request", on_request)

        print(f"[Diag] Navegando para pagina principal logada...")
        await page.goto(URL_MAIN, wait_until="domcontentloaded")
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

        # Aguarda mais para carregar
        await asyncio.sleep(5)

        print(f"\n[Diag] Frames ({len(page.frames)}):")
        for i, f in enumerate(page.frames):
            print(f"  [{i}] {f.url[:120]}")

        # Verifica autenticação
        for f in page.frames:
            if "fssb.io" in f.url:
                print(f"\n[Diag] fssb.io URL: {f.url[:130]}")
                if "operatorToken=logout" in f.url:
                    print("[Diag] PROBLEMA: nao autenticado!")
                else:
                    print("[Diag] Autenticado OK!")
                
                # Conta elementos
                all_divs = await f.locator("div").all()
                print(f"[Diag] Total divs na iframe: {len(all_divs)}")
                
                # Procura elementos de jogos (score, minutos de jogo)
                import re
                count = 0
                for d in all_divs[:500]:
                    try:
                        txt = (await d.inner_text()).strip()
                        # Procura padrões de score (1 - 0, 78 - 58)
                        if re.search(r"\d+\s*[-–]\s*\d+", txt) and 10 < len(txt) < 200:
                            print(f"  [SCORE] {repr(txt[:120])}")
                            count += 1
                            if count >= 15:
                                break
                    except Exception:
                        pass
                break

        print(f"\n[Diag] APIs interceptadas ({len(captured_api_calls)}):")
        for url in captured_api_calls[:20]:
            print(f"  {url[:130]}")

        await browser.close()

asyncio.run(test())
