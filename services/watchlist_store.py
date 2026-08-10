import json
import os
import threading

DATA_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data", "watchlist.json")
_lock = threading.Lock()

DEFAULT_WATCHLIST = [
    {"symbol": "AAPL", "name": "Apple Inc.", "type": "stock"},
    {"symbol": "NVDA", "name": "NVIDIA Corp.", "type": "stock"},
    {"symbol": "GLD", "name": "Gold (SPDR Gold Shares)", "type": "commodity"},
    {"symbol": "SLV", "name": "Silver (iShares Silver Trust)", "type": "commodity"},
]


def _ensure_file():
    if not os.path.exists(DATA_PATH):
        os.makedirs(os.path.dirname(DATA_PATH), exist_ok=True)
        with open(DATA_PATH, "w") as f:
            json.dump(DEFAULT_WATCHLIST, f, indent=2)


def load():
    _ensure_file()
    with _lock:
        with open(DATA_PATH) as f:
            return json.load(f)


def save(items):
    with _lock:
        with open(DATA_PATH, "w") as f:
            json.dump(items, f, indent=2)


def add(symbol, name, asset_type):
    items = load()
    if any(i["symbol"] == symbol for i in items):
        return False
    items.append({"symbol": symbol, "name": name or symbol, "type": asset_type})
    save(items)
    return True


def remove(symbol):
    items = load()
    filtered = [i for i in items if i["symbol"] != symbol]
    save(filtered)
    return len(filtered) != len(items)
