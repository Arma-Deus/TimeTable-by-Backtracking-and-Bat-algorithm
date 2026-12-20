# -*- coding: utf-8 -*-
"""Diem chay chung cho hai thuat toan xep thoi khoa bieu."""

from __future__ import annotations

import argparse
from pathlib import Path
import sys

from scheduler.common import (
    export_fitness_history,
    export_schedule_csv,
    find_violations,
    print_schedule,
)
from scheduler.config import DAYS, LESSONS, PERIODS, ROOMS, validate_input_data


def parse_args():
    parser = argparse.ArgumentParser(
        description="Giai bai toan xep thoi khoa bieu bang Backtracking va/hoac Bat Algorithm."
    )
    parser.add_argument(
        "--algorithm",
        choices=("backtracking", "bat", "both"),
        default="both",
        help="Chon thuat toan can chay (mac dinh: both).",
    )
    parser.add_argument(
        "--output-dir", default="results",
        help="Thu muc luu ket qua (mac dinh: results).",
    )
    parser.add_argument(
        "--bats", type=int, default=40,
        help="So ca the doi cho BAT (mac dinh: 40).",
    )
    parser.add_argument(
        "--iterations", type=int, default=300,
        help="So vong lap toi da cua BAT (mac dinh: 300).",
    )
    parser.add_argument(
        "--seed", type=int, default=3,
        help="Random seed de tai lap ket qua BAT (mac dinh: 3).",
    )
    return parser.parse_args()


def run_backtracking(output_root: Path) -> bool:
    print("\n" + "=" * 76)
    print("THUAT TOAN 1: BACKTRACKING (SIMPLEAI)")
    print("=" * 76)
    print(f"So buoi hoc: {len(LESSONS)} | So ngay: {len(DAYS)} | So tiet/ngay: {len(PERIODS)}")
    print(f"So phong: {len(ROOMS)} | Dang tim kiem loi giai...")

    try:
        from scheduler.backtracking_solver import solve_backtracking
        solution, elapsed = solve_backtracking(LESSONS)
    except ModuleNotFoundError as exc:
        print(f"\nKHONG THE CHAY BACKTRACKING: {exc}")
        print("Cai dat thu vien bang lenh: python -m pip install -r requirements.txt")
        return False

    if solution is None:
        print("Khong tim thay thoi khoa bieu thoa man cac rang buoc.")
        return False

    violations = find_violations(solution, LESSONS)
    if violations:
        print("Loi giai co cac vi pham sau:")
        for violation in violations:
            print(" -", violation)
        return False

    print_schedule(solution, LESSONS)
    output_path = export_schedule_csv(
        solution, output_root / "backtracking" / "timetable.csv", LESSONS
    )
    print("\nTrang thai: HOP LE - khong phat hien vi pham.")
    print(f"Thoi gian: {elapsed:.6f} giay")
    print(f"So buoi da xep: {len(solution)}/{len(LESSONS)}")
    print(f"File ket qua: {output_path}")
    return True


def run_bat(output_root: Path, bats: int, iterations: int, seed: int) -> bool:
    print("\n" + "=" * 76)
    print("THUAT TOAN 2: BAT ALGORITHM + SIMPLEAI CSP")
    print("=" * 76)
    print(f"So buoi hoc: {len(LESSONS)} | So doi: {bats} | So vong lap toi da: {iterations}")
    print("Mo hinh CSP va cac rang buoc: SimpleAI")
    print("Vong lap toi uu tan so/van toc/do on/xung: Bat Algorithm tu cai dat")
    print("Dang toi uu thoi khoa bieu...")

    try:
        from scheduler.bat_solver import solve_bat
    except ModuleNotFoundError as exc:
        print(f"\nKHONG THE CHAY BAT: {exc}")
        print("Cai dat thu vien bang lenh: python -m pip install -r requirements.txt")
        return False
    try:
        solution, initial_fitness, best_fitness, history, elapsed = solve_bat(
            lessons=LESSONS,
            bat_count=bats,
            max_iterations=iterations,
            seed=seed,
        )
    except ModuleNotFoundError as exc:
        print(f"\nKHONG THE CHAY BAT: {exc}")
        print("Cai dat thu vien bang lenh: python -m pip install -r requirements.txt")
        return False

    print_schedule(solution, LESSONS)
    violations = find_violations(solution, LESSONS)
    output_path = export_schedule_csv(
        solution, output_root / "bat" / "timetable.csv", LESSONS
    )
    history_path = export_fitness_history(
        history, output_root / "bat" / "fitness_history.csv"
    )

    print(f"\nFitness ban dau: {initial_fitness}")
    print(f"Fitness tot nhat: {best_fitness}")
    print(f"So vong lap da chay: {max(0, len(history) - 1)}")
    print(f"Thoi gian: {elapsed:.6f} giay")

    if not violations:
        print("Trang thai: HOP LE - fitness = 0, khong vi pham cac rang buoc.")
    else:
        print(f"Trang thai: CHUA HOP LE - con {len(violations)} vi pham.")
        for violation in violations:
            print(" -", violation)

    print(f"File thoi khoa bieu: {output_path}")
    print(f"File lich su fitness: {history_path}")
    return not violations


def main() -> int:
    args = parse_args()
    try:
        validate_input_data()
    except ValueError as exc:
        print(f"Loi du lieu dau vao: {exc}")
        return 2

    output_root = Path(args.output_dir)
    if not output_root.is_absolute():
        output_root = Path.cwd() / output_root

    print("GIAI BAI TOAN XEP THOI KHOA BIEU")
    print("Du lieu mau duoc dung chung cho ca hai thuat toan.")
    print(f"Thu muc ket qua: {output_root.resolve()}")

    success = True
    if args.algorithm in ("backtracking", "both"):
        success = run_backtracking(output_root) and success
    if args.algorithm in ("bat", "both"):
        success = run_bat(output_root, args.bats, args.iterations, args.seed) and success

    print("\n" + "=" * 76)
    if success:
        print("HOAN TAT: Tat ca thuat toan duoc chon deu tao ra thoi khoa bieu hop le.")
        return 0
    print("HOAN TAT: Co thuat toan chua chay duoc hoac chua tao duoc lich hop le.")
    return 1


if __name__ == "__main__":
    sys.exit(main())
