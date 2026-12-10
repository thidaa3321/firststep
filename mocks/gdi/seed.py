"""Load the fake GDI data. Add --reset to start again from the seed file."""

from pathlib import Path

from mocks.db import run_seed
from mocks.gdi.models import metadata

SEED_FILE = Path(__file__).with_name("seed.json")

if __name__ == "__main__":
    run_seed("gdi", metadata, SEED_FILE)
