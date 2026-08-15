import os

from dotenv import load_dotenv

load_dotenv()

GOOGLE_API_KEY = os.environ.get("GOOGLE_API_KEY", "")
GEMINI_MODEL = os.environ.get("GEMINI_MODEL", "gemini-3.5-flash")
FLASK_PORT = int(os.environ.get("FLASK_PORT", "5000"))
BACKEND_BASE_URL = os.environ.get("BACKEND_BASE_URL", f"http://localhost:{FLASK_PORT}")
