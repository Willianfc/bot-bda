import os
import time
import requests
from dotenv import load_dotenv

load_dotenv()

TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()

def setup_chat():
    print("=======================================================")
    print("      CONFIGURAÇÃO AUTOMÁTICA DE CHAT DIRETO TELEGRAM   ")
    print("=======================================================")
    print("Para receber notificações e enviar códigos 2FA diretamente no seu Telegram:\n")
    print("1. Abra seu Telegram no celular ou PC.")
    print("2. Procure pelo bot: @rak1signal_bot")
    print("3. Clique em 'COMEÇAR' ou envie a mensagem: /start")
    print("=======================================================\n")

    if not TOKEN:
        print("[ERRO] TELEGRAM_BOT_TOKEN não encontrado no .env!")
        return

    base_url = f"https://api.telegram.org/bot{TOKEN}"
    print("[Aguardando] Escutando mensagens direcionadas a @rak1signal_bot por até 180 segundos...")

    start_time = time.time()
    last_offset = None

    while time.time() - start_time < 180:
        try:
            params = {"timeout": 2}
            if last_offset is not None:
                params["offset"] = last_offset + 1

            res = requests.get(f"{base_url}/getUpdates", params=params, timeout=5).json()

            if res.get("ok") and res.get("result"):
                for update in res["result"]:
                    last_offset = update["update_id"]
                    msg = update.get("message") or update.get("edited_message") or {}
                    
                    user_chat_id = msg.get("chat", {}).get("id")
                    user_name = msg.get("from", {}).get("first_name", "Usuário")
                    text = msg.get("text", "")

                    if user_chat_id:
                        user_chat_id_str = str(user_chat_id)
                        print("\n=======================================================")
                        print(f"🎉 SEU CHAT PRIVADO FOI CONECTADO COM SUCESSO!")
                        print(f"   > Usuário: {user_name}")
                        print(f"   > Seu Personal Chat ID: {user_chat_id_str}")
                        print(f"   > Mensagem enviada: '{text}'")
                        print("=======================================================\n")

                        # Atualiza o arquivo .env com o Chat ID Pessoal
                        update_env_chat_id(user_chat_id_str)

                        # Envia confirmacao no Telegram
                        confirm_text = f"✅ *CONEXÃO CONCLUÍDA!*\n\nOlá {user_name}! Seu chat privado foi vinculado com sucesso ao Robô Bolsa de Aposta.\n\nAgora todas as solicitações de 2FA e alertas serão enviados diretamente aqui!"
                        requests.post(f"{base_url}/sendMessage", json={"chat_id": user_chat_id_str, "text": confirm_text, "parse_mode": "Markdown"})
                        return

        except Exception as e:
            print(f"[Erro]: {e}")

        time.sleep(1)

    print("\n[Timeout] Nenhuma mensagem enviada para @rak1signal_bot em 180s.")

def update_env_chat_id(new_chat_id: str):
    env_file = ".env"
    if not os.path.exists(env_file):
        return

    with open(env_file, "r", encoding="utf-8") as f:
        lines = f.readlines()

    new_lines = []
    found = False
    for line in lines:
        if line.startswith("TELEGRAM_CHAT_ID="):
            new_lines.append(f"TELEGRAM_CHAT_ID={new_chat_id}\n")
            found = True
        else:
            new_lines.append(line)

    if not found:
        new_lines.append(f"TELEGRAM_CHAT_ID={new_chat_id}\n")

    with open(env_file, "w", encoding="utf-8") as f:
        f.writelines(new_lines)

    print(f"[Config] Arquivo .env atualizado com TELEGRAM_CHAT_ID={new_chat_id}")

if __name__ == "__main__":
    setup_chat()
