"""Settings. Everything here is for the local demo."""
import json
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
KEY_DIR = ROOT / "keys"
STATIC_DIR = ROOT / "app" / "static"
RUNTIME_DIR = DATA_DIR / "runtime"

# Where the simulated CamDX sends calls. run.py sets this to match its port.
BASE_URL = os.environ.get("FIRSTSTEPS_BASE_URL", "http://127.0.0.1:8000")

# Demo login, demo reset and the exchange log exist only in demo mode.
DEMO_MODE = os.environ.get("FIRSTSTEPS_DEMO_MODE", "1") == "1"

SESSION_SECONDS = 2 * 60 * 60
CONSENT_SECONDS = 30 * 24 * 60 * 60
TOKEN_SECONDS = 5 * 60
MAX_CHILDREN = 4
MAX_UPLOAD_BYTES = 5 * 1024 * 1024
FIELDS = ["birth_notice", "parent_identity", "parent_civil_status"]


def load_json(name: str):
    return json.loads((DATA_DIR / name).read_text(encoding="utf-8"))


COMMUNES = load_json("communes.json")
COMMUNE_IDS = {c["id"] for c in COMMUNES}
