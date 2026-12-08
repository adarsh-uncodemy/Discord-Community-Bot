"""Row 1 Kanban client. Falls back to a local JSON board when Row 1 keys are not set.
NOTE: Endpoint paths below follow a typical REST shape; adjust to Row 1's real API docs."""
import os, json, uuid, requests
from pathlib import Path

COLUMNS = ["todo", "doing", "done"]
LOCAL = Path(__file__).parent / "data" / "board.json"


class Board:
    def __init__(self):
        self.base = os.getenv("ROW1_BASE_URL", "").rstrip("/")
        self.key = os.getenv("ROW1_API_KEY", "")
        self.board = os.getenv("ROW1_BOARD_ID", "")
        self.remote = bool(self.base and self.key and self.board)

    # ---- remote helpers
    def _h(self):
        return {"Authorization": f"Bearer {self.key}", "Content-Type": "application/json"}

    def _url(self, path=""):
        return f"{self.base}/boards/{self.board}/cards{path}"

    # ---- local helpers
    def _load(self):
        LOCAL.parent.mkdir(exist_ok=True)
        return json.loads(LOCAL.read_text()) if LOCAL.exists() else []

    def _save(self, cards):
        LOCAL.write_text(json.dumps(cards, indent=2))

    # ---- public API
    def list_cards(self):
        if self.remote:
            r = requests.get(self._url(), headers=self._h(), timeout=20)
            r.raise_for_status()
            return r.json()
        return self._load()

    def add_card(self, title, owner="Unassigned", deadline="", priority="medium", column="todo"):
        card = {"id": uuid.uuid4().hex[:8], "title": title, "owner": owner or "Unassigned",
                "deadline": deadline or "", "priority": priority, "column": column}
        if self.remote:
            r = requests.post(self._url(), headers=self._h(), json=card, timeout=20)
            r.raise_for_status()
            return r.json()
        cards = self._load()
        cards.append(card)
        self._save(cards)
        return card

    def move_card(self, card_id, column):
        if column not in COLUMNS:
            raise ValueError("column must be one of " + ", ".join(COLUMNS))
        if self.remote:
            r = requests.patch(self._url(f"/{card_id}"), headers=self._h(), json={"column": column}, timeout=20)
            r.raise_for_status()
            return r.json()
        cards = self._load()
        for c in cards:
            if c["id"] == card_id:
                c["column"] = column
                self._save(cards)
                return c
        raise KeyError(card_id)
