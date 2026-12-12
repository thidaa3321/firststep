"""Writes the published JSON Schemas (docs/schemas/) from app/messages.py. Run after changing it."""
import json
from pathlib import Path

from app import messages

OUT = Path(__file__).resolve().parent / "docs" / "schemas"


def rendered() -> dict:
    return {f"{m.model_config['title']}.json":
            json.dumps(messages.schema(m), ensure_ascii=False, indent=2) + "\n"
            for m in messages.PUBLISHED}


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    for name, text in rendered().items():
        (OUT / name).write_text(text, encoding="utf-8", newline="\n")
        print("wrote", name)
