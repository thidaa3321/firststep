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
QR_SECONDS = 30  # sign-in QR code lifetime (simulated CamDigiKey)
MAX_CHILDREN = 4
MAX_UPLOAD_BYTES = 5 * 1024 * 1024
FIELDS = ["birth_notice", "parent_identity", "parent_civil_status"]


def load_json(name: str):
    return json.loads((DATA_DIR / name).read_text(encoding="utf-8"))


def _dot_env() -> dict:
    """mvp/.env holds the team's CamDX sandbox token. It is git-ignored and never logged."""
    path = ROOT / ".env"
    if not path.exists():
        return {}
    values = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            key, value = line.split("=", 1)
            values[key.strip()] = value.strip().strip('"').strip("'")
    return values


_env = _dot_env()

# The organisers' CamDX hackathon sandbox: read-only MoI data, synthetic.
SANDBOX_URL = os.environ.get("CAMDX_SANDBOX_URL") or _env.get("CAMDX_SANDBOX_URL") \
    or "https://sbh-api.tsc.gov.kh"
SANDBOX_TOKEN = os.environ.get("CAMDX_TOKEN") or _env.get("CAMDX_TOKEN") or ""

COMMUNES = load_json("communes.json")
COMMUNE_IDS = {c["id"] for c in COMMUNES}

# Our own additions where the sandbox holds nothing. Labelled everywhere it shows.
SUPPLEMENT = load_json("moi_supplement.json")
AREA_OF_COMMUNE = SUPPLEMENT["communes"]
COMMUNE_OF_AREA = {area: commune for commune, area in AREA_OF_COMMUNE.items()}
