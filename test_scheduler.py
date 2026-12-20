import unittest

from scheduler.bat_solver import solve_bat
from scheduler.common import build_domains, find_violations
from scheduler.csp_model import build_csp_problem, count_violated_csp_constraints
from scheduler.config import LESSONS, ROOMS


class SchedulerTests(unittest.TestCase):
    def make_valid_schedule(self):
        # Xep lop A vao Thu 2/Thu 3 va lop B vao Thu 4/Thu 5.
        assignments = {
            "A_PY_1": ("Thu 2", 1, "LAB01"),
            "A_PY_2": ("Thu 3", 1, "LAB01"),
            "A_MATH_1": ("Thu 2", 2, "P101"),
            "A_MATH_2": ("Thu 3", 2, "P101"),
            "A_DB_1": ("Thu 2", 3, "LAB01"),
            "A_DB_2": ("Thu 3", 3, "LAB01"),
            "B_PY_1": ("Thu 4", 1, "LAB01"),
            "B_PY_2": ("Thu 5", 1, "LAB01"),
            "B_MATH_1": ("Thu 4", 2, "P101"),
            "B_MATH_2": ("Thu 5", 2, "P101"),
            "B_DB_1": ("Thu 4", 3, "LAB01"),
            "B_DB_2": ("Thu 5", 3, "LAB01"),
        }
        return assignments

    def test_domains_use_correct_room_types(self):
        domains = build_domains(LESSONS)
        self.assertEqual(set(domains), {lesson["id"] for lesson in LESSONS})
        for lesson in LESSONS:
            for _day, _period, room in domains[lesson["id"]]:
                self.assertEqual(ROOMS[room], lesson["room_type"])

    def test_valid_schedule_has_no_violations(self):
        schedule = self.make_valid_schedule()
        self.assertEqual(find_violations(schedule, LESSONS), [])

    def test_class_conflict_is_detected(self):
        schedule = self.make_valid_schedule()
        schedule["A_MATH_1"] = schedule["A_PY_1"]
        violations = find_violations(schedule, LESSONS)
        self.assertTrue(any("Trung tiet cua lop" in item for item in violations))

    def test_simpleai_csp_model_contains_variables_domains_and_constraints(self):
        problem = build_csp_problem(LESSONS)
        self.assertEqual(set(problem.variables), {lesson["id"] for lesson in LESSONS})
        self.assertEqual(set(problem.domains), {lesson["id"] for lesson in LESSONS})
        self.assertEqual(len(problem.constraints), len(LESSONS) * (len(LESSONS) - 1) // 2)

    def test_simpleai_constraints_accept_valid_schedule(self):
        problem = build_csp_problem(LESSONS)
        assignment = self.make_valid_schedule()
        self.assertEqual(count_violated_csp_constraints(problem, assignment), 0)

    def test_bat_returns_valid_schedule_for_demo_seed(self):
        schedule, initial_fitness, best_fitness, history, _elapsed = solve_bat(
            lessons=LESSONS,
            bat_count=40,
            max_iterations=300,
            seed=3,
        )
        self.assertGreaterEqual(initial_fitness, 0)
        self.assertEqual(best_fitness, 0)
        self.assertEqual(find_violations(schedule, LESSONS), [])
        self.assertGreaterEqual(len(history), 1)


if __name__ == "__main__":
    unittest.main()
