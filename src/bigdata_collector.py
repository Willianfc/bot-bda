import json
import time
import os
from datetime import datetime
from pathlib import Path
from typing import Dict, Any, List, Optional


class BigDataCollector:
    """
    Grava snapshots de eventos ao vivo em formato JSONL em disco.
    Organizado por esporte e data com throttle de 30s por evento.
    """

    THROTTLE_SECONDS = 30
    BASE_DIR = Path(__file__).resolve().parent.parent / "data" / "bigdata"

    def __init__(self):
        self._last_snapshot_ts: Dict[str, float] = {}  # event_id -> último ts gravado
        self._finalized: set = set()  # event_ids já finalizados

    def _sport_dir(self, sport: str) -> Path:
        sport_lower = sport.lower().replace("tênis", "tenis")
        d = self.BASE_DIR / sport_lower
        d.mkdir(parents=True, exist_ok=True)
        return d

    def _filepath(self, sport: str) -> Path:
        date_str = datetime.now().strftime("%Y-%m-%d")
        return self._sport_dir(sport) / f"{date_str}.jsonl"

    def _should_snapshot(self, event_id: str) -> bool:
        """Throttle: 1 snapshot por evento a cada 30 segundos."""
        now = time.time()
        last = self._last_snapshot_ts.get(event_id, 0)
        if (now - last) < self.THROTTLE_SECONDS:
            return False
        self._last_snapshot_ts[event_id] = now
        return True

    def _build_snapshot(self, event: Dict[str, Any]) -> Dict[str, Any]:
        """Constrói o snapshot no formato JSONL conforme doc1.md."""
        now = time.time()
        dt = datetime.now().strftime("%H:%M:%S")

        raw_stats = event.get("raw_stats", {})
        clock_info = event.get("clock_info", {})

        # Remove campos vazios para economizar espaço
        sd = {k: v for k, v in raw_stats.items() if v is not None and v != ""} if raw_stats else {}
        ci = {k: v for k, v in clock_info.items() if v is not None and v != ""} if clock_info else {}

        snapshot = {
            "ts": round(now, 1),
            "dt": dt,
            "eid": event.get("event_id", ""),
            "sport": event.get("sport", "").upper(),
            "league": event.get("league", ""),
            "name": event.get("name", ""),
            "home": event.get("home_team", ""),
            "away": event.get("away_team", ""),
            "score": event.get("score", "0-0"),
            "min": event.get("minute_raw", 0),
            "md": event.get("minute", "Ao Vivo"),
            "inplay": event.get("inplay", True),
            "live": event.get("inplay", True),
            "sd": sd,
            "ci": ci,
        }

        # Markets (nomes dos mercados disponíveis)
        markets_count = event.get("markets_count", 0)
        if markets_count:
            snapshot["mk_count"] = markets_count

        # Coverage metadata
        coverage = event.get("coverage", {})
        if coverage:
            snapshot["mt"] = {"coverage": coverage}

        # Score estimado
        if event.get("score_is_estimated"):
            snapshot["score_estimated"] = True

        # Sets score (tênis)
        sets_score = event.get("sets_score", "")
        if sets_score:
            snapshot["sets"] = sets_score

        return snapshot

    def record_event(self, event: Dict[str, Any]):
        """Grava um snapshot do evento se o throttle permitir."""
        event_id = event.get("event_id", "")
        if not event_id or event_id in self._finalized:
            return

        if not self._should_snapshot(event_id):
            return

        snapshot = self._build_snapshot(event)
        filepath = self._filepath(event.get("sport", "outro"))

        try:
            with open(filepath, "a", encoding="utf-8") as f:
                f.write(json.dumps(snapshot, ensure_ascii=False) + "\n")
        except Exception as e:
            print(f"[BigData] Erro ao gravar snapshot: {e}")

    def record_events(self, events: List[Dict[str, Any]]):
        """Grava snapshots de uma lista de eventos."""
        for ev in events:
            self.record_event(ev)

    def record_final(self, event: Dict[str, Any]):
        """Registra o resultado final de um evento encerrado."""
        event_id = event.get("event_id", "")
        if not event_id or event_id in self._finalized:
            return

        self._finalized.add(event_id)

        now = time.time()
        dt = datetime.now().strftime("%H:%M:%S")

        final_record = {
            "ts": round(now, 1),
            "dt": dt,
            "eid": event_id,
            "sport": event.get("sport", "").upper(),
            "league": event.get("league", ""),
            "name": event.get("name", ""),
            "final_score": event.get("score", ""),
            "type": "FINAL",
        }

        filepath = self._filepath(event.get("sport", "outro"))
        try:
            with open(filepath, "a", encoding="utf-8") as f:
                f.write(json.dumps(final_record, ensure_ascii=False) + "\n")
        except Exception as e:
            print(f"[BigData] Erro ao gravar registro final: {e}")

    def load_snapshots(self, sport: str, date_str: Optional[str] = None) -> List[Dict[str, Any]]:
        """Carrega snapshots de um esporte em uma data específica (ou hoje)."""
        if date_str is None:
            date_str = datetime.now().strftime("%Y-%m-%d")
        filepath = self._filepath(sport)
        if not filepath.exists():
            return []
        snapshots = []
        try:
            with open(filepath, "r", encoding="utf-8") as f:
                for line in f:
                    line = line.strip()
                    if line:
                        snapshots.append(json.loads(line))
        except Exception as e:
            print(f"[BigData] Erro ao carregar snapshots: {e}")
        return snapshots
