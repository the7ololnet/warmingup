from __future__ import annotations

import random


def compute_daily_target(min_daily: int, max_daily: int) -> int:
    if min_daily < 0 or max_daily < 0 or max_daily < min_daily:
        raise ValueError("Invalid daily volume range")
    if min_daily == max_daily:
        return min_daily
    return random.randint(min_daily, max_daily)

