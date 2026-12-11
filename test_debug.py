import asyncio
from playwright.async_api import async_playwright
from src.config import BDA_URL, BDA_USERNAME, BDA_PASSWORD

async def test_perfect_login_modal():
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=False)
        context = await browser.new_context(
            viewport={"width": 1366, "height": 768},
            permissions=["geolocation"],
            geolocation={"latitude": -23.55052, "longitude": -46.633308}
        )
        page = await context.new_page()
        print(f"[LoginTest] Acessando {BDA_URL}...")
        await page.goto(BDA_URL, wait_until="domcontentloaded")
        await asyncio.sleep(4)

        # 1. Clicar no SIM (18+) se presente
        btn_18 = page.locator('button:has-text("SIM")').first
        if await btn_18.is_visible(timeout=3000):
            print("[LoginTest] 1. Clicando no SIM (18+)...")
            await btn_18.click()
            await asyncio.sleep(2)

        # 2. Limpar qualquer backdrop inicial
        await page.evaluate("""() => {
            document.querySelectorAll('.cdk-overlay-backdrop').forEach(el => el.remove());
        }""")
        await asyncio.sleep(1)

        # 3. Disparar o clique no botão de login do topo (#login-sidebar)
        print("[LoginTest] 2. Abrindo Modal de Login via JS no #login-sidebar...")
        await page.evaluate("""() => {
            const btn = document.querySelector('#login-sidebar') || document.querySelector('.btn--login');
            if (btn) btn.click();
        }""")
        await asyncio.sleep(3)

        # 4. Localizar campos dentro do Modal do Angular (.cdk-overlay-container ou modal de login)
        print("[LoginTest] 3. Preenchendo credenciais no Modal...")
        modal = page.locator('.cdk-overlay-container, dialog, .login-modal').last
        
        input_user = modal.locator('input[type="text"], input[name*="user"], input[name*="login"], input[placeholder*="Usuário"], input[placeholder*="CPF"]').first
        input_pass = modal.locator('input[type="password"]').first

        await input_user.wait_for(state="visible", timeout=5000)
        await input_user.fill(BDA_USERNAME)
        await input_pass.fill(BDA_PASSWORD)
        print(f"[LoginTest] Credenciais preenchidas com sucesso para '{BDA_USERNAME}'.")

        # 5. Localizar o botão SUBMIT exclusivo de DENTRO do modal
        submit_btn = modal.locator('button[type="submit"], button.btn--login, button:has-text("LOGIN"), button:has-text("ENTRAR")').first
        print("[LoginTest] 4. Clicando no botão Entrar/Submit DO MODAL...")
        await submit_btn.click(force=True)
        await asyncio.sleep(5)

        # Salva screenshot do resultado
        await page.screenshot(path="login_result_success.png")
        print("[LoginTest] Screenshot salva em login_result_success.png!")

        # 6. Verifica se solicitou o 2FA por e-mail
        code_input = page.locator('.cdk-overlay-container input[placeholder*="código"], input[name*="code"], input[name*="otp"]').first
        if await code_input.is_visible(timeout=3000):
            print("\n=======================================================")
            print("[LOGIN SUCCESS] TELA DE 2FA DETECTADA COM SUCESSO!")
            print("=======================================================\n")

        await browser.close()

if __name__ == "__main__":
    asyncio.run(test_perfect_login_modal())
