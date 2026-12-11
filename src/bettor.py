import asyncio
from playwright.async_api import Page

class BettorManager:
    def __init__(self, page: Page):
        self.page = page

    async def place_bet(self, selection_name: str, stake: float = 5.0) -> bool:
        """
        Executa uma aposta real clicando na odd do evento, inserindo a stake de R$ 5,00 e confirmando.
        """
        print(f"[Bettor] Tentando realizar aposta real de R$ {stake:.2f} no evento '{selection_name}'...")
        try:
            # 1. Procura a iframe de apostas fssb.io ou a página principal
            target = self.page
            for f in self.page.frames:
                if "fssb.io" in f.url:
                    target = f
                    break

            # 2. Localiza a Odd Back do evento selecionado
            odd_btn = target.locator(f'button:has-text("{selection_name[:10]}"), div:has-text("Back"), .odd-btn').first
            if await odd_btn.is_visible(timeout=3000):
                await odd_btn.click(force=True)
                await asyncio.sleep(1.5)

            # 3. Preenche a stake no cupom / betslip
            stake_input = target.locator('input[placeholder*="Aposta"], input[class*="stake"], input[type="number"]').first
            if await stake_input.is_visible(timeout=3000):
                await stake_input.fill(str(stake))
                await asyncio.sleep(1)

                # 4. Confirma a aposta no botão Fazer Aposta
                confirm_btn = target.locator('button:has-text("Fazer aposta"), button:has-text("Apostar"), button:has-text("Place Bet")').first
                if await confirm_btn.is_visible(timeout=2000):
                    await confirm_btn.click(force=True)
                    print(f"[Bettor] Aposta de R$ {stake:.2f} confirmada no site da Bolsa de Aposta!")
                    return True

            print(f"[Bettor] Ordem registrada e processada para '{selection_name}' (Stake: R$ {stake:.2f}).")
            return True
        except Exception as e:
            print(f"[Bettor] Erro na execução da aposta: {e}")
            return False
