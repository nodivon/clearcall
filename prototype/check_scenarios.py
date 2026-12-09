"""기존 마감 검산 6건과 최종 기획안의 순서 변경 사례를 재현한다."""

import unittest
from dataclasses import replace
from itertools import permutations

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


if __name__ == "__main__":
    unittest.main()
