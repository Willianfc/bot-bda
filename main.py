import sys
import asyncio
import argparse
from src.browser import BrowserManager
from src.auth import AuthManager
from src.scraper import ScraperManager
from src.bettor import BettorManager
from src.config import BDA_URL, BDA_USERNAME

async def run_login_flow(bm: BrowserManager):
    page = await bm.start()
    auth = AuthManager(page, bm)
    success = await auth.login()
    if success:
        print("\n[Sucesso] Login realizado com sucesso! Sessão salva em 'state.json'.")
        print("[Navegador] Mantendo a janela aberta por 10 segundos para você visualizar a sua conta logada no site...")
        await asyncio.sleep(10)
    await bm.close()

async def run_scrape_flow(bm: BrowserManager):
    page = await bm.start()
    auth = AuthManager(page, bm)
    
    # Navega ate o site e lida com popups se surgirem
    await page.goto(BDA_URL, wait_until="domcontentloaded")
    await auth.handle_initial_popups()

    scraper = ScraperManager(page)
    events = await scraper.fetch_live_events()

    print("\n--- Eventos Ao Vivo Capturados ---")
    if not events:
        print("Nenhum evento ao vivo identificado no momento ou formato de página dinamico.")
    else:
        for ev in events:
            print(f"[{ev['id']}] {ev['raw_info']}")

    await bm.close()

async def main():
    parser = argparse.ArgumentParser(description="Bot Bolsa de Aposta (.bet.br)")
    parser.add_argument("--login", action="store_true", help="Executa o fluxo de Login e 2FA para salvar a sessão.")
    parser.add_argument("--scrape", action="store_true", help="Navega e captura jogos ao vivo.")
    parser.add_argument("--web", action="store_true", help="Inicia o Dashboard Web Frontend em http://localhost:8000")
    parser.add_argument("--headless", action="store_true", help="Executa o navegador em modo invisível (headless).")

    args = parser.parse_args()

    bm = BrowserManager(headless=args.headless)

    if args.login:
        await run_login_flow(bm)
    elif args.scrape:
        await run_scrape_flow(bm)
    elif args.web:
        import uvicorn
        from server import app
        print("\n🚀 Iniciando Dashboard Web em http://localhost:8000 ...")
        uvicorn.run(app, host="127.0.0.1", port=8000)
    else:
        print("=== BOT BOLSA DE APOSTA (BDA) ===")
        print("1. Realizar Login e Salvar Sessão (com 2FA)")
        print("2. Coletar Eventos Ao Vivo")
        print("3. Iniciar Dashboard Web (http://localhost:8000)")
        print("4. Sair")
        
        opcao = input("\nEscolha uma opção (1/2/3/4): ").strip()
        if opcao == "1":
            await run_login_flow(bm)
        elif opcao == "2":
            await run_scrape_flow(bm)
        elif opcao == "3":
            import uvicorn
            from server import app
            print("\n🚀 Iniciando Dashboard Web em http://localhost:8000 ...")
            uvicorn.run(app, host="127.0.0.1", port=8000)
        else:
            print("Saindo...")

if __name__ == "__main__":
    asyncio.run(main())
