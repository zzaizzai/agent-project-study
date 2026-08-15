from typing import Literal

import requests
from langchain_core.tools import tool
from pydantic import BaseModel, Field

from config import BACKEND_BASE_URL

# 세 가지 값으로 제한 — Pydantic의 Literal은 JSON Schema의 enum으로 변환되어 Function Calling
# 표준에 따라 모델이 이 목록 밖의 값을 넣지 못하도록 스키마 차원에서 강제한다.
TransportationOption = Literal["비행기", "전철", "택시"]


class TripPlanInput(BaseModel):
    # 기본값이 없는 필드 = JSON Schema의 required 목록에 자동으로 들어간다 (Function Calling 표준).
    # 에이전트는 시스템 프롬프트가 아니라 이 스키마의 required 여부로 필수/선택을 판단하므로,
    # 필수/선택을 바꾸려면 여기서 default 유무만 조정하면 된다.
    traveler_name: str = Field(description="출장자 이름")
    destination: str = Field(description="출장 목적지 (도시/국가)")
    start_date: str = Field(description="출장 시작일, YYYY-MM-DD 형식")
    end_date: str = Field(description="출장 종료일, YYYY-MM-DD 형식")
    purpose: str = Field(description="출장 목적 (예: 고객 미팅, 컨퍼런스 참석 등)")
    transportation: TransportationOption = Field(description="희망 교통수단. 비행기, 전철, 택시 중 하나만 선택 가능")

    # 기본값이 있는 필드 = required 목록에서 빠진다. description에 "언급 없으면 어떻게 채울지"를 명시해
    # 에이전트가 굳이 되묻지 않고 스스로 판단하도록 한다.
    budget: float = Field(default=0, description="예상 예산(원 단위). 사용자가 언급하지 않았다면 0을 사용하고 되묻지 않는다.")
    accommodation_needed: bool = Field(
        default=True, description="숙박 필요 여부. 사용자가 언급하지 않았다면 출장 기간 등 맥락으로 스스로 판단하고 되묻지 않는다."
    )


# Flask 쪽 /api/trip-plans 검증이 이 스키마의 required와 별도로 관리되면 다시 어긋날 수 있으므로,
# 같은 required 목록을 여기서 export해서 app.py가 그대로 재사용한다.
REQUIRED_TRIP_PLAN_FIELDS: list[str] = TripPlanInput.model_json_schema()["required"]


@tool("submit_trip_plan", args_schema=TripPlanInput)
def submit_trip_plan(
    traveler_name: str,
    destination: str,
    start_date: str,
    end_date: str,
    purpose: str,
    transportation: TransportationOption,
    budget: float = 0,
    accommodation_needed: bool = True,
) -> str:
    """출장 계획을 접수한다. 이 스키마의 required 파라미터가 모두 확인되었을 때 호출한다.
    실제로는 백엔드의 출장 신청 API(/api/trip-plans)를 호출해 접수를 완료한다."""
    payload = {
        "traveler_name": traveler_name,
        "destination": destination,
        "start_date": start_date,
        "end_date": end_date,
        "purpose": purpose,
        "transportation": transportation,
        "budget": budget,
        "accommodation_needed": accommodation_needed,
    }
    try:
        response = requests.post(f"{BACKEND_BASE_URL}/api/trip-plans", json=payload, timeout=10)
        response.raise_for_status()
    except requests.RequestException as exc:
        return f"출장 계획 접수에 실패했습니다: {exc}"

    data = response.json()
    return (
        f"출장 계획이 접수되었습니다. 접수번호: {data['id']}, "
        f"목적지: {destination}, 기간: {start_date} ~ {end_date}, 목적: {purpose}"
    )


TOOLS = [submit_trip_plan]
