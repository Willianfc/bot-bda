import asyncio
import json
import re
import time
from typing import List, Dict, Any, Optional, Union
from playwright.async_api import Page, Frame, Response

# URLs de eventos ao vivo por esporte (sport ID: 1=Futebol, 4=Basquete, 2=Tênis)
URL_LIVE_BASE = "https://bolsadeaposta.bet.br/fbook/br-pt/spbk?selectedDefaultTab=Live&selectedLiveSport={sport_id}"
URL_SPORTBOOK_LIVE = "https://bolsadeaposta.bet.br/fbook/br-pt/spbk/{sport_name}?selectedSportTab=LiveEvents"

# sport-id mapping conforme doc1.md (FSSB usa IDs diferentes do atual)
SPORT_IDS = {
    "Futebol":  1,
    "Basquete": 4,
    "Tenis":    2,
}

# Nomes de esporte para URL do sportsbook
SPORT_URL_NAMES = {
    "Futebol":  "Futebol",
    "Basquete": "Basquete",
    "Tenis":    "T%C3%AAnis",
}

# GamePart mapping conforme doc1.md
GAMEPART_FOOTBALL = {23: "1º tempo", 25: "2º tempo"}
GAMEPART_BASKETBALL = {14: "Q1", 15: "Q2", 16: "Q3", 17: "Q4", 1: "Q1", 2: "Q2", 3: "Q3", 4: "Q4"}

# Palavras-chave para filtrar eventos virtuais/e-sports
VIRTUAL_KEYWORDS = {
    "fifa", "virtual", "e-sports", "esports", "simulado", "simulation",
    "nba2k", "efootball", "pes", "cyber", "rocket", "league of legends",
    "cs:go", "csgo", "dota", "valorant", "call of duty", "cod",
}

# Cache
_event_cache: List[Dict] = []
_cache_ts: float = 0.0
CACHE_TTL = 25  # segundos


def _sport_label(sport_id: int) -> str:
    return {1: "Futebol", 4: "Basquete", 2: "Tenis"}.get(sport_id, "Outro")


def _is_virtual(event_name: str, league: str) -> bool:
    """Filtra eventos virtuais/e-sports por palavras-chave no nome ou liga."""
    text = f"{event_name} {league}".lower()
    return any(kw in text for kw in VIRTUAL_KEYWORDS)


def _safe_int(val, default: int = 0) -> int:
    """Converte valor para int com fallback seguro."""
    try:
        if val is None:
            return default
        return int(val)
    except (ValueError, TypeError):
        return default


def _safe_str(val, default: str = "") -> str:
    if val is None:
        return default
    return str(val)


def _parse_fssb_event(ev: list, sport: str) -> Optional[Dict[str, Any]]:
    """
    Faz o parsing de um evento FSSB no formato de array posicional conforme doc1.md.

    Índices do array:
      ev[0]  = event_id
      ev[2]  = league_name
      ev[8]  = participants [[id, {nomes}, side], ...]
      ev[10] = event_name
      ev[12] = score_list [home_score, away_score, null, score_detail_dict]
      ev[13] = is_live (bool)
      ev[15] = clock_info dict
      ev[19] = markets
      ev[33] = coverage metadata
    """
    try:
        if not isinstance(ev, list) or len(ev) < 14:
            return None

        event_id = _safe_str(ev[0]) if len(ev) > 0 else ""
        league = _safe_str(ev[2]) if len(ev) > 2 else "Liga"
        event_name = _safe_str(ev[10]) if len(ev) > 10 else ""
        is_live = bool(ev[13]) if len(ev) > 13 else False

        # Participantes
        home_team = "Home"
        away_team = "Away"
        if len(ev) > 8 and isinstance(ev[8], list) and len(ev[8]) >= 2:
            try:
                home_team = ev[8][0][1].get("BR-PT", ev[8][0][1].get("EN", "Home")) if isinstance(ev[8][0], list) and len(ev[8][0]) > 1 else "Home"
            except Exception:
                pass
            try:
                away_team = ev[8][1][1].get("BR-PT", ev[8][1][1].get("EN", "Away")) if isinstance(ev[8][1], list) and len(ev[8][1]) > 1 else "Away"
            except Exception:
                pass

        if not event_name:
            event_name = f"{home_team} vs {away_team}"

        # Filtro de eventos virtuais
        if _is_virtual(event_name, league):
            return None

        # Score
        score_list = ev[12] if len(ev) > 12 and isinstance(ev[12], list) else [0, 0, None, {}]
        home_score = _safe_int(score_list[0]) if len(score_list) > 0 else 0
        away_score = _safe_int(score_list[1]) if len(score_list) > 1 else 0
        score_str = f"{home_score}-{away_score}"

        # Score detail (raw_stats)
        score_detail = {}
        if len(score_list) >= 4 and isinstance(score_list[3], dict):
            score_detail = score_list[3]

        # Clock info
        clock_info = ev[15] if len(ev) > 15 and isinstance(ev[15], dict) else {}
        game_time = _safe_int(clock_info.get("GameTime", 0))
        game_part = _safe_int(clock_info.get("GamePart", 0))
        clock_running = bool(clock_info.get("ClockRunning", False))

        # Calcula minuto para futebol (GameTime em segundos -> minutos)
        minute_display = "Ao Vivo"
        if sport == "Futebol":
            minute = game_time // 60 if game_time > 0 else 0
            if minute > 0:
                minute_display = f"{minute}'"
            part_label = GAMEPART_FOOTBALL.get(game_part, "")
            if part_label:
                minute_display = f"{minute_display} ({part_label})" if minute > 0 else part_label
        elif sport == "Basquete":
            part_label = GAMEPART_BASKETBALL.get(game_part, "")
            minute_display = part_label if part_label else "Ao Vivo"
        elif sport == "Tenis":
            minute_display = "Ao Vivo"

        # Markets / odds
        odd_back = 1.35
        markets = ev[19] if len(ev) > 19 and isinstance(ev[19], list) else []
        for mkt in markets[:5]:
            try:
                if isinstance(mkt, list):
                    runners = mkt[3] if len(mkt) > 3 and isinstance(mkt[3], list) else []
                    for r in runners:
                        if isinstance(r, list) and len(r) > 2:
                            val = r[2]
                            val = float(val) if val else 0
                            if 1.0 < val < 20:
                                odd_back = val
                                break
                elif isinstance(mkt, dict):
                    runners = mkt.get("runners", mkt.get("odds", []))
                    for r in runners:
                        val = r.get("price", r.get("odd", 0)) if isinstance(r, dict) else 0
                        val = float(val) if val else 0
                        if 1.0 < val < 20:
                            odd_back = val
                            break
            except Exception:
                pass

        # Coverage metadata
        coverage = {}
        if len(ev) > 33 and isinstance(ev[33], dict):
            coverage = ev[33]

        # Sets score para tênis
        sets_score = ""
        if sport == "Tenis" and score_detail:
            s1 = _safe_int(score_detail.get("firstSetScore1", 0))
            s2 = _safe_int(score_detail.get("firstSetScore2", 0))
            sec_s1 = _safe_int(score_detail.get("secondSetScore1", 0))
            sec_s2 = _safe_int(score_detail.get("secondSetScore2", 0))
            total_s1 = 0
            total_s2 = 0
            for prefix in ["first", "second", "third", "fourth", "fifth"]:
                total_s1 += _safe_int(score_detail.get(f"{prefix}SetScore1", 0))
                total_s2 += _safe_int(score_detail.get(f"{prefix}SetScore2", 0))
            sets_score = f"{total_s1}-{total_s2}"

        # Determina se o placar é estimado
        score_is_estimated = (home_score == 0 and away_score == 0 and not score_detail)

        # Constrói o evento completo
        event = {
            "event_id": f"sb_{event_id}",
            "sport": sport,
            "league": league,
            "name": event_name,
            "home_team": home_team,
            "away_team": away_team,
            "home_score": home_score,
            "away_score": away_score,
            "score": score_str,
            "sets_score": sets_score,
            "minute": minute_display,
            "minute_raw": game_time // 60 if game_time > 0 else 0,
            "odd_back": odd_back,
            "status": f"Ao Vivo {minute_display}",
            "inplay": is_live,
            "source": "SPORTSBOOK",
            "score_is_estimated": score_is_estimated,
            "score_source": "SPORTSBOOK",
            "last_updated": time.time(),
            "raw_stats": score_detail,
            "clock_info": {
                "ClockRunning": clock_running,
                "GameTime": game_time,
                "GamePart": game_part,
                "UpdateDate": clock_info.get("UpdateDate", ""),
            },
            "coverage": coverage,
            "markets_count": len(markets),
            "raw_info": f"{home_team} | {away_team} | {score_str} | {minute_display}",
        }

        # Campos específicos por esporte
        if sport == "Basquete":
            event["quarter"] = GAMEPART_BASKETBALL.get(game_part, "")
            event["point_difference"] = abs(home_score - away_score)
        elif sport == "Tenis":
            event["serving_player"] = _safe_int(score_detail.get("onServe", 0))
            event["player_1"] = home_team
            event["player_2"] = away_team
            # Games do set atual
            event["current_game_score1"] = _safe_int(score_detail.get("currentGameScore1", 0))
            event["current_game_score2"] = _safe_int(score_detail.get("currentGameScore2", 0))

        return event

    except Exception as e:
        print(f"[Scraper] Erro ao parsear evento FSSB: {e}")
        return None


def _parse_inplay_event(ev: dict) -> Optional[Dict[str, Any]]:
    """
    Faz o parsing de um evento do endpoint inplay-info (futebol).
    Estrutura conforme doc1.md.
    """
    try:
        event_id = _safe_str(ev.get("eventId", ""))
        if not event_id:
            return None

        score = ev.get("score", {})
        home_score = _safe_int(score.get("home", {}).get("score", 0))
        away_score = _safe_int(score.get("away", {}).get("score", 0))
        time_elapsed = _safe_str(ev.get("timeElapsed", "0"))
        status = _safe_str(ev.get("status", "LIVE"))

        minute = _safe_int(time_elapsed)
        minute_display = f"{minute}'" if minute > 0 else "Ao Vivo"

        return {
            "event_id": f"inplay_{event_id}",
            "sport": "Futebol",
            "league": "",
            "name": "",
            "home_team": "",
            "away_team": "",
            "home_score": home_score,
            "away_score": away_score,
            "score": f"{home_score}-{away_score}",
            "sets_score": "",
            "minute": minute_display,
            "minute_raw": minute,
            "odd_back": 1.35,
            "status": status,
            "inplay": status == "LIVE",
            "source": "INPLAY",
            "score_is_estimated": False,
            "score_source": "INPLAY",
            "last_updated": time.time(),
            "raw_stats": {},
            "clock_info": {"GameTime": minute * 60, "GamePart": 25 if minute > 45 else 23},
            "coverage": {},
            "markets_count": 0,
            "raw_info": f"{home_score}-{away_score} | {minute_display}",
        }
    except Exception as e:
        print(f"[Scraper] Erro ao parsear inplay event: {e}")
        return None


def _parse_fssb_response(data: Union[dict, list], sport: str) -> List[Dict[str, Any]]:
    """
    Faz o parsing da resposta da API FSSB.
    A resposta pode ser:
    - Um dict com 'leagues' -> cada liga tem 'events' (arrays posicionais)
    - Uma lista de eventos diretamente (arrays posicionais)
    - Um dict com 'events' diretamente
    """
    events = []
    try:
        if isinstance(data, list):
            # Lista direta de eventos (arrays posicionais)
            for ev in data:
                parsed = _parse_fssb_event(ev, sport)
                if parsed:
                    events.append(parsed)
        elif isinstance(data, dict):
            # Tenta extrair ligas/events
            leagues = data.get("leagues", data.get("events", data.get("competitions", [])))
            if isinstance(leagues, list):
                for league_obj in leagues:
                    if isinstance(league_obj, dict):
                        event_list = league_obj.get("events", [])
                        league_name = league_obj.get("leagueName", league_obj.get("name", ""))
                        for ev in event_list:
                            if isinstance(ev, list):
                                parsed = _parse_fssb_event(ev, sport)
                                if parsed and league_name:
                                    parsed["league"] = league_name
                                if parsed:
                                    events.append(parsed)
                            elif isinstance(ev, dict):
                                # Fallback: evento em formato dict (API antiga)
                                parsed = _parse_fssb_dict_event(ev, sport)
                                if parsed:
                                    events.append(parsed)
                    elif isinstance(league_obj, list):
                        parsed = _parse_fssb_event(league_obj, sport)
                        if parsed:
                            events.append(parsed)
    except Exception as e:
        print(f"[Scraper] Erro ao parsear resposta FSSB ({sport}): {e}")

    return events


def _parse_fssb_dict_event(ev: dict, sport: str) -> Optional[Dict[str, Any]]:
    """Fallback: parseia evento FSSB em formato dict (compatibilidade)."""
    try:
        home = ev.get("home", ev.get("homeTeam", ev.get("homeTeamName", "")))
        away = ev.get("away", ev.get("awayTeam", ev.get("awayTeamName", "")))
        if not home or not away:
            return None

        h_score = _safe_int(ev.get("homeScore", ev.get("score", {}).get("home", 0)))
        a_score = _safe_int(ev.get("awayScore", ev.get("score", {}).get("away", 0)))
        minute = _safe_str(ev.get("matchTime", ev.get("minute", ev.get("timer", "Ao Vivo"))))
        if minute.isdigit():
            minute = f"{minute}'"

        odd_back = 1.35
        markets = ev.get("markets", [])
        for mkt in markets[:3]:
            odds = mkt.get("odds", mkt.get("runners", []))
            for o in odds:
                val = o.get("price", o.get("odd", o.get("value", 0)))
                try:
                    val = float(val)
                    if 1.0 < val < 20:
                        odd_back = val
                        break
                except Exception:
                    pass

        return {
            "event_id": f"sb_{ev.get('id', ev.get('eventId', ''))}",
            "sport": sport,
            "league": ev.get("leagueName", ev.get("league", "Liga")),
            "name": f"{home} vs {away}",
            "home_team": home,
            "away_team": away,
            "home_score": h_score,
            "away_score": a_score,
            "score": f"{h_score}-{a_score}",
            "sets_score": "",
            "minute": minute,
            "minute_raw": _safe_int(minute.replace("'", "")),
            "odd_back": odd_back,
            "status": f"Ao Vivo {minute}",
            "inplay": True,
            "source": "SPORTSBOOK",
            "score_is_estimated": False,
            "score_source": "SPORTSBOOK",
            "last_updated": time.time(),
            "raw_stats": {},
            "clock_info": {},
            "coverage": {},
            "markets_count": len(markets),
            "raw_info": f"{home} | {away} | {h_score}-{a_score} | {minute}",
        }
    except Exception:
        return None


class ScraperManager:
    def __init__(self, page: Page):
        self.page = page
        self._api_responses: Dict[str, Any] = {}  # sport -> dados da API FSSB
        self._inplay_responses: List[dict] = []   # eventos do inplay-info
        self._last_api_url: Optional[str] = None  # última URL interceptada para polling manual
        self._listening = False

    async def _start_api_intercept(self):
        """Registra listener para interceptar tanto inplay-info quanto fssb.io/api/eventlist."""
        if self._listening:
            return
        self._listening = True

        async def handle_response(response: Response):
            url = response.url
            try:
                # 1. Intercepta inplay-info (futebol ao vivo)
                if "inplay-info" in url:
                    data = await response.json()
                    if isinstance(data, list):
                        self._inplay_responses = data
                        print(f"[Scraper] inplay-info capturado: {len(data)} eventos")
                    elif isinstance(data, dict) and "events" in data:
                        self._inplay_responses = data["events"]
                        print(f"[Scraper] inplay-info capturado: {len(self._inplay_responses)} eventos")

                # 2. Intercepta API FSSB (sportsbook: tênis, basquete, futebol)
                elif "fssb.io" in url and ("api/eventlist" in url or "/live/" in url):
                    data = await response.json()
                    self._last_api_url = url

                    # Determina o esporte pelo URL
                    for sport, sid in SPORT_IDS.items():
                        if f"/{sid}/live/" in url:
                            self._api_responses[sport] = data
                            print(f"[Scraper] FSSB API capturada: {sport} ({url[60:110]}...)")
                            break
                    else:
                        # Resposta geral (todos os esportes)
                        self._api_responses["all"] = data
                        print(f"[Scraper] FSSB API geral capturada ({url[60:110]}...)")

            except Exception:
                pass

        self.page.on("response", handle_response)
        print("[Scraper] Interceptacao ativada (inplay-info + FSSB).")

    async def _handle_location_popup(self):
        """Descarta o popup de permissão de localização."""
        for sel in [
            'a:has-text("Continuar usando a localização via endereço IP")',
            'a:has-text("Continuar usando")',
        ]:
            try:
                btn = self.page.locator(sel).first
                if await btn.is_visible(timeout=2000):
                    print("[Scraper] Popup localizacao: clicando via IP...")
                    await btn.click()
                    await asyncio.sleep(3)
                    return
            except Exception:
                pass

    async def accept_cookies(self):
        try:
            btn = self.page.locator(
                'button:has-text("ACEITAR TODOS OS COOKIES"), '
                'button:has-text("Aceitar todos os cookies")'
            ).first
            if await btn.is_visible(timeout=1000):
                await btn.click()
                await asyncio.sleep(0.5)
        except Exception:
            pass

    async def get_real_balance(self) -> str:
        """Captura o saldo real da barra superior."""
        try:
            elem = self.page.locator('button:has-text("R$"), span:has-text("R$")').first
            if await elem.is_visible(timeout=2000):
                txt = (await elem.inner_text()).strip()
                lines = [l.strip() for l in txt.split("\n") if "R$" in l]
                if lines:
                    return lines[0]
                return txt
        except Exception:
            pass
        return "R$ --"

    async def _get_fssb_frame(self) -> Optional[Frame]:
        """Retorna o frame fssb.io autenticado (sem operatorToken=logout)."""
        for f in self.page.frames:
            if "fssb.io" in f.url and "operatorToken=logout" not in f.url:
                return f
        return None

    async def _navigate_sportsbook(self, sport: str):
        """Navega para a aba do esporte no sportsbook e aguarda a API responder."""
        sport_url_name = SPORT_URL_NAMES.get(sport, sport)
        url = URL_SPORTBOOK_LIVE.format(sport_name=sport_url_name)
        print(f"[Scraper] Navegando para Sportsbook {sport}: {url[:80]}...")

        self._api_responses.pop(sport, None)
        self._api_responses.pop("all", None)

        await self.page.goto(url, wait_until="domcontentloaded")
        await asyncio.sleep(2)
        await self._handle_location_popup()
        await self.accept_cookies()

        # Aguarda até 10s para a API FSSB responder
        for attempt in range(10):
            if sport in self._api_responses or "all" in self._api_responses:
                break
            await asyncio.sleep(1)

        # Se não capturou, tenta fetch manual da última URL (polling ativo)
        if sport not in self._api_responses and "all" not in self._api_responses:
            if self._last_api_url:
                print(f"[Scraper] {sport}: API não capturada automaticamente. Tentando fetch manual...")
                try:
                    resp = await self.page.evaluate(
                        """async (url) => {
                            try {
                                const r = await fetch(url, {credentials: 'include'});
                                return await r.json();
                            } catch(e) { return null; }
                        }""",
                        self._last_api_url
                    )
                    if resp:
                        self._api_responses[sport] = resp
                        print(f"[Scraper] {sport}: API capturada via fetch manual!")
                except Exception:
                    pass

    async def fetch_live_events(self) -> List[Dict[str, Any]]:
        """
        Busca eventos ao vivo interceptando:
        1. API FSSB (sportsbook) — arrays posicionais com stats ricas
        2. inplay-info (futebol) — placar e minuto em tempo real

        Navega para cada esporte no sportsbook e captura a API em tempo real.
        """
        global _event_cache, _cache_ts

        # Usa cache se ainda válido
        if _event_cache and (time.time() - _cache_ts) < CACHE_TTL:
            return _event_cache

        # Ativa interceptação de API
        await self._start_api_intercept()

        all_events: List[Dict[str, Any]] = []
        seen_event_ids: set = set()
        event_seq_id = 1

        # 1. Coleta eventos do inplay-info (futebol) se disponível
        if self._inplay_responses:
            for ev_data in self._inplay_responses:
                parsed = _parse_inplay_event(ev_data)
                if parsed and parsed["event_id"] not in seen_event_ids:
                    parsed["id"] = event_seq_id
                    event_seq_id += 1
                    seen_event_ids.add(parsed["event_id"])
                    all_events.append(parsed)
            if all_events:
                print(f"[Scraper] inplay-info: {len(all_events)} eventos de futebol")

        # 2. Coleta eventos do FSSB (sportsbook) por esporte
        for sport in SPORT_IDS:
            try:
                await self._navigate_sportsbook(sport)

                api_data = self._api_responses.get(sport, self._api_responses.get("all"))
                if api_data:
                    events = _parse_fssb_response(api_data, sport)
                    print(f"[Scraper] {sport}: {len(events)} eventos via API FSSB")
                else:
                    # Fallback: tenta ler o DOM da iframe diretamente
                    print(f"[Scraper] {sport}: API não capturada, tentando DOM...")
                    frame = await self._get_fssb_frame()
                    if frame:
                        events = await self._scrape_frame_dom(frame, sport)
                        print(f"[Scraper] {sport}: {len(events)} eventos via DOM")
                    else:
                        events = []
                        print(f"[Scraper] {sport}: sem dados (iframe fssb.io não encontrada)")

                for ev in events:
                    if ev["event_id"] not in seen_event_ids:
                        ev["id"] = event_seq_id
                        event_seq_id += 1
                        seen_event_ids.add(ev["event_id"])
                        all_events.append(ev)

            except Exception as e:
                print(f"[Scraper] Erro em {sport}: {e}")

        # Atualiza cache
        _event_cache = all_events
        _cache_ts = time.time()

        if not all_events:
            print("[Scraper] AVISO: Nenhum evento real capturado.")
            print("[Scraper] Verifique a sessao: execute main.py --login")

        return all_events

    async def _scrape_frame_dom(self, frame: Frame, sport: str) -> List[Dict]:
        """Fallback: extrai eventos do DOM da iframe quando a API não é capturada."""
        FORBIDDEN = {
            "politica", "privacidade", "termos", "contato", "cookies",
            "responsavel", "operada", "cnpj", "aplicativo", "portaria",
            "exclusao", "governo", "desktop", "regras", "resultados",
            "inicio", "idioma", "cotacoes", "decimal", "saldo", "brl",
            "depositar", "cadastro", "download", "vicio"
        }

        def looks_team(t: str) -> bool:
            t = t.lower().strip()
            if not (3 <= len(t) <= 60):
                return False
            if not any(c.isalpha() for c in t):
                return False
            for w in FORBIDDEN:
                if w in t:
                    return False
            return True

        events = []
        try:
            all_nodes = await frame.locator("div").all()
            for node in all_nodes[:800]:
                try:
                    if not await node.is_visible():
                        continue
                    txt = (await node.inner_text()).strip()
                    if not txt or len(txt) > 300:
                        continue
                    lines = [l.strip() for l in txt.split("\n") if l.strip()]
                    if len(lines) < 2:
                        continue
                    home, away = lines[0], lines[1]
                    if not looks_team(home) or not looks_team(away):
                        continue
                    name = f"{home} vs {away}"
                    if _is_virtual(name, ""):
                        continue
                    if any(e["name"] == name for e in events):
                        continue
                    rest = " ".join(lines[2:])
                    m = re.search(r"(\d+)\s*[-–]\s*(\d+)", rest)
                    h_s, a_s = (int(m.group(1)), int(m.group(2))) if m else (0, 0)
                    score = f"{h_s}-{a_s}" if m else "0-0"
                    min_m = re.search(r"(\d{1,3})['\"]", rest)
                    minute = f"{min_m.group(1)}'" if min_m else "Ao Vivo"
                    odd_m = re.search(r"\b(\d+\.\d{2})\b", rest)
                    odd = float(odd_m.group(1)) if odd_m else 1.35
                    events.append({
                        "event_id": f"dom_{name}",
                        "id": len(events) + 1,
                        "sport": sport,
                        "league": "Liga Ao Vivo",
                        "name": name,
                        "home_team": home,
                        "away_team": away,
                        "home_score": h_s,
                        "away_score": a_s,
                        "score": score,
                        "sets_score": "",
                        "minute": minute,
                        "minute_raw": _safe_int(minute.replace("'", "")),
                        "odd_back": odd,
                        "status": f"Ao Vivo {minute}",
                        "inplay": True,
                        "source": "DOM",
                        "score_is_estimated": not m,
                        "score_source": "DOM",
                        "last_updated": time.time(),
                        "raw_stats": {},
                        "clock_info": {},
                        "coverage": {},
                        "markets_count": 0,
                        "raw_info": " | ".join(lines[:4]),
                    })
                    if len(events) >= 20:
                        break
                except Exception:
                    continue
        except Exception as e:
            print(f"[Scraper] Erro DOM {sport}: {e}")
        return events

    async def get_live_events(self) -> List[Dict[str, Any]]:
        return await self.fetch_live_events()
