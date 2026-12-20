# -*- coding: utf-8 -*-
"""Mo hinh CSP dung SimpleAI cho bai toan xep thoi khoa bieu.

Module nay chi mo ta bien, mien gia tri va rang buoc. Cac bo giai (Backtracking
hoac Bat Algorithm) co the su dung cung mot mo hinh nay theo cach rieng.
"""

from __future__ import annotations

from typing import Mapping, Sequence

from scheduler.common import Slot, build_domains, pair_conflict_types


def build_csp_components(lessons: Sequence[dict]):
    """Tao bo (variables, domains, constraints) theo dinh dang SimpleAI."""
    variables = tuple(lesson["id"] for lesson in lessons)
    domains = build_domains(lessons)
    lesson_by_id = {lesson["id"]: lesson for lesson in lessons}
    constraints = []

    for i, first_id in enumerate(variables):
        for second_id in variables[i + 1:]:
            first_lesson = lesson_by_id[first_id]
            second_lesson = lesson_by_id[second_id]

            # Dung default argument de moi closure giu dung cap buoi hoc.
            def no_conflict(
                variable_names,
                values,
                lesson_1=first_lesson,
                lesson_2=second_lesson,
            ) -> bool:
                return not pair_conflict_types(
                    lesson_1, values[0], lesson_2, values[1]
                )

            constraints.append(((first_id, second_id), no_conflict))

    return variables, domains, constraints


def build_csp_problem(lessons: Sequence[dict]):
    """Tao CspProblem cua SimpleAI tu danh sach buoi hoc."""
    try:
        from simpleai.search import CspProblem
    except ImportError as exc:
        raise ModuleNotFoundError(
            "Chua cai SimpleAI. Hay chay: python -m pip install -r requirements.txt"
        ) from exc

    variables, domains, constraints = build_csp_components(lessons)
    return CspProblem(variables, domains, constraints)


def count_violated_csp_constraints(problem, assignment: Mapping[str, Slot]) -> int:
    """Dem so rang buoc SimpleAI bi vi pham trong mot phep gan day du.

    BAT su dung gia tri nay lam fitness. Fitness cang nho thi lich cang tot;
    fitness = 0 nghia la tat ca rang buoc trong CspProblem deu duoc thoa man.
    """
    violations = 0
    for variable_names, constraint in problem.constraints:
        if all(variable in assignment for variable in variable_names):
            values = tuple(assignment[variable] for variable in variable_names)
            if not constraint(variable_names, values):
                violations += 1
    return violations
