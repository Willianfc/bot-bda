# Bolsa de Aposta (BDA) — Coleta de Dados em Tempo Real

## Visão Geral

O bot captura dados em tempo real da plataforma **Bolsa de Aposta (bolsadeaposta.bet.br)** usando Playwright (browser automation) para interceptar o tráfego de rede das APIs internas da plataforma. Não há API oficial — os dados são extraídos das mesmas chamadas HTTP que o site faz para renderizar os jogos ao vivo.

---

## Arquitetura de Coleta

```
Bolsa de Aposta (Website)
  ├── Painel In-Play (Futebol) → endpoint "inplay-info"
  └── Sportsbook FSSB (Tênis/Basquete/Futebol) → endpoint FSSB listas
```

### Fluxo

1. **Playwright** abre um navegador Chromium headless
2. Navega para `https://bolsadeaposta.bet.br/inplay`
3. Intercepta **todas as respostas HTTP** via `page.on("response", handler)`
4. Filtra apenas os endpoints que contêm dados de jogos ao vivo
5. Parseia o JSON e atualiza o `live_state` em memória
6. O `bigdata_collector` grava snapshots em disco a cada 30s por evento

---

## Endpoints Interceptados

### 1. Catálogo de Eventos (`api/events`, `mexchange-api`, `listing`)

**O que retorna:** Lista de todos os eventos disponíveis (nomes, ligas, IDs, esporte)

**Estrutura do JSON:**
```json
{
  "id": "877935115106537472",
  "name": "NK Sostanj vs NK Mons Claudius Rogatec",
  "sport-id": "1",
  "meta-tags": [
    {"type": "COMPETITION", "name": "Copa da Eslovénia"}
  ],
  "event-participants": [
    {"participant-name": "NK Sostanj", "side": "HOME"},
    {"participant-name": "NK Mons Claudius Rogatec", "side": "AWAY"}
  ]
}
```

**sport-id mapping:**
| sport-id | Esporte |
|---|---|
| "1", "15" | Futebol (SOCCER) |
| "2" | Tênis (TENNIS) |
| "4" | Basquete (BASKETBALL) |

### 2. Painel In-Play (`inplay-info`)

**O que retorna:** Dados ao vivo de futebol (placar, minuto, status)

**Estrutura do JSON (array de eventos):**
```json
{
  "eventId": "877935115106537472",
  "timeElapsed": "76",
  "status": "LIVE",
  "score": {
    "home": {"score": 2, "games": []},
    "away": {"score": 0, "games": []}
  }
}
```

**Campos extraídos:**
| Campo | Descrição | Tipo |
|---|---|---|
| `eventId` | ID do evento | string |
| `score.home.score` | Gols/pontos do mandante | int |
| `score.away.score` | Gols/pontos do visitante | int |
| `timeElapsed` | Minuto decorrido (futebol) | string |
| `status` | Status do evento (LIVE, CLOSED, etc) | string |

### 3. Sportsbook FSSB (Tênis, Basquete e alguns jogos de Futebol)

**O que retorna:** Dados ao vivo completos via feed FSSB (`fssb.io`)

**Estrutura:** Cada evento é um **array posicional** (não um dict):

```
ev[0]  = event_id (string)
ev[2]  = league_name (string)
ev[3]  = sport_id (string)
ev[8]  = participants (lista de [id, {nomes}, side])
ev[10] = event_name (string)
ev[12] = score_list (array: [home_score, away_score, null, score_detail_dict])
ev[13] = is_live (bool)
ev[15] = clock_info (dict)
ev[19] = markets (lista de mercados disponíveis)
ev[33] = coverage metadata (dict)
```

---

## Dados Reais Disponíveis por Esporte

### Futebol — `ev[12][3]` (score_detail dict)

| Campo FSSB | Descrição | Tipo |
|---|---|---|
| `firstHalfScore1` | Gols do mandante no 1º tempo | int |
| `firstHalfScore2` | Gols do visitante no 1º tempo | int |
| `secondHalfScore1` | Gols do mandante no 2º tempo | int |
| `secondHalfScore2` | Gols do visitante no 2º tempo | int |
| `cornersTeam1` | Escanteios do mandante | int |
| `cornersTeam2` | Escanteios do visitante | int |
| `redCardsTeam1` | Cartões vermelhos do mandante | int |
| `redCardsTeam2` | Cartões vermelhos do visitante | int |
| `yellowCardsTeam1` | Cartões amarelos do mandante | int |
| `yellowCardsTeam2` | Cartões amarelos do visitante | int |
| `penaltiesTeam1` | Pênaltis do mandante | int |
| `penaltiesTeam2` | Pênaltis do visitante | int |
| `firstExtraTimeScore1` | Gols mandante 1º tempo extra | int |
| `firstExtraTimeScore2` | Gols visitante 1º tempo extra | int |
| `secondExtraTimeScore1` | Gols mandante 2º tempo extra | int |
| `secondExtraTimeScore2` | Gols visitante 2º tempo extra | int |
| `shootoutPenaltiesTeam1` | Pênaltis shootout mandante | int |
| `shootoutPenaltiesTeam2` | Pênaltis shootout visitante | int |

### Basquete — `ev[12][3]` (score_detail dict)

| Campo FSSB | Descrição | Tipo |
|---|---|---|
| `basketballFirstQuarterScore1` | Pontos mandante Q1 | int |
| `basketballFirstQuarterScore2` | Pontos visitante Q1 | int |
| `basketballSecondQuarterScore1` | Pontos mandante Q2 | int |
| `basketballSecondQuarterScore2` | Pontos visitante Q2 | int |
| `basketballThirdQuarterScore1` | Pontos mandante Q3 | int |
| `basketballThirdQuarterScore2` | Pontos visitante Q3 | int |
| `basketballFourthQuarterScore1` | Pontos mandante Q4 | int |
| `basketballFourthQuarterScore2` | Pontos visitante Q4 | int |
| `basketballOverTimeScore1` | Pontos mandante prorrogação | int |
| `basketballOverTimeScore2` | Pontos visitante prorrogação | int |
| `basketballAssists1` | Assistências mandante | int |
| `basketballAssists2` | Assistências visitante | int |
| `basketballRebounds1` | Rebotes mandante | int |
| `basketballRebounds2` | Rebotes visitante | int |
| `basketballTwoPointsAttempted1` | Tentativas de 2 pts mandante | int |
| `basketballTwoPointsAttempted2` | Tentativas de 2 pts visitante | int |
| `basketballThreePointsAttempted1` | Tentativas de 3 pts mandante | int |
| `basketballThreePointsAttempted2` | Tentativas de 3 pts visitante | int |
| `basketballSteals1` | Roubos de bola mandante | int |
| `basketballSteals2` | Roubos de bola visitante | int |

**Observação:** Assistências, rebotes, roubos e tentativas só são populados para ligas maiores (NBA, Euroleague). Ligas menores enviam 0.

### Tênis — `ev[12][3]` (score_detail dict)

| Campo FSSB | Descrição | Tipo |
|---|---|---|
| `firstSetScore1` | Games do sacador 1 no 1º set | int |
| `firstSetScore2` | Games do sacador 2 no 1º set | int |
| `secondSetScore1` | Games do sacador 1 no 2º set | int |
| `secondSetScore2` | Games do sacador 2 no 2º set | int |
| `thirdSetScore1` | Games do sacador 1 no 3º set | int |
| `thirdSetScore2` | Games do sacador 2 no 3º set | int |
| `fourthSetScore1` | Games do sacador 1 no 4º set | int |
| `fourthSetScore2` | Games do sacador 2 no 4º set | int |
| `fifthSetScore1` | Games do sacador 1 no 5º set | int |
| `fifthSetScore2` | Games do sacador 2 no 5º set | int |
| `acesTeam1` | Aces do jogador 1 | int |
| `acesTeam2` | Aces do jogador 2 | int |
| `breaksTeam1` | Breaks conquistados pelo jogador 1 | int |
| `breaksTeam2` | Breaks conquistados pelo jogador 2 | int |
| `doubleFaultsTeam1` | Duplas faltas do jogador 1 | int |
| `doubleFaultsTeam2` | Duplas faltas do jogador 2 | int |
| `onServe` | Quem está sacando (1=HOME, 2=AWAY) | int |
| `currentGameScore1` | Pontos do game atual jogador 1 | int |
| `currentGameScore2` | Pontos do game atual jogador 2 | int |

### Clock Info — `ev[15]` (todos os esportes)

| Campo | Descrição | Tipo |
|---|---|---|
| `ClockRunning` | Se o relógio está rodando | bool |
| `ClockDirection` | Direção do relógio (0 ou 1) | int |
| `GameTime` | Tempo decorrido em segundos | int |
| `GamePart` | Parte do jogo (ver mapeamento abaixo) | int |
| `UpdateDate` | Timestamp da última atualização | string ISO |

**GamePart mapping (Basquete):**
| GamePart | Quarto |
|---|---|
| 14 | Q1 |
| 15 | Q2 |
| 16 | Q3 |
| 17 | Q4 |
| 1-4 | Q1-Q4 (alguns feeds) |

**GamePart mapping (Futebol):**
| GamePart | Tempo |
|---|---|
| 23 | 1º tempo |
| 25 | 2º tempo |

### Metadados — `ev[33]`

| Campo | Descrição |
|---|---|
| `HasPlayerIncidentCoverage` | Se tem cobertura de incidentes de jogador |
| `HasVARCoverage` | Se tem cobertura de VAR |
| `HasIncidentCoverage` | Se tem cobertura de incidentes |

---

## Estrutura do live_state (em memória)

Cada evento no `live_state` tem esta estrutura:

```python
{
    "event_id": "sb_877935115106537472",
    "name": "NK Sostanj vs NK Mons Claudius Rogatec",
    "sport": "SOCCER",           # SOCCER, TENNIS, BASKETBALL
    "league": "Copa da Eslovénia",
    "home_team": "NK Sostanj",
    "away_team": "NK Mons Claudius Rogatec",
    "score": "2-0",              # placar atual
    "minute": 76,                # minuto decorrido
    "minute_display": "76'",     # display amigável
    "status": "LIVE",            # LIVE, PRE, CLOSED
    "inplay": True,              # se está em jogo
    "source": "SPORTSBOOK",      # SPORTSBOOK ou INPLAY
    "score_is_estimated": False, # se placar é fallback
    "score_source": "SPORTSBOOK",
    "last_updated": 1787156080.8,
    "raw_stats": {               # TODOS os campos reais do FSSB
        "cornersTeam1": 8,
        "cornersTeam2": 3,
        "redCardsTeam1": 0,
        "redCardsTeam2": 0,
        "yellowCardsTeam1": 1,
        "yellowCardsTeam2": 2,
        "firstHalfScore1": 2,
        "firstHalfScore2": 0,
        # ... (ver seção acima por esporte)
    },
    # Campos específicos por esporte:
    # Futebol: (nada extra além de raw_stats)
    # Basquete: quarter, remaining_time, point_difference
    # Tênis: sets, sets_score, serving_player, player_1, player_2
}
```

---

## Estrutura do BigData (JSONL em disco)

### Localização
```
data/bigdata/
  ├── soccer/2026-08-19.jsonl
  ├── basketball/2026-08-19.jsonl
  └── tennis/2026-08-19.jsonl
```

### Formato de cada linha (snapshot)

```json
{
  "ts": 1787156080.8,
  "dt": "13:14:40",
  "eid": "sb_877935115106537472",
  "sport": "SOCCER",
  "league": "Copa da Eslovénia",
  "name": "NK Sostanj vs NK Mons Claudius Rogatec",
  "home": "NK Sostanj",
  "away": "NK Mons Claudius Rogatec",
  "score": "2-0",
  "min": 76,
  "md": "76'",
  "inplay": true,
  "live": true,
  "sd": {
    "cornersTeam1": 8,
    "cornersTeam2": 3,
    "redCardsTeam1": 0,
    "redCardsTeam2": 0,
    "yellowCardsTeam1": 1,
    "yellowCardsTeam2": 2,
    "firstHalfScore1": 2,
    "firstHalfScore2": 0
  },
  "ci": {
    "ClockRunning": false,
    "GameTime": 2700,
    "GamePart": 25,
    "UpdateDate": "2026-08-19T15:49:07.288Z"
  },
  "mk": ["Total de Gols Mais/Menos", "Ambas equipes Marcam"],
  "mt": {
    "coverage": {"HasVARCoverage": "true", "HasIncidentCoverage": "true"}
  }
}
```

### Registro de evento finalizado

```json
{
  "ts": 1787157000.0,
  "dt": "13:30:00",
  "eid": "sb_877935115106537472",
  "sport": "SOCCER",
  "league": "Copa da Eslovénia",
  "name": "NK Sostanj vs NK Mons Claudius Rogatec",
  "final_score": "2-0",
  "type": "FINAL"
}
```

### Throttle
- 1 snapshot por evento a cada **30 segundos** (não grava duplicatas)
- Campos vazios são removidos para economizar espaço
- Arquivos organizados por esporte e data

---

## Como Reproduzir a Coleta

### Pré-requisitos
- Python 3.12+
- Playwright (`pip install playwright && playwright install chromium`)
- Conta na Bolsa de Aposta (não obrigatório para dados ao vivo, mas necessário para alguns endpoints)

### Código mínimo para interceptar dados

```python
import asyncio
import json
from playwright.async_api import async_playwright

async def intercept_bda():
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        context = await browser.new_context()
        page = await context.new_page()

        # Intercepta todas as respostas HTTP
        async def on_response(response):
            url = response.url
            try:
                if "inplay-info" in url or "api/events" in url:
                    data = await response.json()
                    # Aqui estão os dados reais da BDA
                    print(f"Endpoint: {url}")
                    print(json.dumps(data, indent=2, ensure_ascii=False)[:500])
            except:
                pass

        page.on("response", on_response)

        # Navega para o painel ao vivo
        await page.goto("https://bolsadeaposta.bet.br/inplay",
                       wait_until="domcontentloaded", timeout=45000)

        # Mantém rodando para receber updates
        while True:
            await asyncio.sleep(10)

asyncio.run(intercept_bda())
```

### Para Sportsbook FSSB (Tênis/Basquete)

O FSSB usa uma URL diferente. É necessário navegar para a aba do esporte:

```python
# Tênis
await page.goto("https://prod20454-176166000.fssb.io/br-pt/spbk/T%C3%AAnis?selectedSportTab=LiveEvents")

# Basquete
await page.goto("https://prod20454-176166000.fssb.io/br-pt/spbk/Basquete?selectedSportTab=LiveEvents")
```

Os dados do FSSB vêm como **listas posicionais** (arrays), não como dicts. Cada evento é um array onde:
- Índice 0 = event_id
- Índice 12 = score_list `[home, away, null, {score_detail}]`
- Índice 15 = clock_info dict
- Índice 19 = mercados disponíveis

### Parsing do array FSSB

```python
def parse_fssb_event(ev: list):
    event_id = str(ev[0])
    league = ev[2]
    event_name = ev[10]
    is_live = bool(ev[13])

    # Score
    score_list = ev[12]
    home_score = int(score_list[0]) if score_list[0] else 0
    away_score = int(score_list[1]) if score_list[1] else 0

    # Score detail (TODOS os dados reais)
    score_detail = score_list[3] if len(score_list) >= 4 else {}
    # score_detail contém: cornersTeam1, redCardsTeam1, breaksTeam1, etc.

    # Clock info
    clock_info = ev[15] if len(ev) >= 16 else {}
    game_time = clock_info.get("GameTime", 0)       # segundos decorridos
    game_part = clock_info.get("GamePart", 0)       # quarto/tempo atual

    # Participantes
    participants = ev[8]
    home_team = participants[0][1].get("BR-PT", "Home")
    away_team = participants[1][1].get("BR-PT", "Away")

    return {
        "event_id": f"sb_{event_id}",
        "name": event_name,
        "league": league,
        "home_team": home_team,
        "away_team": away_team,
        "score": f"{home_score}-{away_score}",
        "is_live": is_live,
        "score_detail": score_detail,
        "clock_info": clock_info,
    }
```

---

## Arquivos do Sistema

| Arquivo | Função |
|---|---|
| `bda/bda_scrapper.py` | Interceptação de rede com Playwright e parsing dos dados |
| `bda/bigdata_collector.py` | Armazenamento dos snapshots em JSONL com throttle de 30s |
| `bda/stats_engine.py` | Enriquecimento do live_state com dados reais do raw_stats |
| `bda/strategy_matcher.py` | Análise de oportunidades baseada nos dados enriquecidos |
| `bda/strategy_filters.py` | Filtros de validação pré-aposta (odds, bridge, cartões, etc) |
| `data/bigdata/` | Diretório onde os JSONL são gravados |
| `data/live_state.json` | Snapshot atual do live_state em memória |

---

## Dados NÃO Disponíveis na BDA

| Dado | Esporte | Status |
|---|---|---|
| Posse de bola % | Futebol | ❌ Não enviado pela BDA |
| Chutes a gol | Futebol | ❌ Não enviado (usamos gols como proxy) |
| xG (Expected Goals) | Futebol | ❌ Não enviado (calculado: gols*0.8 + corners*0.05) |
| Ataques perigosos | Futebol | ❌ Não enviado (usamos escanteios como proxy) |
| % 1º serviço | Tênis | ❌ Não enviado (usamos aces vs duplas faltas) |
| Roubos de bola (steals) | Basquete | ❌ Sempre 0 |
| Tentativas de 2/3 pts | Basquete | ❌ Sempre 0 |

---

## Frequência de Atualização

- **Inplay-info (Futebol):** Atualiza a cada ~3-5 segundos via WebSocket
- **Sportsbook FSSB:** Atualiza a cada ~10-15 segundos via polling HTTP
- **BigData snapshot:** Gravado a cada 30 segundos por evento (throttle)
- **Polling ativo:** Se sem dados por 45s, o bot faz fetch manual da última URL interceptada

---

## Considerações Técnicas

1. **Browser automation:** O Playwright é necessário porque a BDA não tem API pública. Os dados vêm de chamadas internas que o site faz via JavaScript
2. **Token de autenticação:** Alguns endpoints exigem cookies de sessão. O Playwright mantém a sessão automaticamente
3. **Rotação de abas:** Para capturar Tênis e Basquete, é necessário alternar entre as abas de esportes no Sportsbook a cada ~45 segundos
4. **Filtro de eventos virtuais:** Eventos de e-sports (FIFA, virtual) são filtrados por palavras-chave no nome/liga
5. **Score estimado:** Quando a BDA não envia placar, o bot marca `score_is_estimated=true` e o filtro de estratégia bloqueia a entrada
