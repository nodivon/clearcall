"""최종 기획안에 나온 차량 3대의 호출 순서를 비교한다. 외부 연결 없음."""

from itertools import permutations

from schedule import Truck, schedule


DEADLINE = 22 * 60
RELEASE = 20 * 60 + 25


def clock(minutes):
    return f"{minutes // 60:02d}:{minutes % 60:02d}"


def show_scenario(title, release, travel_a):
    print(f"\n{title}")
    trucks = (Truck("A", travel_a), Truck("B", 5), Truck("C", 20))
    candidates = []
    for order in permutations(trucks):
        plan = schedule(order, release)
        if plan is None:
            print("수동 확인 · 호출 보류")
            return
        label = " → ".join(truck.name for truck in order)
        margin = DEADLINE - plan.exit_time
        status = f"{margin}분 여유" if margin >= 0 else f"{-margin}분 초과"
        print(f"  {label}    {clock(plan.exit_time)}    {status}")
        candidates.append((label, plan))

    # 동률이면 기존 A, B, C 순서로 생성한 후보 중 앞선 후보를 유지한다.
    label, best = min(candidates, key=lambda item: item[1].exit_time)
    if best.exit_time > DEADLINE:
        print(f"호출 보류 · 가장 이른 출차 {clock(best.exit_time)} · 일정 재협의")
        return
    print(f"운영사 검토 순서    {label}")
    for slot in best.slots:
        print(f"  {slot.truck}    출발 {clock(slot.depart)}    "
              f"상차 {clock(slot.start_loading)}–{clock(slot.end_loading)}")


if __name__ == "__main__":
    show_scenario("기본 사례 · 통로 확보 20:25", RELEASE, 20)
    show_scenario("퇴장 지연 · 통로 확보 20:35", RELEASE + 10, 20)
    show_scenario("도로 정체 · A의 접근시간 40분", RELEASE, 40)
    show_scenario("현장 통로 상태 미확인", None, 20)
