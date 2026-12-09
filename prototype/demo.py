"""기획안의 차량 3대를 비교하는 오프라인 시뮬레이션."""

import argparse
from itertools import permutations

from schedule import Truck, schedule


DEADLINE = 22 * 60
RELEASE = 20 * 60 + 25


def clock(minutes):
    day, minute = divmod(minutes, 24 * 60)
    prefix = f"{day}일 후 " if day else ""
    return f"{prefix}{minute // 60:02d}:{minute % 60:02d}"


def read_clock(value):
    try:
        hour, minute = map(int, value.split(":"))
    except ValueError:
        raise argparse.ArgumentTypeError("시각은 HH:MM 형식으로 입력하세요.") from None
    if not (0 <= hour < 24 and 0 <= minute < 60):
        raise argparse.ArgumentTypeError("당일 00:00~23:59 범위로 입력하세요.")
    return hour * 60 + minute


def read_order(value):
    order = value.upper()
    if sorted(order) != list("ABC"):
        raise argparse.ArgumentTypeError("A, B, C를 한 번씩 입력하세요. 예: BCA")
    return order


def show_scenario(title, release, travel_a, current_order="ABC", *, estimated=False, b_ready=0):
    print(f"\n{title}")
    trucks = {"A": Truck("A", travel_a), "B": Truck("B", 5, ready=b_ready), "C": Truck("C", 20)}
    candidates = []
    for order in permutations(trucks[name] for name in current_order):
        plan = schedule(order, release)
        if plan is None:
            print("수동 확인 · 호출 보류")
            return
        label = " → ".join(truck.name for truck in order)
        margin = DEADLINE - plan.exit_time
        status = f"{margin}분 여유" if margin >= 0 else f"{-margin}분 초과"
        print(f"  {label}    {clock(plan.exit_time)}    {status}")
        candidates.append((label, plan))

    # permutations의 첫 후보가 현재 순서다. min은 동률인 첫 후보를 유지한다.
    label, best = min(candidates, key=lambda item: item[1].exit_time)
    if best.exit_time > DEADLINE:
        print(f"호출 보류 · 가장 이른 출차 {clock(best.exit_time)} · 일정 재협의")
        return
    if estimated:
        print(f"예상 순서    {label}    예상 출차 {clock(best.exit_time)}")
        print("호출 보류 · 현장에서 통로 확보를 확인한 뒤 다시 계산")
        return
    print(f"운영사 검토 순서    {label}")
    for slot in best.slots:
        print(f"  {slot.truck}    출발 {clock(slot.depart)}    "
              f"상차 {clock(slot.start_loading)}–{clock(slot.end_loading)}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    timing = parser.add_mutually_exclusive_group()
    timing.add_argument("--confirmed", type=read_clock, metavar="HH:MM",
                        help="가상 현장에서 확인한 통로 확보 시각")
    timing.add_argument("--expected", type=read_clock, metavar="HH:MM",
                        help="퇴장 예상 시각으로 비교만 수행")
    parser.add_argument("--a-travel", type=int, metavar="분", help="차량 A의 이동시간")
    parser.add_argument("--b-ready", type=read_clock, metavar="HH:MM",
                        help="차량 B가 대기 장소에서 출발할 수 있는 가장 이른 시각")
    parser.add_argument("--order", type=read_order, help="현재 호출 순서 (기본 ABC)")
    args = parser.parse_args()
    if all(value is None for value in vars(args).values()):
        show_scenario("기본 사례 · 통로 확보 20:25", RELEASE, 20)
        show_scenario("퇴장 지연 · 통로 확보 20:35", RELEASE + 10, 20)
        show_scenario("도로 정체 · A의 접근시간 40분", RELEASE, 40)
        show_scenario("현장 통로 상태 미확인", None, 20)
        return
    if args.a_travel is not None and args.a_travel < 0:
        parser.error("--a-travel에는 0분 이상을 입력하세요.")
    estimated = args.expected is not None
    show_scenario(
        "퇴장 예상에 따른 사전 비교" if estimated else "가상 현장 입력",
        args.expected if estimated else args.confirmed,
        20 if args.a_travel is None else args.a_travel,
        args.order or "ABC",
        estimated=estimated,
        b_ready=args.b_ready or 0,
    )


if __name__ == "__main__":
    main()
