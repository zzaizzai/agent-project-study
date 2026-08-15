import uuid

from flask import Flask, jsonify, request
from flask_cors import CORS
from langchain_core.messages import HumanMessage

from agent import extract_reply, get_agent
from config import FLASK_PORT

app = Flask(__name__)
CORS(app)

_sessions: dict[str, list] = {}
_trip_plans: dict[str, dict] = {}


@app.route("/api/health", methods=["GET"])
def health():
    return jsonify({"status": "ok"})


@app.route("/api/chat", methods=["POST"])
def chat():
    data = request.get_json(silent=True) or {}
    message = (data.get("message") or "").strip()
    session_id = data.get("session_id") or str(uuid.uuid4())

    if not message:
        return jsonify({"error": "message가 비어 있습니다."}), 400

    history = _sessions.setdefault(session_id, [])

    try:
        agent = get_agent()
        result = agent.invoke({"messages": history + [HumanMessage(content=message)]})
    except RuntimeError as exc:
        return jsonify({"error": str(exc)}), 500
    except Exception as exc:  # Gemini/네트워크 오류 등을 사용자에게 JSON으로 전달
        return jsonify({"error": f"에이전트 호출 중 오류가 발생했습니다: {exc}"}), 502

    _sessions[session_id] = result["messages"]
    reply = extract_reply(result["messages"])

    return jsonify({"session_id": session_id, "reply": reply})


@app.route("/api/trip-plans", methods=["POST"])
def create_trip_plan():
    """에이전트의 submit_trip_plan 도구가 호출하는 출장 신청 API. 실제 서비스에서는 사내 시스템/외부 API로 대체하면 됩니다."""
    payload = request.get_json(silent=True) or {}
    required = ["traveler_name", "destination", "start_date", "end_date", "purpose"]
    missing = [key for key in required if not payload.get(key)]
    if missing:
        return jsonify({"error": f"필수 항목 누락: {', '.join(missing)}"}), 400

    plan_id = str(uuid.uuid4())[:8]
    _trip_plans[plan_id] = payload
    return jsonify({"id": plan_id, "status": "submitted", **payload}), 201


@app.route("/api/trip-plans/<plan_id>", methods=["GET"])
def get_trip_plan(plan_id):
    plan = _trip_plans.get(plan_id)
    if plan is None:
        return jsonify({"error": "존재하지 않는 출장 계획입니다."}), 404
    return jsonify({"id": plan_id, **plan})


if __name__ == "__main__":
    app.run(port=FLASK_PORT, debug=True)
