from datetime import datetime, timezone

from tide.forecast import height_cm


def test_height_is_above_chart_datum():
    when = datetime(2026, 1, 1, tzinfo=timezone.utc)
    assert 0 < height_cm("KVH", when) < 400
