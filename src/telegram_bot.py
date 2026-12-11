import os
import time
import requests
from dotenv import load_dotenv

load_dotenv()

TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID", "").strip()

class TelegramManager:
    def __init__(self, token: str = None, chat_id: str = None):
        load_dotenv()
        self.token = token or os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
        self.chat_id = str(chat_id or os.getenv("TELEGRAM_CHAT_ID", "")).strip()
        self.base_url = f"https://api.telegram.org/bot{self.token}" if self.token else ""

    def is_configured(self) -> bool:
        """Verifica se o token e chat_id do Telegram foram configurados."""
        return bool(self.token and self.chat_id)

    def send_message(self, text: str):
        """Envia uma mensagem de texto para o chat/grupo do Telegram."""
        if not self.is_configured():
            return False
        try:
            url = f"{self.base_url}/sendMessage"
            payload = {
                "chat_id": self.chat_id,
                "text": text
            }
            res = requests.post(url, json=payload, timeout=10)
            return res.status_code == 200
        except Exception as e:
            print(f"[Telegram] Erro ao enviar mensagem: {e}")
            return False

    def wait_for_2fa_code(self, timeout_seconds: int = 30) -> str:
        """
        Notifica o Telegram sobre o 2FA e aguarda o usuário responder com o código de 6 dígitos.
        Se não responder em até 30s, faz fallback para o terminal.
        """
        if not self.is_configured():
            print("\n[Telegram] Notificação via Telegram não configurada no .env.")
            print("=======================================================")
            print("[AUTH 2FA] Digite o código de 6 dígitos enviado para seu e-mail:")
            return input(">>> Código: ").strip()

        print("\n[Telegram] Solicitando código 2FA via Telegram...")
        msg = (
            "🔐 BOLSA DE APOSTA - 2FA NECESSÁRIO\n\n"
            "Um novo dispositivo foi detectado na plataforma!\n"
            "Um código de verificação de 6 dígitos foi enviado para seu e-mail.\n\n"
            "👉 Por favor, responda a esta mensagem enviando os 6 dígitos."
        )
        sent = self.send_message(msg)
        if sent:
            print(f"[Telegram] Notificação enviada com SUCESSO para o Telegram ID '{self.chat_id}'!")

        start_time = time.time()
        print(f"[Telegram] Aguardando resposta no Telegram por até {timeout_seconds}s...")

        last_update_id = None

        while time.time() - start_time < timeout_seconds:
            elapsed = int(time.time() - start_time)
            remaining = timeout_seconds - elapsed

            try:
                url = f"{self.base_url}/getUpdates"
                params = {"timeout": 2}
                if last_update_id is not None:
                    params["offset"] = last_update_id + 1

                res = requests.get(url, params=params, timeout=5).json()

                if res.get("ok") and res.get("result"):
                    for update in res["result"]:
                        last_update_id = update["update_id"]
                        
                        # Suporta mensagens normais e mensagens em grupo (channel_post / message)
                        msg_obj = update.get("message") or update.get("channel_post") or {}
                        chat_id_in_msg = str(msg_obj.get("chat", {}).get("id", ""))
                        from_id_in_msg = str(msg_obj.get("from", {}).get("id", ""))
                        text = msg_obj.get("text", "").strip()
                        msg_date = msg_obj.get("date", 0)

                        # Verifica se pertence ao chat_id configurado ou do remetente
                        id_matches = (chat_id_in_msg == self.chat_id) or (from_id_in_msg == self.chat_id)
                        
                        if id_matches and text and msg_date >= (start_time - 10):
                            code_digits = "".join(filter(str.isdigit, text))
                            if len(code_digits) == 6:
                                print(f"[Telegram] Código '{code_digits}' capturado com SUCESSO via Telegram!")
                                self.send_message(f"✅ Código '{code_digits}' capturado! Preenchendo no site...")
                                return code_digits
            except Exception as e:
                print(f"[Telegram] Erro na consulta Telegram: {e}")

            time.sleep(1.5)

        print(f"\n[Telegram] Tempo limite de {timeout_seconds}s atingido sem resposta no Telegram.")
        print("[AUTH 2FA] Solicitando código via terminal...")
        return input(">>> Digite o código de 6 dígitos recebido no e-mail: ").strip()
