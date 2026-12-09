"""기존 마감 검산 6건과 최종 기획안의 순서 변경 사례를 재현한다."""

import os
import subprocess
import sys
import unittest
from dataclasses import replace
from itertools import permutations
from pathlib import Path

from schedule import Truck, schedule


class ProposalExamples(unittest.TestCase):
    def test_original_deadline_cases(self):
        a, b, c = (Truck(name, 20) for name in "ABC")
        release = 20 * 60 + 15
        cases = [
            ("20:15 통로 확보", release, (a, b, c), 0),
            ("20:25 통로 확보", release + 10, (a, b, c), -10),
            ("첫 상차 20분 지연", release, (replace(a, load=45), b, c), -20),
            ("두 번째 차량 준비 지연", release, (a, replace(b, ready=1270), c), -30),
            ("보행 재통제", None, (a, b, c), None),
            ("접근시간 미확인", release, (replace(a, travel=None), b, c), None),
        ]
        for name, confirmed, order, margin in cases:
            with self.subTest(name=name):
                plan = schedule(order, confirmed)
                if margin is None:
                    self.assertIsNone(plan)
                else:
                    self.assertEqual(22 * 60 - plan.exit_time, margin)
                    for previous, current in zip(plan.slots, plan.slots[1:]):
                        self.assertGreaterEqual(current.start_loading, previous.end_loading)
                    self.assertTrue(all(slot.depart >= confirmed for slot in plan.slots))

    def test_final_proposal(self):
        a, b, c = Truck("A", 20), Truck("B", 5), Truck("C", 20)
        confirmed = 20 * 60 + 25
        self.assertEqual(schedule((a, b, c), confirmed).exit_time, 22 * 60 + 10)
        best = schedule((b, a, c), confirmed)
        self.assertEqual(best.exit_time, 21 * 60 + 55)
        self.assertEqual([s.depart for s in best.slots], [1225, 1235, 1260])
        self.assertEqual([s.start_loading for s in best.slots], [1230, 1255, 1280])
        delayed = [schedule(order, confirmed + 10) for order in permutations((a, b, c))]
        self.assertEqual(min(p.exit_time for p in delayed), 22 * 60 + 5)
        a = replace(a, travel=40)
        self.assertEqual(schedule((b, a, c), confirmed).exit_time, 22 * 60 + 5)
        self.assertEqual(schedule((b, c, a), confirmed).exit_time, 21 * 60 + 55)

    def test_departures_follow_the_named_call_order(self):
        a, b, c = Truck("A", 60), Truck("B", 5), Truck("C", 20)
        plan = schedule((b, c, a), 20 * 60 + 25)
        self.assertEqual([s.depart for s in plan.slots], [1225, 1235, 1235])
        self.assertEqual(plan.exit_time, 22 * 60 + 10)
        for order in permutations((a, b, c)):
            plan = schedule(order, 1225)
            for previous, current in zip(plan.slots, plan.slots[1:]):
                self.assertGreaterEqual(current.depart, previous.depart)
                self.assertGreaterEqual(current.start_loading, previous.end_loading)
            for truck, slot in zip(order, plan.slots):
                self.assertEqual(slot.start_loading, slot.depart + truck.travel)

    def run_demo(self, *args):
        result = subprocess.run(
            [sys.executable, str(Path(__file__).with_name("demo.py")), *args],
            capture_output=True, text=True, encoding="utf-8",
            env={**os.environ, "PYTHONIOENCODING": "utf-8"},
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        return result.stdout

    def test_current_order_wins_an_optimal_tie(self):
        out = self.run_demo("--confirmed", "20:25", "--order", "BCA")
        self.assertIn("운영사 검토 순서    B → C → A", out)

    def test_deadline_boundary(self):
        on_time = self.run_demo("--confirmed", "20:30")
        self.assertIn("22:00    0분 여유", on_time)
        self.assertIn("운영사 검토 순서", on_time)
        late = self.run_demo("--confirmed", "20:31")
        self.assertIn("호출 보류 · 가장 이른 출차 22:01", late)
        self.assertNotIn("운영사 검토 순서", late)

    def test_forecast_and_unknown_clearance_do_not_give_departures(self):
        forecast = self.run_demo("--expected", "20:25")
        self.assertIn("예상 출차 21:55", forecast)
        self.assertIn("호출 보류", forecast)
        self.assertNotIn("출발 ", forecast)
        unconfirmed = self.run_demo("--a-travel", "40")
        self.assertIn("수동 확인 · 호출 보류", unconfirmed)
        self.assertNotIn("운영사 검토 순서", unconfirmed)

    def test_nearest_truck_is_not_ready(self):
        out = self.run_demo("--confirmed", "20:15", "--b-ready", "20:45")
        self.assertIn("B → A → C    22:15", out)
        self.assertIn("A → B → C    22:00", out)
        self.assertIn("운영사 검토 순서    A → B → C", out)

    def test_delayed_truck_changes_recommendation(self):
        out = self.run_demo("--confirmed", "20:25", "--a-travel", "40")
        self.assertIn("운영사 검토 순서    B → C → A", out)
        self.assertIn("B → A → C    22:05", out)
        self.assertIn("B → C → A    21:55", out)


if __name__ == "__main__":
    unittest.main()
