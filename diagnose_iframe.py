"""
Script de diagnóstico: navega para a URL de Futebol ao vivo e imprime
o HTML da iframe fssb.io para identificar os seletores reais dos eventos.
"""
import asyncio
import re
import sys
import io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

from playwright.async_api import async_playwright
from pathlib import Path

STATE_FILE = Path("state.json")
URL_FUTEBOL = "https://bolsadeaposta.bet.br/fbook/br-pt/spbk/Futebol?selectedSportTab=LiveEvents"


async def diagnose():
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=False)
        ctx_args = {}
        if STATE_FILE.exists():
            ctx_args["storage_state"] = str(STATE_FILE)

        context = await browser.new_context(**ctx_args)
        page = await context.new_page()

        print(f"[Diag] Navegando para Futebol Ao Vivo...")
        await page.goto(URL_FUTEBOL, wait_until="domcontentloaded")
        print(f"[Diag] Aguardando 8s para iframe carregar...")
        await asyncio.sleep(8)

        print(f"\n[Diag] Frames disponíveis ({len(page.frames)}):")
        for i, f in enumerate(page.frames):
            print(f"  [{i}] {f.url[:100]}")

        # Encontra a frame fssb.io
        fssb_frame = None
        for f in page.frames:
            if "fssb.io" in f.url:
                fssb_frame = f
                break

        if fssb_frame:
            print(f"\n[Diag] Frame fssb.io encontrada: {fssb_frame.url[:100]}")
            print("[Diag] Extraindo HTML parcial para análise...")

            # Pega o HTML completo e salva num arquivo
            html = await fssb_frame.content()
            with open("diag_iframe_html.txt", "w", encoding="utf-8") as f:
                f.write(html)
            print(f"[Diag] HTML salvo em diag_iframe_html.txt ({len(html)} bytes)")

            # Tenta seletores candidatos comuns em sportsbook
            selectors_to_try = [
                "a",
                "div",
                "[class*='event']",
                "[class*='market']",
                "[class*='game']",
                "[class*='match']",
                "[class*='row']",
                "[class*='item']",
                "[class*='card']",
                "[class*='list']",
                "[data-event]",
                "[data-market]",
            ]

            print("\n[Diag] Testando seletores na iframe fssb.io:")
            for sel in selectors_to_try:
                try:
                    nodes = await fssb_frame.locator(sel).all()
                    if len(nodes) > 0:
                        # Pega texto do primeiro elemento visível
                        sample_txt = ""
                        for n in nodes[:3]:
                            if await n.is_visible():
                                sample_txt = (await n.inner_text()).strip()[:80]
                                if sample_txt:
                                    break
                        print(f"  '{sel}': {len(nodes)} elementos | ex: '{sample_txt}'")
                    else:
                        print(f"  '{sel}': 0 elementos")
                except Exception as e:
                    print(f"  '{sel}': ERRO - {e}")
        else:
            print("[Diag] ERRO: Frame fssb.io NAO encontrada!")
            print("[Diag] Tirando screenshot...")
            await page.screenshot(path="diag_screenshot.png")
            print("[Diag] Screenshot salva em diag_screenshot.png")

        await asyncio.sleep(2)
        await browser.close()
        print("[Diag] Concluído!")


if __name__ == "__main__":
    asyncio.run(diagnose())
