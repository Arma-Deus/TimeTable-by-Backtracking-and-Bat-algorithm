# -*- coding: utf-8 -*-
"""Bo giai Backtracking su dung SimpleAI tren cung mo hinh CSP."""

from __future__ import annotations

import time
from typing import List, Tuple

from scheduler.common import Schedule
from scheduler.csp_model import build_csp_problem
from scheduler.config import LESSONS


def solve_backtracking(lessons: List[dict] = LESSONS) -> Tuple[Schedule | None, float]:
    """Tra ve (lich hoc, thoi gian giay); lich la None neu khong tim thay."""
    try:
        from simpleai.search import (
            backtrack,
            MOST_CONSTRAINED_VARIABLE,
            LEAST_CONSTRAINING_VALUE,
        )
    except ImportError as exc:
        raise ModuleNotFoundError(
            "Chua cai SimpleAI. Hay chay: python -m pip install -r requirements.txt"
        ) from exc

    problem = build_csp_problem(lessons)
    start_time = time.perf_counter()
    result = backtrack(
        problem,
        variable_heuristic=MOST_CONSTRAINED_VARIABLE,
        value_heuristic=LEAST_CONSTRAINING_VALUE,
        inference=True,
    )
    elapsed = time.perf_counter() - start_time

    if result is None:
        return None, elapsed

    solution: Schedule = {
        lesson_id: tuple(slot)  # type: ignore[assignment]
        for lesson_id, slot in result.items()
    }
    return solution, elapsed
