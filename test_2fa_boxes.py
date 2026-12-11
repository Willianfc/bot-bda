import asyncio
from playwright.async_api import async_playwright
from src.config import BDA_URL, BDA_USERNAME, BDA_PASSWORD

async def test_fill_tel_inputs():
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=False)
        context = await browser.new_context(
            viewport={"width": 1366, "height": 768},
            permissions=["geolocation"],
            geolocation={"latitude": -23.55052, "longitude": -46.633308}
        )
        page = await context.new_page()
        print(f"[Test2FA] Acessando {BDA_URL}...")
        await page.goto(BDA_URL, wait_until="domcontentloaded")
        await asyncio.sleep(4)

        # 1. Popup 18+
        btn_18 = page.locator('button:has-text("SIM")').first
        if await btn_18.is_visible(timeout=3000):
            await btn_18.click()
            await asyncio.sleep(2)

        # 2. Abrir Login
        await page.evaluate("""() => {
            document.querySelectorAll('.cdk-overlay-backdrop').forEach(el => el.remove());
            const btn = document.querySelector('#login-sidebar') || document.querySelector('.btn--login');
            if (btn) btn.click();
        }""")
        await asyncio.sleep(3)

        # 3. Preencher Login
        modal = page.locator('.cdk-overlay-container').last
        input_user = modal.locator('input[type="text"]').first
        input_pass = modal.locator('input[type="password"]').first

        await input_user.fill(BDA_USERNAME)
        await input_pass.fill(BDA_PASSWORD)

        submit_btn = modal.locator('button[type="submit"], button.btn--login, button:has-text("ENTRAR")').first
        await submit_btn.click(force=True)
        await asyncio.sleep(4)

        # 4. Preencher as 6 caixas de type="tel" do 2FA
        modal_2fa = page.locator('.cdk-overlay-container').last
        tel_inputs = await modal_2fa.locator('input[type="tel"]').all()

        print(f"[Test2FA] Encontradas {len(tel_inputs)} caixas de texto 2FA (input[type='tel']).")

        test_code = "152563"
        if len(tel_inputs) >= 6:
            print(f"[Test2FA] Preenchendo o código '{test_code}' nas 6 caixas...")
            for idx, char in enumerate(test_code):
                await tel_inputs[idx].focus()
                await tel_inputs[idx].fill(char)
                await asyncio.sleep(0.1)

            await page.screenshot(path="after_filling_2fa_boxes.png")
            print("[Test2FA] Screenshot salva em after_filling_2fa_boxes.png")

            # Clica no botão ENTRAR do modal 2FA
            confirm_btn = modal_2fa.locator('button:has-text("ENTRAR"), button[type="submit"]').last
            print("[Test2FA] Clicando no botão ENTRAR do modal 2FA...")
            await confirm_btn.click(force=True)
            await asyncio.sleep(6)

            # Salva o estado da sessão
            await context.storage_state(path="state.json")
            print("[Test2FA] Sessão salva em state.json!")

            await page.screenshot(path="after_2fa_login_confirmed.png")
            print("[Test2FA] Screenshot pós-login salva em after_2fa_login_confirmed.png")

        await browser.close()

if __name__ == "__main__":
    asyncio.run(test_fill_tel_inputs())
