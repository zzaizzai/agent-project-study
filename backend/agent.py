from langchain.agents import create_agent
from langchain_core.messages import AIMessage
from langchain_google_genai import ChatGoogleGenerativeAI

from config import GEMINI_MODEL, GOOGLE_API_KEY
from tools import TOOLS

SYSTEM_PROMPT = """당신은 회사의 출장계획 수립을 도와주는 에이전트입니다.
사용자와 자연스럽게 대화하면서 출장 신청에 필요한 아래 정보를 수집하세요:
- 출장자 이름
- 출장 목적지
- 출장 시작일 / 종료일
- 출장 목적
- (선택) 예상 예산, 희망 교통수단, 숙박 필요 여부

출장자, 목적지, 시작일, 종료일, 목적 다섯 가지가 모두 확인되면 submit_trip_plan 도구를 호출해 출장 계획을 접수하세요.
필수 정보가 하나라도 부족하면 도구를 호출하지 말고, 부족한 항목을 사용자에게 구체적으로 물어보세요.
도구 호출 결과(접수번호 등)를 받으면 사용자에게 결과를 명확히 알려주세요.
항상 한국어로 친절하고 간결하게 답하세요."""

_agent = None


def get_agent():
    global _agent
    if _agent is None:
        if not GOOGLE_API_KEY:
            raise RuntimeError("GOOGLE_API_KEY가 설정되지 않았습니다. backend/.env 파일을 확인하세요.")
        llm = ChatGoogleGenerativeAI(
            model=GEMINI_MODEL,
            google_api_key=GOOGLE_API_KEY,
            temperature=0.3,
        )
        _agent = create_agent(llm, TOOLS, system_prompt=SYSTEM_PROMPT)
    return _agent


def _content_to_text(content) -> str:
    """Gemini 응답의 content는 문자열이거나, {"type": "text", "text": ...} 블록 리스트일 수 있다."""
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts = []
        for block in content:
            if isinstance(block, str):
                parts.append(block)
            elif isinstance(block, dict) and block.get("type") == "text":
                parts.append(block.get("text", ""))
        return "".join(parts)
    return str(content)


def extract_reply(messages) -> str:
    """메시지 목록에서 가장 마지막 AI 최종 응답 텍스트를 꺼낸다."""
    for msg in reversed(messages):
        if isinstance(msg, AIMessage) and msg.content:
            return _content_to_text(msg.content)
    return ""
