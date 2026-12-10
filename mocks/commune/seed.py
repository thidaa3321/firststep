"""Load the fake commune data. Add --reset to start again from the seed file."""

from pathlib import Path

from mocks.commune.models import metadata
from mocks.db import run_seed

SEED_FILE = Path(__file__).with_name("seed.json")

if __name__ == "__main__":
    run_seed("commune", metadata, SEED_FILE)
