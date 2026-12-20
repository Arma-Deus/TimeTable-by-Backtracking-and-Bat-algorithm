# -*- coding: utf-8 -*-
"""Du lieu va tham so dung chung cho ca hai thuat toan.

Hay sua DAYS, PERIODS, ROOMS va LESSONS tai file nay de thay du lieu mau.
Moi phan tu trong LESSONS dai dien cho mot buoi hoc can xep.
"""

DAYS = ["Thu 2", "Thu 3", "Thu 4", "Thu 5", "Thu 6"]
PERIODS = [1, 2, 3, 4]

# Ma phong: LT = phong ly thuyet, LAB = phong thuc hanh.
ROOMS = {
    "P101": "LT",
    "P102": "LT",
    "LAB01": "LAB",
    "LAB02": "LAB",
}

# Hai buoi co cung repeat_key phai duoc xep o hai ngay khac nhau.
LESSONS = [
    # Lop KTPM-K51A
    {
        "id": "A_PY_1", "subject": "Lap trinh Python", "class_name": "KTPM-K51A",
        "teacher": "GV01", "room_type": "LAB", "repeat_key": "A_PYTHON",
    },
    {
        "id": "A_PY_2", "subject": "Lap trinh Python", "class_name": "KTPM-K51A",
        "teacher": "GV01", "room_type": "LAB", "repeat_key": "A_PYTHON",
    },
    {
        "id": "A_MATH_1", "subject": "Toan roi rac", "class_name": "KTPM-K51A",
        "teacher": "GV02", "room_type": "LT", "repeat_key": "A_MATH",
    },
    {
        "id": "A_MATH_2", "subject": "Toan roi rac", "class_name": "KTPM-K51A",
        "teacher": "GV02", "room_type": "LT", "repeat_key": "A_MATH",
    },
    {
        "id": "A_DB_1", "subject": "Co so du lieu", "class_name": "KTPM-K51A",
        "teacher": "GV03", "room_type": "LAB", "repeat_key": "A_DATABASE",
    },
    {
        "id": "A_DB_2", "subject": "Co so du lieu", "class_name": "KTPM-K51A",
        "teacher": "GV03", "room_type": "LAB", "repeat_key": "A_DATABASE",
    },

    # Lop KTPM-K51B
    {
        "id": "B_PY_1", "subject": "Lap trinh Python", "class_name": "KTPM-K51B",
        "teacher": "GV01", "room_type": "LAB", "repeat_key": "B_PYTHON",
    },
    {
        "id": "B_PY_2", "subject": "Lap trinh Python", "class_name": "KTPM-K51B",
        "teacher": "GV01", "room_type": "LAB", "repeat_key": "B_PYTHON",
    },
    {
        "id": "B_MATH_1", "subject": "Toan roi rac", "class_name": "KTPM-K51B",
        "teacher": "GV02", "room_type": "LT", "repeat_key": "B_MATH",
    },
    {
        "id": "B_MATH_2", "subject": "Toan roi rac", "class_name": "KTPM-K51B",
        "teacher": "GV02", "room_type": "LT", "repeat_key": "B_MATH",
    },
    {
        "id": "B_DB_1", "subject": "Co so du lieu", "class_name": "KTPM-K51B",
        "teacher": "GV03", "room_type": "LAB", "repeat_key": "B_DATABASE",
    },
    {
        "id": "B_DB_2", "subject": "Co so du lieu", "class_name": "KTPM-K51B",
        "teacher": "GV03", "room_type": "LAB", "repeat_key": "B_DATABASE",
    },
]

# Tham so mac dinh cho Bat Algorithm.
BAT_COUNT = 40
MAX_ITERATIONS = 300
F_MIN = 0.0
F_MAX = 2.0
INITIAL_LOUDNESS = 0.90
INITIAL_PULSE_RATE = 0.25
ALPHA = 0.97
GAMMA = 0.90
RANDOM_SEED = 3


def validate_input_data():
    """Kiem tra loi co ban trong du lieu truoc khi chay thuat toan."""
    if not DAYS or not PERIODS or not ROOMS or not LESSONS:
        raise ValueError("DAYS, PERIODS, ROOMS va LESSONS khong duoc de rong.")

    lesson_ids = [lesson.get("id") for lesson in LESSONS]
    if any(not lesson_id for lesson_id in lesson_ids):
        raise ValueError("Moi buoi hoc phai co truong 'id'.")
    if len(lesson_ids) != len(set(lesson_ids)):
        raise ValueError("Ma buoi hoc (id) phai la duy nhat.")

    room_types = set(ROOMS.values())
    for lesson in LESSONS:
        required_fields = ("subject", "class_name", "teacher", "room_type")
        missing = [field for field in required_fields if not lesson.get(field)]
        if missing:
            raise ValueError(
                f"Buoi hoc {lesson['id']} thieu thong tin: {', '.join(missing)}"
            )
        if lesson["room_type"] not in room_types:
            raise ValueError(
                f"Buoi hoc {lesson['id']} yeu cau loai phong khong ton tai: "
                f"{lesson['room_type']}"
            )
        if not any(room_type == lesson["room_type"] for room_type in ROOMS.values()):
            raise ValueError(f"Khong co phong phu hop cho buoi hoc {lesson['id']}.")
