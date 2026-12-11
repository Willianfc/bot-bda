import os
import time
import requests
from dotenv import load_dotenv

load_dotenv()

TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
CHAT_ID = os.getenv("TELEGRAM_CHAT_ID", "").strip()

def run_telegram_listener():
    print("=======================================================")
    print("      DIAGNÓSTICO E ESCUTA DO TELEGRAM BOT            ")
    print("=======================================================")
    print(f"Token: {TOKEN[:10]}...")
    print(f"Chat ID: {CHAT_ID}")
    print("-------------------------------------------------------")

    if not TOKEN:
        print("[ERRO] TELEGRAM_BOT_TOKEN não está preenchido no .env!")
        return

    base_url = f"https://api.telegram.org/bot{TOKEN}"

    # 1. Testa me (informações do Bot)
    try:
        me_res = requests.get(f"{base_url}/getMe").json()
        if me_res.get("ok"):
            bot_info = me_res["result"]
            print(f"[Bot Info] Nome: '{bot_info.get('first_name')}' | Username: @{bot_info.get('username')}")
    except Exception as e:
        print(f"[Erro getMe]: {e}")

    # 2. Envia mensagem com instrução clara de resposta
    send_url = f"{base_url}/sendMessage"
    prompt_text = (
        "🧪 *TESTE DE COMUNICAÇÃO DO BOT*\n\n"
        "Se o bot estiver em um grupo ou se a privacidade estiver ativa, você tem 2 formas fáceis de responder:\n\n"
        "1️⃣ *Opção 1:* RESPONDA diretamente a esta mensagem (pressione e segure esta mensagem -> 'Responder') enviando qualquer texto.\n"
        "2️⃣ *Opção 2:* Envie como comando iniciando com barra `/` (ex: `/123456` ou `/teste`)."
    )
    
    try:
        r = requests.post(send_url, json={"chat_id": CHAT_ID, "text": prompt_text, "parse_mode": "Markdown"})
        if r.status_code == 200:
            print("[Sucesso] Mensagem com instruções enviada para o Telegram!")
        else:
            requests.post(send_url, json={"chat_id": CHAT_ID, "text": prompt_text.replace("*", "")})
    except Exception as e:
        print(f"[Erro Envio]: {e}")

    print("\n[Escuta] Aguardando você responder no Telegram por 60 segundos...")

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
                    
                    msg_obj = update.get("message") or update.get("channel_post") or update.get("edited_message") or {}
                    text_captured = msg_obj.get("text", "").strip()
                    sender = msg_obj.get("from", {}).get("first_name", "Desconhecido")
                    
                    if text_captured:
                        print("\n=======================================================")
                        print(f"🎉 SUCESSO! MENSAGEM CAPTURADA DO TELEGRAM!")
                        print(f"   > Remetente: {sender}")
                        print(f"   > Texto Capturado: '{text_captured}'")
                        print("=======================================================\n")
                        
                        confirm_msg = f"✅ RECEBI SUA MENSAGEM COM SUCESSO: '{text_captured}'"
                        requests.post(send_url, json={"chat_id": CHAT_ID, "text": confirm_msg})
                        return

        except Exception as e:
            print(f"[Erro Consulta]: {e}")

        time.sleep(1)

    print("\n[Timeout] Nenhuma mensagem capturada em 60s.")

if __name__ == "__main__":
    run_telegram_listener()
