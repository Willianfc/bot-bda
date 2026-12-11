import os
import requests
from dotenv import load_dotenv

load_dotenv()
token = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
chat_id = os.getenv("TELEGRAM_CHAT_ID", "").strip()

print(f"[Telegram Test] Bot Token: '{token[:10]}...' (Tamanho: {len(token)})")
print(f"[Telegram Test] Chat ID: '{chat_id}'")

if not token or not chat_id:
    print("[Telegram Test] ERRO: Token ou Chat ID não preenchidos no .env!")
else:
    url = f"https://api.telegram.org/bot{token}/sendMessage"
    payload = {
        "chat_id": chat_id,
        "text": "🔔 Teste de Notificação do Bot Bolsa de Aposta! Se recebeu esta mensagem, responda '123456'."
    }
    try:
        res = requests.post(url, json=payload, timeout=10)
        print(f"[Telegram Test] Response Code: {res.status_code}")
        print(f"[Telegram Test] Response Body: {res.json()}")
    except Exception as e:
        print(f"[Telegram Test] Erro na requisição: {e}")
