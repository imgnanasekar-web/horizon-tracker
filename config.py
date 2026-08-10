import os

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

FINNHUB_API_KEY = os.environ.get("FINNHUB_API_KEY", "")
PORT = int(os.environ.get("PORT", 5050))
