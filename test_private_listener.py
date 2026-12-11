import os
import time
import requests
from dotenv import load_dotenv

load_dotenv()

TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()

def listen_live():
    print("=======================================================")
    print("        TESTE EM TEMPO REAL DE ESCUTA DO BOT          ")
    print("=======================================================")
    print("Abra o Telegram e converse DIRETO com o bot no privado:")
    print("-> @rak1signal_bot")
    print("Envie a palavra: TESTE")
    print("=======================================================\n")

    base_url = f"https://api.telegram.org/bot{TOKEN}"
    
    print("[Escuta] Aguardando voce enviar 'TESTE' para @rak1signal_bot (60s)...")
    start_time = time.time()
    last_offset = None

    while time.time() - start_time < 60:
        try:
            params = {"timeout": 2}
            if last_offset is not None:
                params["offset"] = last_offset + 1

            res = requests.get(f"{base_url}/getUpdates", params=params, timeout=5).json()

            if res.get("ok") and res.get("result"):
                for update in res["result"]:
                    last_offset = update["update_id"]
                    msg = update.get("message") or update.get("channel_post") or {}
                    text = msg.get("text", "")
                    sender = msg.get("from", {}).get("first_name", "Desconhecido")
                    chat_type = msg.get("chat", {}).get("type", "")
                    chat_id = msg.get("chat", {}).get("id", "")

                    if text:
                        print("\n=======================================================")
                        print(f"[SUCESSO] MENSAGEM CAPTURADA DA API DO TELEGRAM!")
                        print(f"   > Remetente: {sender}")
                        print(f"   > Tipo do Chat: {chat_type} (Chat ID: {chat_id})")
                        print(f"   > Texto Digitado: '{text}'")
                        print("=======================================================\n")

                        # Atualiza no .env
                        update_env_chat_id(str(chat_id))

                        requests.post(f"{base_url}/sendMessage", json={
                            "chat_id": chat_id,
                            "text": f"✅ FUNCIONOU! O robo capturou sua mensagem '{text}' e atualizou o TELEGRAM_CHAT_ID no .env!"
                        })
                        return

        except Exception as e:
            print(f"[Erro]: {e}")

        time.sleep(1)

    print("\n[Timeout] Nenhuma mensagem capturada em 60s.")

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

    print(f"[Config] .env atualizado com TELEGRAM_CHAT_ID={new_chat_id}")

if __name__ == "__main__":
    listen_live()
