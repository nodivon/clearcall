"""한 상차 공간을 순서대로 쓰는 예선 시나리오. 시각과 소요시간은 분 단위다."""

from dataclasses import dataclass
from typing import Optional


@dataclass(frozen=True)
class Truck:
    name: str
    travel: Optional[int]
    load: int = 25
    ready: int = 0  # 지정 대기 장소에서 출발할 수 있는 가장 이른 시각


@dataclass(frozen=True)
class Slot:
    truck: str
    depart: int
    start_loading: int
    end_loading: int


@dataclass(frozen=True)
class Schedule:
    slots: tuple[Slot, ...]
    exit_time: int


def schedule(order: tuple[Truck, ...], release: Optional[int], exit_travel: int = 10) -> Optional[Schedule]:
    """현장 해제 시각이나 접근시간이 미확인이면 시간표 생성을 보류한다."""
    if not order:
        raise ValueError("차량이 한 대 이상 필요합니다.")
    if release is None or any(truck.travel is None for truck in order):
        return None
    if exit_travel < 0 or any(truck.load <= 0 or truck.travel < 0 for truck in order):
        raise ValueError("작업시간은 양수, 이동시간은 0 이상이어야 합니다.")

    slots = []
    bay_free = release
    previous_departure = release
    for truck in order:
        # 도착 즉시 상차한다. 다음 차는 직전 차보다 먼저 출발할 수 없다.
        depart = max(previous_departure, truck.ready, bay_free - truck.travel)
        start = depart + truck.travel
        bay_free = start + truck.load
        slots.append(Slot(truck.name, depart, start, bay_free))
        previous_departure = depart
    return Schedule(tuple(slots), bay_free + exit_travel)
