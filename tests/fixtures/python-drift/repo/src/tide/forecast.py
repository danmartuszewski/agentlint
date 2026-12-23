import json
import logging
import math
from datetime import datetime, timedelta, timezone
from importlib.resources import files

log = logging.getLogger(__name__)


def load_constants(harbour: str) -> dict:
    tables = json.loads(files("tide.tables").joinpath("constants.json").read_text())
    return tables[harbour]


def height_cm(harbour: str, when: datetime) -> int:
    """Height above chart datum, in centimetres."""
    constants = load_constants(harbour)
    epoch = datetime(2026, 1, 1, tzinfo=timezone.utc)
    hours = (when - epoch) / timedelta(hours=1)
    total = constants["datum_offset_cm"]
    for part in constants["parts"]:
        total += part["amplitude_cm"] * math.cos(
            math.radians(part["speed_deg_per_hour"] * hours - part["phase_deg"])
        )
    return round(total)
