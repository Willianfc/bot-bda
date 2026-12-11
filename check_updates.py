import os
import json
import requests
from dotenv import load_dotenv

load_dotenv()
token = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()

print(f"[Check] Token: {token[:10]}...")
r = requests.get(f"https://api.telegram.org/bot{token}/getUpdates").json()
print("[Check] Telegram API getUpdates Response:")
print(json.dumps(r, indent=2, ensure_ascii=False))
