from langchain.agents import create_agent
from langchain_core.messages import AIMessage, HumanMessage, ToolMessage
from langchain_google_genai import ChatGoogleGenerativeAI

from config import GEMINI_MODEL, GOOGLE_API_KEY
from tools import TOOLS

SYSTEM_PROMPT = """당신은 회사의 업무를 도와주는 에이전트이며, 필요한 경우 제공된 도구(tool)를 호출해 실제 작업을 수행합니다.

각 도구가 어떤 정보를 필요로 하는지는 이 프롬프트가 아니라 해당 도구 자체의 파라미터 스키마(JSON Schema)로 판단하세요:
- 도구 스키마의 required 파라미터는 값이 모두 확인되기 전까지 그 도구를 호출하지 말고, 부족한 항목을 사용자에게 구체적으로 물어보세요.
- required가 아닌(선택) 파라미터는 사용자가 언급하지 않았다면 되묻지 말고, 해당 파라미터의 description과 기본값에 안내된 대로 스스로 판단해서 채운 뒤 도구를 호출하세요.

도구 호출 결과는 사용자에게 명확하게 전달하세요.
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
            thinking_config={"include_thoughts": True, "thinking_budget": -1},
        )
        _agent = create_agent(llm, TOOLS, system_prompt=SYSTEM_PROMPT)
    return _agent


def _normalize_content_blocks(content):
    """content는 문자열이거나 {"type": "text"|"thinking", ...} 블록 리스트일 수 있다. {"type", "text"} 형태로 통일한다."""
    if isinstance(content, str):
        return [{"type": "text", "text": content}] if content else []
    if isinstance(content, list):
        blocks = []
        for block in content:
            if isinstance(block, str):
                blocks.append({"type": "text", "text": block})
            elif isinstance(block, dict):
                block_type = block.get("type", "text")
                text = block.get("text") or block.get("thinking") or ""
                blocks.append({"type": block_type, "text": text})
        return blocks
    return []


def _content_to_text(content) -> str:
    return "".join(b["text"] for b in _normalize_content_blocks(content) if b["type"] == "text")


def _build_trace(messages) -> list[dict]:
    """이번 턴에 새로 생성된 메시지들로부터 추론/도구 호출/도구 결과 단계를 순서대로 뽑아낸다."""
    trace = []
    last_index = len(messages) - 1
    for i, msg in enumerate(messages):
        if isinstance(msg, AIMessage):
            is_final = i == last_index
            for block in _normalize_content_blocks(msg.content):
                if block["type"] == "thinking" and block["text"]:
                    trace.append({"type": "reasoning", "text": block["text"]})
                elif block["type"] == "text" and block["text"] and not is_final:
                    trace.append({"type": "text", "text": block["text"]})
            for call in msg.tool_calls or []:
                trace.append({"type": "tool_call", "name": call["name"], "args": call.get("args", {})})
        elif isinstance(msg, ToolMessage):
            trace.append({"type": "tool_result", "name": getattr(msg, "name", ""), "content": _content_to_text(msg.content)})
    return trace


def run_turn(history: list, user_message: str):
    """사용자 메시지 하나를 에이전트에 실행시키고 (응답 텍스트, 진행 과정 trace, 갱신된 히스토리)를 반환한다."""
    agent = get_agent()
    messages_in = history + [HumanMessage(content=user_message)]
    result = agent.invoke({"messages": messages_in})
    all_messages = result["messages"]
    new_messages = all_messages[len(messages_in):]

    reply = ""
    for msg in reversed(new_messages):
        if isinstance(msg, AIMessage):
            text = _content_to_text(msg.content)
            if text:
                reply = text
                break

    trace = _build_trace(new_messages)
    return reply, trace, all_messages
