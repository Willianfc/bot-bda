"""
Diagnóstico: usa a sessão salva no state.json e verifica se o operatorToken
muda para logado ao navegar com os cookies certos.
"""
import asyncio, sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
from playwright.async_api import async_playwright
from pathlib import Path
import json

STATE = Path("state.json")
URL = "https://bolsadeaposta.bet.br/fbook/br-pt/spbk/Futebol?selectedSportTab=LiveEvents"

async def test():
    # Lê os cookies do state.json
    with open(STATE, encoding="utf-8") as f:
        state = json.load(f)
    cookies = state.get("cookies", [])
    print(f"[Diag] Cookies carregados do state.json: {len(cookies)}")
    # Imprime os nomes dos cookies relevantes
    for c in cookies:
        if any(k in c.get("name","").lower() for k in ["token","auth","session","user","bda"]):
            print(f"  Cookie: {c['name']} = {c['value'][:30]}... (domain: {c.get('domain','')})")

    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=False)
        ctx = await browser.new_context(
            viewport={"width": 1366, "height": 768},
            permissions=["geolocation"],
            geolocation={"latitude": -23.55052, "longitude": -46.633308},
            storage_state=str(STATE)
        )
        page = await ctx.new_page()

        print(f"\n[Diag] Navegando para {URL}")
        await page.goto(URL, wait_until="domcontentloaded")
        await asyncio.sleep(5)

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
                    await asyncio.sleep(5)
                    break
            except Exception:
                pass

        # Aguarda mais um pouco para a iframe carregar com token
        await asyncio.sleep(5)
        
        print(f"\n[Diag] Frames ({len(page.frames)}):")
        for i, f in enumerate(page.frames):
            print(f"  [{i}] {f.url[:120]}")

        # Verifica se o usuário está logado na página principal
        try:
            bal = page.locator('button:has-text("R$"), [class*="balance"]').first
            if await bal.is_visible(timeout=3000):
                txt = await bal.inner_text()
                print(f"\n[Diag] Balance detectado: {txt.strip()[:50]}")
                print("[Diag] Sessao LOGADA!")
            else:
                print("[Diag] Balance NAO encontrado - sessao pode estar expirada")
        except Exception as e:
            print(f"[Diag] Balance check error: {e}")

        # Verifica fssb.io
        for f in page.frames:
            if "fssb.io" in f.url:
                print(f"\n[Diag] fssb frame: {f.url[:130]}")
                if "operatorToken=logout" in f.url:
                    print("[Diag] PROBLEMA: operatorToken=logout - nao autenticado na iframe!")
                else:
                    print("[Diag] operatorToken parece OK!")
                
                # Tenta extrair elementos
                divs = await f.locator("div").all()
                print(f"[Diag] Divs na iframe: {len(divs)}")
                for d in divs[:20]:
                    try:
                        txt = (await d.inner_text()).strip()
                        if 5 < len(txt) < 200:
                            print(f"  -> {repr(txt[:100])}")
                    except Exception:
                        pass
                break

        await browser.close()

asyncio.run(test())
