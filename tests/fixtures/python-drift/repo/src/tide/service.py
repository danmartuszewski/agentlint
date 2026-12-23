import json
import logging
import sys
from datetime import datetime, timedelta, timezone

from tide.forecast import height_cm

log = logging.getLogger(__name__)


def run(harbour: str, hours: int = 24) -> None:
    start = datetime.now(timezone.utc).replace(minute=0, second=0, microsecond=0)
    log.info("forecasting %s for %d hours", harbour, hours)
    for step in range(hours):
        when = start + timedelta(hours=step)
        row = {"at": when.isoformat(), "height_cm": height_cm(harbour, when)}
        sys.stdout.write(json.dumps(row) + "\n")
