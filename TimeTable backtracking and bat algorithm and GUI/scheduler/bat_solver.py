# -*- coding: utf-8 -*-
"""Bat Algorithm (BA) su dung SimpleAI de mo hinh hoa CSP.

SimpleAI cung cap CspProblem de khai bao bien, mien gia tri va rang buoc.
Vong lap Bat Algorithm (tan so, van toc, vi tri, loudness va pulse rate) duoc
trien khai rieng trong module nay; SimpleAI KHONG cung cap san Bat Algorithm.
"""

from __future__ import annotations

import math
import random
import time
from dataclasses import dataclass
from typing import List, Sequence, Tuple

from scheduler.common import Slot, Schedule
from scheduler.csp_model import build_csp_components, count_violated_csp_constraints
from scheduler.config import (
    ALPHA,
    BAT_COUNT,
    F_MAX,
    F_MIN,
    GAMMA,
    INITIAL_LOUDNESS,
    INITIAL_PULSE_RATE,
    LESSONS,
    MAX_ITERATIONS,
    RANDOM_SEED,
)


@dataclass
class Bat:
    """Trang thai cua mot ca the doi trong quan the."""

    position: List[float]
    velocity: List[float]
    frequency: float
    loudness: float
    pulse_rate: float
    schedule: List[Slot]
    fitness: int


def _decode_position(
    position: Sequence[float], domains: Sequence[Sequence[Slot]]
) -> List[Slot]:
    """Chuyen toa do lien tuc cua BAT thanh gia tri slot roi rac."""
    decoded: List[Slot] = []
    for coordinate, domain in zip(position, domains):
        index = max(0, min(int(round(coordinate)), len(domain) - 1))
        decoded.append(domain[index])
    return decoded


def _clamp_position(position: List[float], domains: Sequence[Sequence[Slot]]) -> None:
    for index, domain in enumerate(domains):
        position[index] = max(0.0, min(position[index], float(len(domain) - 1)))


def _position_from_schedule(
    schedule: Sequence[Slot], domains: Sequence[Sequence[Slot]]
) -> List[float]:
    return [float(domains[i].index(slot)) for i, slot in enumerate(schedule)]


def _assignment_from_schedule(variables, schedule: Sequence[Slot]) -> dict:
    return {variable: slot for variable, slot in zip(variables, schedule)}


def solve_bat(
    lessons: List[dict] = LESSONS,
    bat_count: int = BAT_COUNT,
    max_iterations: int = MAX_ITERATIONS,
    seed: int = RANDOM_SEED,
) -> Tuple[Schedule, int, int, List[Tuple[int, int]], float]:
    """Chay BAT voi mo hinh rang buoc SimpleAI.

    Returns:
        (best_schedule, initial_best_fitness, best_fitness, history, elapsed)

    Fitness = 100 * so rang buoc SimpleAI bi vi pham. Fitness = 0 la lich hop le.
    BAT la metaheuristic nen khong dam bao tim duoc nghiem hop le moi lan chay.
    """
    if bat_count <= 0:
        raise ValueError("bat_count phai lon hon 0.")
    if max_iterations < 0:
        raise ValueError("max_iterations khong duoc am.")
    if not lessons:
        raise ValueError("Khong co buoi hoc nao de xep.")

    # SIMPLEAI: CspProblem tao mo hinh CSP cho BAT (variables/domains/constraints).
    # BAT: tu tim kiem trong cac mien gia tri cua mo hinh CSP nay.
    try:
        from simpleai.search import CspProblem
    except ImportError as exc:
        raise ModuleNotFoundError(
            "Chua cai SimpleAI. Hay chay: python -m pip install -r requirements.txt"
        ) from exc

    variables_data, domains_data, constraints_data = build_csp_components(lessons)
    csp_problem = CspProblem(variables_data, domains_data, constraints_data)
    variables = tuple(csp_problem.variables)
    domains = [list(csp_problem.domains[variable]) for variable in variables]
    dimensions = len(variables)

    if any(not domain for domain in domains):
        raise ValueError("Co bien CSP khong co mien gia tri de BAT tim kiem.")

    def fitness_of(schedule: Sequence[Slot]) -> int:
        assignment = _assignment_from_schedule(variables, schedule)
        # FITNESS DUA TREN CAC CONSTRAINT DO SIMPLEAI LUU TRONG CspProblem.
        return 100 * count_violated_csp_constraints(csp_problem, assignment)

    rng = random.Random(seed)
    bats: List[Bat] = []

    # 1. Khoi tao quan the doi ngau nhien tren mien CSP cua SimpleAI.
    for _ in range(bat_count):
        position = [rng.uniform(0, len(domains[i]) - 1) for i in range(dimensions)]
        schedule = _decode_position(position, domains)
        bats.append(
            Bat(
                position=position,
                velocity=[0.0] * dimensions,
                frequency=0.0,
                loudness=INITIAL_LOUDNESS,
                pulse_rate=INITIAL_PULSE_RATE,
                schedule=schedule,
                fitness=fitness_of(schedule),
            )
        )

    best_bat = min(bats, key=lambda bat: bat.fitness)
    best_position = best_bat.position[:]
    best_schedule = best_bat.schedule[:]
    best_fitness = best_bat.fitness
    initial_best_fitness = best_fitness
    history: List[Tuple[int, int]] = [(0, best_fitness)]

    start_time = time.perf_counter()
    for iteration in range(1, max_iterations + 1):
        if best_fitness == 0:
            break

        mean_loudness = sum(bat.loudness for bat in bats) / len(bats)

        for bat in bats:
            # 2. Cap nhat tan so, van toc va vi tri theo Bat Algorithm.
            bat.frequency = F_MIN + (F_MAX - F_MIN) * rng.random()
            for dimension in range(dimensions):
                bat.velocity[dimension] += (
                    bat.position[dimension] - best_position[dimension]
                ) * bat.frequency
                bat.position[dimension] += bat.velocity[dimension]
            _clamp_position(bat.position, domains)

            # 3. Tim kiem cuc bo quanh nghiem tot nhat theo loudness.
            if rng.random() > bat.pulse_rate:
                for dimension in range(dimensions):
                    bat.position[dimension] = (
                        best_position[dimension]
                        + rng.uniform(-1.0, 1.0) * mean_loudness
                    )
                _clamp_position(bat.position, domains)

            candidate_schedule = _decode_position(bat.position, domains)
            candidate_fitness = fitness_of(candidate_schedule)

            # 4. Dot bien nho tren mien gia tri CSP de duy tri da dang.
            if candidate_fitness >= bat.fitness and rng.random() < 0.18:
                mutated_position = bat.position[:]
                mutation_count = rng.randint(1, min(2, dimensions))
                for index in rng.sample(range(dimensions), mutation_count):
                    mutated_position[index] = rng.uniform(0, len(domains[index]) - 1)
                mutated_schedule = _decode_position(mutated_position, domains)
                mutated_fitness = fitness_of(mutated_schedule)
                if mutated_fitness < candidate_fitness:
                    bat.position = mutated_position
                    candidate_schedule = mutated_schedule
                    candidate_fitness = mutated_fitness

            # 5. Chap nhan loi giai theo do am va chat luong fitness.
            if rng.random() < bat.loudness and candidate_fitness <= bat.fitness:
                bat.schedule = candidate_schedule
                bat.fitness = candidate_fitness
                bat.loudness *= ALPHA
                bat.pulse_rate = INITIAL_PULSE_RATE * (
                    1.0 - math.exp(-GAMMA * iteration)
                )
            else:
                bat.position = _position_from_schedule(bat.schedule, domains)

            # 6. Cap nhat ca the tot nhat toan cuc.
            if bat.fitness < best_fitness:
                best_fitness = bat.fitness
                best_position = bat.position[:]
                best_schedule = bat.schedule[:]

        history.append((iteration, best_fitness))

    elapsed = time.perf_counter() - start_time
    result: Schedule = _assignment_from_schedule(variables, best_schedule)
    return result, initial_best_fitness, best_fitness, history, elapsed
