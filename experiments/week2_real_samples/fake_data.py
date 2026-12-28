# Same module name as in week 1, so tools.py stays unchanged.
# EVENTS now holds the real samples; run convert_samples.py first.
import json
from pathlib import Path

EVENTS = json.loads(
    (Path(__file__).resolve().parent / "events.json").read_text(encoding="utf-8")
)
