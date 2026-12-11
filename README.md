# 🎯 Bot Bolsa de Aposta — Live Betting Automation

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Ko-fi](https://img.shields.io/badge/Ko--fi-Support%20Me-ff5f5f?logo=ko-fi)](https://ko-fi.com/williandev)

Automation bot for the **Bolsa de Aposta** (bolsadeaposta.bet.br) sportsbook. It uses
Playwright to log in (with Telegram-assisted 2FA), captures live match data by
intercepting the site's own API traffic, detects betting signals with 3 rule-based
strategies and can place fixed-stake bets automatically — all monitored from a
local web dashboard.

> ⚠️ **Disclaimer:** This project involves real-money betting automation. Use at
> your own risk and responsibility. Respect the platform's terms of service and
> your local gambling laws.

## ✨ Features

- **Automated login + 2FA** — fills credentials, handles age/location/cookie popups, and requests the 6-digit e-mail code through Telegram (with terminal fallback). Session saved to `state.json`.
- **Live data scraping** — intercepts internal HTTP endpoints (`inplay-info`, FSSB lists, event catalogue) for Football, Basketball and Tennis.
- **3 betting strategies** — Football (≥2-goal lead at ≥65'), Basketball (≥15-point lead, ≥50 total pts), Tennis (set lead + ≥2 games lead).
- **Auto-betting loop** — checks every 12s and places a fixed R$ 5.00 stake when a signal fires (one bet per event).
- **Web dashboard** — FastAPI + vanilla JS panel showing live balance, event cards per sport, triggered signals and execution console.
- **Telegram notifications** — bet confirmations and 2FA flow via Telegram bot.
- **BigData collector** — JSONL snapshots of live events every 30s for later analysis.

## 🧰 Stack

- **Python 3.11+** — Playwright, FastAPI, Uvicorn, Pydantic, Requests, python-dotenv
- **Frontend** — Vanilla HTML/CSS/JS dashboard served by FastAPI
- **Telegram Bot API** — notifications and remote 2FA code input

## 🚀 Getting Started

```bash
# 1. Clone and enter the project
git clone https://github.com/williandev/bot-bda-new.git
cd bot-bda-new

# 2. Create a virtual environment and install dependencies
python -m venv venv
venv\Scripts\activate        # Windows
# source venv/bin/activate   # Linux/macOS
pip install -r requirements.txt
playwright install chromium

# 3. Configure environment
cp .env.example .env         # fill in your credentials (see below)

# 4. First run — login & save session
python main.py --login

# 5. Scrape live events
python main.py --scrape

# 6. Launch the dashboard + auto-betting bot
python main.py --web         # http://localhost:8000
```

Running `python main.py` without flags shows an interactive menu with the same options.

## ⚙️ Configuration

All settings live in `.env` (never commit this file — use `.env.example` as template):

| Variable | Description | Where to get it |
|---|---|---|
| `BDA_USERNAME` | Your Bolsa de Aposta username/CPF | Your account on the platform |
| `BDA_PASSWORD` | Your account password | Your account on the platform |
| `BDA_URL` | Sportsbook URL | Pre-filled (bolsadeaposta.bet.br) |
| `HEADLESS` | `true`/`false` — run browser hidden | Optional, default `false` |
| `STATE_FILE` | Playwright session file path | Optional, default `state.json` |
| `TELEGRAM_BOT_TOKEN` | Token for notifications + 2FA | Create a bot with [@BotFather](https://t.me/BotFather) on Telegram |
| `TELEGRAM_CHAT_ID` | Your personal chat ID | Talk to [@userinfobot](https://t.me/userinfobot) on Telegram |

## 📁 Project Structure

```
bot-bda-new/
├── main.py                  # CLI entrypoint (login / scrape / web)
├── server.py                # FastAPI server + auto-betting loop
├── src/
│   ├── browser.py           # Playwright browser manager
│   ├── auth.py              # Login, popups, 2FA handling
│   ├── scraper.py           # Live event scraper (network interception)
│   ├── bettor.py            # Bet placement automation
│   ├── strategies.py        # 3 rule-based signal strategies
│   ├── telegram_bot.py      # Telegram notifications + 2FA helper
│   ├── bigdata_collector.py # JSONL event snapshots
│   └── config.py            # .env loading
├── web/                     # Dashboard frontend (HTML/CSS/JS)
├── doc1.md                  # Technical docs: intercepted endpoints
├── requirements.txt
└── .env.example
```

## ⚠️ Known Limitations

- Depends on the site's internal (undocumented) endpoints — DOM/API changes can break the scraper.
- 2FA by e-mail is required on first login per device; the bot waits 30s for a Telegram reply before falling back to terminal input.
- Fixed stake of R$ 5.00 is hardcoded in the strategies.
- Only bolsadeaposta.bet.br is supported.

## ☕ Support this project

This project is open-source and free. If it helped you, consider supporting —
it helps keep development going and new bots coming.

[![Ko-fi](https://ko-fi.com/img/githubbutton_sm.svg)](https://ko-fi.com/williandev)

**Crypto donations**

| Coin | Address |
|------|---------|
| Solana (SOL) | `G72iZdL88jHPgU3N2nPACVea9vrXJnMPBEwFp7MKg1S3` |
| Ethereum (ETH) | `0x9B61b863a3B88feCb98F7530e6Caf7D620a35E6f` |
| Bitcoin (BTC) | `bc1qc7ds7jtypuc9tu09x8txvx5pfxaap8qtae7at7` |

**Contact:** willianfcamara.dev@gmail.com

---

# 🎯 Bot Bolsa de Aposta — Automação de Apostas Ao Vivo

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Ko-fi](https://img.shields.io/badge/Ko--fi-Apoie-ff5f5f?logo=ko-fi)](https://ko-fi.com/williandev)

Bot de automação para a plataforma **Bolsa de Aposta** (bolsadeaposta.bet.br).
Ele usa Playwright para fazer login (com 2FA assistido pelo Telegram), captura
dados de jogos ao vivo interceptando o próprio tráfego de API do site, detecta
sinais de aposta com 3 estratégias baseadas em regras e pode realizar apostas
automáticas com stake fixa — tudo monitorado por um dashboard web local.

> ⚠️ **Aviso:** este projeto automatiza apostas com dinheiro real. Use por sua
> conta e risco. Respeite os termos de uso da plataforma e a legislação local
> sobre apostas.

## ✨ Funcionalidades

- **Login automatizado + 2FA** — preenche credenciais, trata popups de idade/localização/cookies e solicita o código de 6 dígitos enviado por e-mail via Telegram (com fallback para o terminal). Sessão salva em `state.json`.
- **Coleta de dados ao vivo** — intercepta endpoints HTTP internos (`inplay-info`, listas FSSB, catálogo de eventos) para Futebol, Basquete e Tênis.
- **3 estratégias de aposta** — Futebol (vantagem ≥2 gols aos ≥65'), Basquete (vantagem ≥15 pontos, total ≥50 pts), Tênis (vantagem em sets + ≥2 games).
- **Loop de apostas automáticas** — verifica a cada 12s e aposta R$ 5,00 fixos quando um sinal é disparado (uma aposta por evento).
- **Dashboard web** — painel FastAPI + JS mostrando saldo real, cards de jogos por esporte, sinais disparados e console de execução.
- **Notificações Telegram** — confirmações de aposta e fluxo de 2FA via bot.
- **Coletor BigData** — snapshots JSONL dos eventos a cada 30s para análise posterior.

## 🧰 Stack

- **Python 3.11+** — Playwright, FastAPI, Uvicorn, Pydantic, Requests, python-dotenv
- **Frontend** — Dashboard em HTML/CSS/JS puro servido pelo FastAPI
- **Telegram Bot API** — notificações e entrada remota do código 2FA

## 🚀 Como rodar

```bash
# 1. Clone e entre no projeto
git clone https://github.com/williandev/bot-bda-new.git
cd bot-bda-new

# 2. Crie o ambiente virtual e instale as dependências
python -m venv venv
venv\Scripts\activate        # Windows
# source venv/bin/activate   # Linux/macOS
pip install -r requirements.txt
playwright install chromium

# 3. Configure o ambiente
copy .env.example .env       # preencha suas credenciais (ver abaixo)

# 4. Primeira execução — login e sessão
python main.py --login

# 5. Capturar eventos ao vivo
python main.py --scrape

# 6. Iniciar dashboard + robô de apostas
python main.py --web         # http://localhost:8000
```

Rodar `python main.py` sem parâmetros abre um menu interativo com as mesmas opções.

## ⚙️ Configuração

Todas as configurações ficam no `.env` (nunca commite este arquivo — use o `.env.example` como modelo):

| Variável | Descrição | Onde obter |
|---|---|---|
| `BDA_USERNAME` | Seu usuário/CPF da Bolsa de Aposta | Sua conta na plataforma |
| `BDA_PASSWORD` | Sua senha da conta | Sua conta na plataforma |
| `BDA_URL` | URL do sportsbook | Já preenchida (bolsadeaposta.bet.br) |
| `HEADLESS` | `true`/`false` — navegador invisível | Opcional, padrão `false` |
| `STATE_FILE` | Caminho do arquivo de sessão | Opcional, padrão `state.json` |
| `TELEGRAM_BOT_TOKEN` | Token para notificações + 2FA | Crie um bot com [@BotFather](https://t.me/BotFather) no Telegram |
| `TELEGRAM_CHAT_ID` | Seu chat ID pessoal | Fale com [@userinfobot](https://t.me/userinfobot) no Telegram |

## 📁 Estrutura do Projeto

```
bot-bda-new/
├── main.py                  # Ponto de entrada CLI (login / scrape / web)
├── server.py                # Servidor FastAPI + loop de apostas automáticas
├── src/
│   ├── browser.py           # Gerenciador do navegador Playwright
│   ├── auth.py              # Login, popups e tratamento do 2FA
│   ├── scraper.py           # Scraper de eventos ao vivo (interceptação de rede)
│   ├── bettor.py            # Automação de execução de apostas
│   ├── strategies.py        # 3 estratégias de sinais por regras
│   ├── telegram_bot.py      # Notificações Telegram + helper do 2FA
│   ├── bigdata_collector.py # Snapshots de eventos em JSONL
│   └── config.py            # Carregamento do .env
├── web/                     # Frontend do dashboard (HTML/CSS/JS)
├── doc1.md                  # Documentação técnica dos endpoints
├── requirements.txt
└── .env.example
```

## ⚠️ Limitações Conhecidas

- Depende de endpoints internos (não documentados) do site — mudanças no DOM/API podem quebrar o scraper.
- 2FA por e-mail é exigido no primeiro login por dispositivo; o bot aguarda 30s por resposta no Telegram antes de pedir no terminal.
- Stake fixa de R$ 5,00 está definida no código das estratégias.
- Apenas bolsadeaposta.bet.br é suportado.

## ☕ Apoie o projeto

Este projeto é open-source e gratuito. Se ele te ajudou, considere apoiar —
ajuda a manter o desenvolvimento e novos bots chegando.

[![Ko-fi](https://ko-fi.com/img/githubbutton_sm.svg)](https://ko-fi.com/williandev)

**Doações em cripto**

| Moeda | Endereço |
|-------|----------|
| Solana (SOL) | `G72iZdL88jHPgU3N2nPACVea9vrXJnMPBEwFp7MKg1S3` |
| Ethereum (ETH) | `0x9B61b863a3B88feCb98F7530e6Caf7D620a35E6f` |
| Bitcoin (BTC) | `bc1qc7ds7jtypuc9tu09x8txvx5pfxaap8qtae7at7` |

**Contato:** willianfcamara.dev@gmail.com
