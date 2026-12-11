import re
from typing import Dict, Any, Optional

class StrategyEngine:
    FIXED_STAKE = 5.0  # Entrada de R$ 5,00 fixos

    @staticmethod
    def _safe_int(val, default: int = 0) -> int:
        try:
            if val is None:
                return default
            return int(val)
        except (ValueError, TypeError):
            return default

    @staticmethod
    def evaluate_football(event: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """
        Estratégia Futebol:
        - Vantagem de >= 2 gols (ex: 2-0, 3-1, 4-2)
        - Tempo de jogo >= 65 minutos (2º tempo)
        - Bloqueia se score_is_estimated = True
        - Usa raw_stats para enriquecer: cartões vermelhos, escanteios
        """
        if event.get("score_is_estimated", False):
            return None

        score = event.get("score", "")  # ex: "2-0"
        minute = event.get("minute_raw", 0)

        # Extrai os gols
        score_match = re.search(r"(\d+)\s*[-:]\s*(\d+)", score)
        if not score_match:
            return None

        g1, g2 = int(score_match.group(1)), int(score_match.group(2))
        goal_diff = abs(g1 - g2)
        leader = event.get("home_team") if g1 > g2 else event.get("away_team")

        # raw_stats
        raw = event.get("raw_stats", {})
        red_home = StrategyEngine._safe_int(raw.get("redCardsTeam1", 0))
        red_away = StrategyEngine._safe_int(raw.get("redCardsTeam2", 0))
        corners_home = StrategyEngine._safe_int(raw.get("cornersTeam1", 0))
        corners_away = StrategyEngine._safe_int(raw.get("cornersTeam2", 0))

        # Bloqueia se o líder tem cartão vermelho
        if g1 > g2 and red_home > 0:
            return None
        if g2 > g1 and red_away > 0:
            return None

        if goal_diff >= 2 and minute >= 65:
            extra = ""
            total_corners = corners_home + corners_away
            if total_corners > 0:
                extra = f" | Escanteios: {corners_home}-{corners_away}"
            return {
                "sport": "Futebol",
                "event_name": event.get("name"),
                "leader": leader,
                "reason": f"Vantagem de {goal_diff} gols aos {minute}' minutos{extra}",
                "stake": StrategyEngine.FIXED_STAKE,
                "odd": event.get("odd_back", 1.25),
                "matched_rule": "Gols >= 2 AND Minuto >= 65'"
            }

        return None

    @staticmethod
    def evaluate_basketball(event: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """
        Estratégia Basquete:
        - Vantagem de >= 15 pontos
        - Pontuação total do jogo >= 50 pontos (fase final)
        - Usa raw_stats: rebotes, assistências (quando disponíveis para ligas maiores)
        """
        if event.get("score_is_estimated", False):
            return None

        score = event.get("score", "")  # ex: "78-52"
        score_match = re.search(r"(\d+)\s*[-:]\s*(\d+)", score)
        if not score_match:
            return None

        p1, p2 = int(score_match.group(1)), int(score_match.group(2))
        point_diff = abs(p1 - p2)
        total_points = p1 + p2
        leader = event.get("home_team") if p1 > p2 else event.get("away_team")

        # raw_stats
        raw = event.get("raw_stats", {})
        rebounds_home = StrategyEngine._safe_int(raw.get("basketballRebounds1", 0))
        rebounds_away = StrategyEngine._safe_int(raw.get("basketballRebounds2", 0))
        assists_home = StrategyEngine._safe_int(raw.get("basketballAssists1", 0))
        assists_away = StrategyEngine._safe_int(raw.get("basketballAssists2", 0))
        quarter = event.get("quarter", "")

        if point_diff >= 15 and total_points >= 50:
            extra = ""
            if quarter:
                extra = f" | {quarter}"
            if rebounds_home or rebounds_away:
                extra += f" | Rebotes: {rebounds_home}-{rebounds_away}"
            return {
                "sport": "Basquete",
                "event_name": event.get("name"),
                "leader": leader,
                "reason": f"Vantagem de {point_diff} pontos (Total: {total_points} pts){extra}",
                "stake": StrategyEngine.FIXED_STAKE,
                "odd": event.get("odd_back", 1.15),
                "matched_rule": "Pontos >= 15 AND Total Pts >= 50"
            }

        return None

    @staticmethod
    def evaluate_tennis(event: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """
        Estratégia Tênis:
        - Vantagem de 1-0 em sets
        - Vantagem de >= 2 games no set atual
        - Usa raw_stats: aces, breaks, duplas faltas
        """
        if event.get("score_is_estimated", False):
            return None

        sets_score = event.get("sets_score", "")  # ex: "1-0"
        games_score = event.get("score", "")  # ex: "4-1"

        sets_match = re.search(r"(\d+)\s*[-:]\s*(\d+)", sets_score)
        games_match = re.search(r"(\d+)\s*[-:]\s*(\d+)", games_score)

        if not sets_match or not games_match:
            return None

        s1, s2 = int(sets_match.group(1)), int(sets_match.group(2))
        g1, g2 = int(games_match.group(1)), int(games_match.group(2))

        sets_diff = abs(s1 - s2)
        games_diff = abs(g1 - g2)
        leader = event.get("home_team") if (s1 > s2 or (s1 == s2 and g1 > g2)) else event.get("away_team")

        # raw_stats
        raw = event.get("raw_stats", {})
        breaks_home = StrategyEngine._safe_int(raw.get("breaksTeam1", 0))
        breaks_away = StrategyEngine._safe_int(raw.get("breaksTeam2", 0))
        aces_home = StrategyEngine._safe_int(raw.get("acesTeam1", 0))
        aces_away = StrategyEngine._safe_int(raw.get("acesTeam2", 0))
        serving = event.get("serving_player", 0)

        if sets_diff >= 1 and games_diff >= 2:
            extra = ""
            total_breaks = breaks_home + breaks_away
            if total_breaks > 0:
                extra = f" | Breaks: {breaks_home}-{breaks_away}"
            if aces_home or aces_away:
                extra += f" | Aces: {aces_home}-{aces_away}"
            return {
                "sport": "Tênis",
                "event_name": event.get("name"),
                "leader": leader,
                "reason": f"Liderando em sets ({s1}-{s2}) e quebra de game ({g1}-{g2}){extra}",
                "stake": StrategyEngine.FIXED_STAKE,
                "odd": event.get("odd_back", 1.20),
                "matched_rule": "Set Lead >= 1 AND Games Lead >= 2"
            }

        return None

    def evaluate_all(self, events: list) -> list:
        """Avalia uma lista de eventos e retorna as oportunidades com sinal disparado."""
        signals = []
        for ev in events:
            sport = ev.get("sport", "").lower()
            sig = None
            if "futebol" in sport or "soccer" in sport or "football" in sport:
                sig = self.evaluate_football(ev)
            elif "basquete" in sport or "basketball" in sport:
                sig = self.evaluate_basketball(ev)
            elif "tênis" in sport or "tenis" in sport or "tennis" in sport:
                sig = self.evaluate_tennis(ev)

            if sig:
                signals.append(sig)
        return signals
