import os
from pathlib import Path
from dotenv import load_dotenv

# Carrega arquivo .env se existir
BASE_DIR = Path(__file__).resolve().parent.parent
env_path = BASE_DIR / ".env"
if env_path.exists():
    load_dotenv(env_path)

BDA_USERNAME = os.getenv("BDA_USERNAME", "")
BDA_PASSWORD = os.getenv("BDA_PASSWORD", "")
BDA_URL = os.getenv("BDA_URL", "https://bolsadeaposta.bet.br/fbook/br-pt/spbk")
HEADLESS = os.getenv("HEADLESS", "false").lower() in ("true", "1", "t")
STATE_FILE = BASE_DIR / os.getenv("STATE_FILE", "state.json")
