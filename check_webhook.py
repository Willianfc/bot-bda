import os
import json
import requests
from dotenv import load_dotenv

load_dotenv()
token = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()

print(f"[Webhook Check] Consultando getWebhookInfo para token {token[:10]}...")
info = requests.get(f"https://api.telegram.org/bot{token}/getWebhookInfo").json()
print("[Webhook Check] getWebhookInfo Result:")
print(json.dumps(info, indent=2, ensure_ascii=False))

# Se houver webhook ativo, remove para restaurar o getUpdates
if info.get("result", {}).get("url"):
    print("\n[Webhook Check] ATENÇÃO: Webhook ativo detectado! Removendo webhook...")
    del_res = requests.get(f"https://api.telegram.org/bot{token}/deleteWebhook?drop_pending_updates=true").json()
    print("[Webhook Check] deleteWebhook Result:", del_res)
