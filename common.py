# -*- coding: utf-8 -*-
"""Cac ham dung chung: mien gia tri, danh gia rang buoc va xuat ket qua."""

from __future__ import annotations

import csv
from pathlib import Path
from typing import Dict, Iterable, List, Mapping, Sequence, Tuple

from scheduler.config import DAYS, PERIODS, ROOMS, LESSONS

Slot = Tuple[str, int, str]  # (ngay, tiet, phong)
Schedule = Dict[str, Slot]


def build_domains(lessons: Sequence[dict] = LESSONS) -> Dict[str, List[Slot]]:
    """Tao mien slot (ngay, tiet, phong) phu hop voi tung buoi hoc."""
    domains: Dict[str, List[Slot]] = {}
    for lesson in lessons:
        suitable_rooms = [
            room_name
            for room_name, room_type in ROOMS.items()
            if room_type == lesson["room_type"]
        ]
        if not suitable_rooms:
            raise ValueError(
                f"Khong co phong loai {lesson['room_type']} cho buoi {lesson['id']}."
            )
        domains[lesson["id"]] = [
            (day, period, room)
            for day in DAYS
            for period in PERIODS
            for room in suitable_rooms
        ]
    return domains


def pair_conflict_types(lesson_1: dict, slot_1: Slot, lesson_2: dict, slot_2: Slot) -> List[str]:
    """Tra ve cac loai xung dot giua hai buoi hoc.

    Cac gia tri co the tra ve: ``class``, ``teacher``, ``room`` va ``repeat_day``.
    Ham nay la nguon dinh nghia rang buoc chung cho ca hai thuat toan.
    """
    day_1, period_1, room_1 = slot_1
    day_2, period_2, room_2 = slot_2
    same_time = day_1 == day_2 and period_1 == period_2
    conflicts: List[str] = []

    if same_time and lesson_1["class_name"] == lesson_2["class_name"]:
        conflicts.append("class")
    if same_time and lesson_1["teacher"] == lesson_2["teacher"]:
        conflicts.append("teacher")
    if same_time and room_1 == room_2:
        conflicts.append("room")

    repeat_key_1 = lesson_1.get("repeat_key")
    repeat_key_2 = lesson_2.get("repeat_key")
    if repeat_key_1 and repeat_key_1 == repeat_key_2 and day_1 == day_2:
        conflicts.append("repeat_day")
    return conflicts


def find_violations(
    schedule: Mapping[str, Slot], lessons: Sequence[dict] = LESSONS
) -> List[str]:
    """Kiem tra doc lap lich va tra ve danh sach loi vi pham rang buoc."""
    violations: List[str] = []
    lesson_by_id = {lesson["id"]: lesson for lesson in lessons}

    for lesson in lessons:
        lesson_id = lesson["id"]
        if lesson_id not in schedule:
            violations.append(f"Thieu lich cho buoi hoc {lesson_id}.")
            continue

        try:
            day, period, room = schedule[lesson_id]
        except (TypeError, ValueError):
            violations.append(f"Du lieu slot khong hop le cho buoi hoc {lesson_id}.")
            continue

        if day not in DAYS:
            violations.append(f"{lesson_id}: ngay hoc khong hop le ({day}).")
        if period not in PERIODS:
            violations.append(f"{lesson_id}: tiet hoc khong hop le ({period}).")
        if room not in ROOMS:
            violations.append(f"{lesson_id}: phong hoc khong ton tai ({room}).")
        elif ROOMS[room] != lesson["room_type"]:
            violations.append(f"{lesson_id}: phong {room} khong dung loai phong.")

    lesson_ids = [lesson["id"] for lesson in lessons if lesson["id"] in schedule]
    for i in range(len(lesson_ids)):
        id_1 = lesson_ids[i]
        lesson_1 = lesson_by_id[id_1]
        slot_1 = schedule[id_1]
        if not isinstance(slot_1, (tuple, list)) or len(slot_1) != 3:
            continue
        day_1, period_1, room_1 = slot_1

        for j in range(i + 1, len(lesson_ids)):
            id_2 = lesson_ids[j]
            lesson_2 = lesson_by_id[id_2]
            slot_2 = schedule[id_2]
            if not isinstance(slot_2, (tuple, list)) or len(slot_2) != 3:
                continue
            day_2, period_2, room_2 = slot_2
            conflicts = pair_conflict_types(lesson_1, slot_1, lesson_2, slot_2)
            for conflict in conflicts:
                if conflict == "class":
                    violations.append(
                        f"Trung tiet cua lop {lesson_1['class_name']}: {id_1} va {id_2}."
                    )
                elif conflict == "teacher":
                    violations.append(
                        f"Trung lich giang vien {lesson_1['teacher']}: {id_1} va {id_2}."
                    )
                elif conflict == "room":
                    violations.append(f"Trung phong {room_1}: {id_1} va {id_2}.")
                elif conflict == "repeat_day":
                    violations.append(
                        f"Hai buoi cung mon/lop ({lesson_1['repeat_key']}) "
                        f"bi xep cung ngay: {id_1} va {id_2}."
                    )

    return violations


def evaluate_schedule(
    schedule: Mapping[str, Slot], lessons: Sequence[dict] = LESSONS
) -> int:
    """Tinh fitness cho Bat Algorithm; diem cang thap thi lich cang tot.

    Trong so: 100 diem cho moi xung dot lop/giang vien/phong,
    30 diem cho cap buoi cung repeat_key bi xep cung ngay,
    1000 diem cho moi buoi hoc thieu hoac slot sai dinh dang/khong hop le.
    """
    penalty = 0
    lesson_by_id = {lesson["id"]: lesson for lesson in lessons}
    valid_slots: Dict[str, Slot] = {}

    for lesson in lessons:
        lesson_id = lesson["id"]
        if lesson_id not in schedule:
            penalty += 1000
            continue
        slot = schedule[lesson_id]
        if not isinstance(slot, (tuple, list)) or len(slot) != 3:
            penalty += 1000
            continue
        day, period, room = slot
        if day not in DAYS or period not in PERIODS or room not in ROOMS:
            penalty += 1000
            continue
        if ROOMS[room] != lesson["room_type"]:
            penalty += 1000
            continue
        valid_slots[lesson_id] = (day, period, room)

    lesson_ids = list(valid_slots)
    for i in range(len(lesson_ids)):
        id_1 = lesson_ids[i]
        lesson_1 = lesson_by_id[id_1]
        day_1, period_1, room_1 = valid_slots[id_1]

        for j in range(i + 1, len(lesson_ids)):
            id_2 = lesson_ids[j]
            lesson_2 = lesson_by_id[id_2]
            day_2, period_2, room_2 = valid_slots[id_2]
            conflicts = pair_conflict_types(
                lesson_1, valid_slots[id_1], lesson_2, valid_slots[id_2]
            )
            penalty += sum(30 if conflict == "repeat_day" else 100 for conflict in conflicts)

    return penalty


def print_schedule(
    schedule: Mapping[str, Slot], lessons: Sequence[dict] = LESSONS
) -> None:
    """In thoi khoa bieu theo lop va theo ngay."""
    lesson_by_id = {lesson["id"]: lesson for lesson in lessons}
    by_class: Dict[str, List[tuple]] = {}

    for lesson_id, slot in schedule.items():
        if lesson_id not in lesson_by_id:
            continue
        day, period, room = slot
        lesson = lesson_by_id[lesson_id]
        by_class.setdefault(lesson["class_name"], []).append(
            (DAYS.index(day), period, lesson["subject"], lesson["teacher"], room)
        )

    print("\nTHOI KHOA BIEU TIM DUOC")
    print("-" * 86)
    for class_name in sorted(by_class):
        print(f"\nLOP: {class_name}")
        print(f"{'Ngay':<10} {'Tiet':<6} {'Mon hoc':<24} {'Giang vien':<12} {'Phong':<8}")
        print("-" * 70)
        for day_index, period, subject, teacher, room in sorted(by_class[class_name]):
            print(
                f"{DAYS[day_index]:<10} {period:<6} {subject:<24} "
                f"{teacher:<12} {room:<8}"
            )
    print("-" * 86)


def export_schedule_csv(
    schedule: Mapping[str, Slot], output_path: Path,
    lessons: Sequence[dict] = LESSONS,
) -> Path:
    """Xuat thoi khoa bieu sang CSV (UTF-8 BOM de mo tot bang Excel)."""
    lesson_by_id = {lesson["id"]: lesson for lesson in lessons}
    rows = []
    for lesson_id, (day, period, room) in schedule.items():
        lesson = lesson_by_id[lesson_id]
        rows.append({
            "Ma buoi hoc": lesson_id,
            "Lop": lesson["class_name"],
            "Ngay": day,
            "Tiet": period,
            "Mon hoc": lesson["subject"],
            "Giang vien": lesson["teacher"],
            "Phong": room,
        })

    day_order = {day: index for index, day in enumerate(DAYS)}
    rows.sort(key=lambda row: (
        row["Lop"], day_order.get(row["Ngay"], 999), row["Tiet"], row["Phong"]
    ))
    output_path.parent.mkdir(parents=True, exist_ok=True)

    fieldnames = ["Ma buoi hoc", "Lop", "Ngay", "Tiet", "Mon hoc", "Giang vien", "Phong"]
    with output_path.open("w", newline="", encoding="utf-8-sig") as csv_file:
        writer = csv.DictWriter(csv_file, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)
    return output_path


def export_fitness_history(history: Iterable[Tuple[int, int]], output_path: Path) -> Path:
    """Xuat lich su hoi tu fitness cua Bat Algorithm."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", newline="", encoding="utf-8-sig") as csv_file:
        writer = csv.writer(csv_file)
        writer.writerow(["Iteration", "BestFitness"])
        writer.writerows(history)
    return output_path
