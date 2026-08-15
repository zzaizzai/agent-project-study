import requests
from langchain_core.tools import tool
from pydantic import BaseModel, Field

from config import BACKEND_BASE_URL


class TripPlanInput(BaseModel):
    traveler_name: str = Field(description="출장자 이름")
    destination: str = Field(description="출장 목적지 (도시/국가)")
    start_date: str = Field(description="출장 시작일, YYYY-MM-DD 형식")
    end_date: str = Field(description="출장 종료일, YYYY-MM-DD 형식")
    purpose: str = Field(description="출장 목적 (예: 고객 미팅, 컨퍼런스 참석 등)")
    budget: float = Field(default=0, description="예상 예산(원 단위). 모르면 0")
    transportation: str = Field(default="", description="희망 교통수단(예: 비행기, KTX). 모르면 빈 문자열")
    accommodation_needed: bool = Field(default=True, description="숙박이 필요한지 여부")


@tool("submit_trip_plan", args_schema=TripPlanInput)
def submit_trip_plan(
    traveler_name: str,
    destination: str,
    start_date: str,
    end_date: str,
    purpose: str,
    budget: float = 0,
    transportation: str = "",
    accommodation_needed: bool = True,
) -> str:
    """출장 신청에 필요한 필수 정보(출장자, 목적지, 시작일, 종료일, 목적)가 모두 확인되었을 때만 호출합니다.
    이 도구는 실제로 백엔드의 출장 신청 API(/api/trip-plans)를 호출해 출장 계획을 접수합니다.
    필요한 정보가 하나라도 부족하면 이 도구를 호출하지 말고, 먼저 사용자에게 되물어 정보를 모아야 합니다."""
    payload = {
        "traveler_name": traveler_name,
        "destination": destination,
        "start_date": start_date,
        "end_date": end_date,
        "purpose": purpose,
        "budget": budget,
        "transportation": transportation,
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
