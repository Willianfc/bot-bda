import asyncio
from playwright.async_api import Page
from src.config import BDA_URL, BDA_USERNAME, BDA_PASSWORD
from src.browser import BrowserManager

class AuthManager:
    def __init__(self, page: Page, browser_manager: BrowserManager):
        self.page = page
        self.bm = browser_manager

    async def handle_initial_popups(self):
        """Lida com os popups iniciais (18+, localização e cookies)."""
        print("[Auth] Verificando popups iniciais...")

        # 1. Popup 18+
        try:
            btn_18 = self.page.locator('button:has-text("SIM")').first
            if await btn_18.is_visible(timeout=3000):
                print("[Auth] Popup 18+ detectado. Clicando em 'SIM'...")
                await btn_18.click()
                await asyncio.sleep(2)
        except Exception:
            pass

        # 2. Popup de Permissão de Localização (bloqueia iframe fssb.io)
        await self.handle_location_popup()

        # Limpa qualquer backdrop do Angular que possa ter ficado no DOM
        try:
            await self.page.evaluate("""() => {
                document.querySelectorAll('.cdk-overlay-backdrop').forEach(el => el.remove());
            }""")
            await asyncio.sleep(0.5)
        except Exception:
            pass

    async def handle_location_popup(self):
        """Clica em 'Continuar usando localizacao via endereco IP' para liberar a iframe fssb.io."""
        try:
            # Link/botão de localização via IP (aparece quando falta permissão de GPS)
            loc_btn = self.page.locator(
                'a:has-text("Continuar usando a localização via endereço IP"), '
                'button:has-text("Continuar usando a localização via endereço IP"), '
                'a:has-text("Continuar usando"), '
                'text=via endereço IP'
            ).first
            if await loc_btn.is_visible(timeout=3000):
                print("[Auth] Popup de localizacao detectado. Clicando em 'Continuar via IP'...")
                await loc_btn.click()
                await asyncio.sleep(3)
                print("[Auth] Localizacao via IP confirmada. iframe fssb.io deve carregar.")
        except Exception:
            pass

    async def is_logged_in(self) -> bool:
        """Verifica se o usuário já está autenticado procurando indicadores positivos."""
        try:
            logged_indicators = self.page.locator(
                'button:has-text("Depositar"), a:has-text("Depositar"), [class*="balance"], [class*="user-name"], a[href*="logout"], [class*="deposit"]'
            ).first
            if await logged_indicators.is_visible(timeout=3000):
                return True
        except Exception:
            pass
        return False

    async def get_user_balance(self) -> str:
        """Captura o saldo da conta exibido no topo da página."""
        try:
            balance_elem = self.page.locator('[class*="balance"], [class*="wallet"], button:has-text("R$"), div:has-text("R$")').first
            if await balance_elem.is_visible(timeout=3000):
                text = await balance_elem.inner_text()
                lines = [l.strip() for l in text.split("\n") if "R$" in l or any(c.isdigit() for c in l)]
                if lines:
                    return lines[0]
                return text.strip()
        except Exception:
            pass
        return "R$ --"

    async def login(self, username: str = BDA_USERNAME, password: str = BDA_PASSWORD):
        """Realiza o fluxo completo de login e 2FA se necessário."""
        print(f"[Auth] Acessando {BDA_URL}...")
        await self.page.goto(BDA_URL, wait_until="domcontentloaded")
        await asyncio.sleep(4)

        # Lida com popups de idade, cookies e localizacao
        await self.handle_initial_popups()

        if await self.is_logged_in():
            print("[Auth] Usuário já está logado na plataforma!")
            return True

        print("[Auth] Abrindo modal de login...")
        
        # Dispara clique direto via JS no botão #login-sidebar
        await self.page.evaluate("""() => {
            const btn = document.querySelector('#login-sidebar') || document.querySelector('.btn--login');
            if (btn) btn.click();
        }""")
        await asyncio.sleep(3)

        # Localiza os campos dentro do modal aberto do Angular
        print("[Auth] Preenchendo credenciais no modal...")
        modal = self.page.locator('.cdk-overlay-container, dialog, .login-modal').last
        input_user = modal.locator('input[type="text"], input[name*="user"], input[name*="login"], input[placeholder*="Usuário"], input[placeholder*="CPF"]').first
        input_pass = modal.locator('input[type="password"]').first

        if not username or not password:
            print("\n[Auth] ALERTA: Credenciais não encontradas no .env!")
            username = input("Digite seu Usuário/CPF da Bolsa de Aposta: ").strip()
            password = input("Digite sua Senha: ").strip()

        await input_user.wait_for(state="visible", timeout=8000)
        await input_user.fill(username)
        await input_pass.fill(password)
        print(f"[Auth] Credenciais de '{username}' preenchidas.")

        # Clica no botão de submeter o login
        submit_btn = modal.locator('button[type="submit"], button.btn--login, button:has-text("LOGIN"), button:has-text("ENTRAR")').first
        await submit_btn.click(force=True)
        await asyncio.sleep(4)

        # Verifica se solicitou o Código 2FA por e-mail
        await self.check_and_handle_2fa()

        # Salva o estado da sessão em state.json
        await self.bm.save_state()
        print("[Auth] Login concluído com sucesso!")
        return True

    async def check_and_handle_2fa(self):
        """Verifica se apareceu a tela de código 2FA e solicita ao usuário no Telegram ou no terminal."""
        try:
            modal = self.page.locator('.cdk-overlay-container').last
            
            # Seleciona as 6 caixinhas específicas de código (inputs do tipo 'tel')
            code_inputs = await modal.locator('input[type="tel"], input[maxlength="1"]').all()
            if len(code_inputs) == 0:
                code_inputs = await modal.locator('input[type="text"], input[type="number"]').all()
            
            if len(code_inputs) > 0:
                from src.telegram_bot import TelegramManager
                tg = TelegramManager()

                code = tg.wait_for_2fa_code(timeout_seconds=30)

                print(f"[Auth 2FA] Preenchendo os 6 dígitos '{code}' nas caixinhas 2FA...")
                
                # Preenche individualmente cada uma das 6 caixas de texto de 2FA
                if len(code_inputs) >= 6 and len(code) >= 6:
                    for idx, char in enumerate(code[:6]):
                        await code_inputs[idx].focus()
                        await code_inputs[idx].fill(char)
                        await asyncio.sleep(0.1)
                else:
                    await code_inputs[0].fill(code)

                await asyncio.sleep(1)

                # Clica no botão ENTRAR do modal 2FA
                print("[Auth 2FA] Clicando no botão ENTRAR para validar dispositivo...")
                confirm_btn = modal.locator('button:has-text("ENTRAR"), button:has-text("Confirmar"), button[type="submit"]').last
                await confirm_btn.click(force=True)
                await asyncio.sleep(5)

                if tg.is_configured():
                    tg.send_message("🎉 *Login efetuado com SUCESSO na Bolsa de Aposta!* A sessão foi salva no robô.")
        except Exception as e:
            print(f"[Auth 2FA] Informação: {e}")

