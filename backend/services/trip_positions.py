"""Volatile latest positions for the single-worker local demo. No GPS history."""
from datetime import datetime, timezone
from threading import Lock
from time import monotonic

TTL_SECONDS = 90
_rows = {}
_lock = Lock()


def _prune(now):
    for key in [key for key, (expiry, _) in _rows.items() if expiry <= now]:
        _rows.pop(key, None)


def update_position(booking_id, latitude, longitude):
    with _lock:
        now = monotonic()
        _prune(now)
        _rows[booking_id] = (now + TTL_SECONDS, {
            "latitude": round(latitude, 5), "longitude": round(longitude, 5),
            "updated_at": datetime.now(timezone.utc).isoformat(),
        })


def read_positions():
    with _lock:
        _prune(monotonic())
        return {key: dict(row) for key, (_, row) in _rows.items()}


def clear_position(booking_id):
    with _lock:
        _rows.pop(booking_id, None)
