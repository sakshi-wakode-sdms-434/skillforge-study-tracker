import time

_BUCKETS = {}


def too_many(key, limit, window):
    now = time.time()
    stamps = [item for item in _BUCKETS.get(key, []) if now - item < window]
    if len(stamps) >= limit:
        _BUCKETS[key] = stamps
        return True
    stamps.append(now)
    _BUCKETS[key] = stamps
    return False


def reset_limits():
    _BUCKETS.clear()
