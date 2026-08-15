import { useEffect, useRef, useState } from "react";
import "./App.css";

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || "http://localhost:5000";
const SESSION_STORAGE_KEY = "trip-agent-session-id";

const TRACE_LABELS = {
  reasoning: { icon: "💭", label: "추론" },
  tool_call: { icon: "🔧", label: "도구 호출" },
  tool_result: { icon: "📥", label: "도구 결과" },
  text: { icon: "🗨️", label: "중간 응답" },
};

function createSessionId() {
  if (window.crypto?.randomUUID) return window.crypto.randomUUID();
  return `session-${Date.now()}-${Math.random().toString(16).slice(2)}`;
}

function getSessionId() {
  let sessionId = sessionStorage.getItem(SESSION_STORAGE_KEY);
  if (!sessionId) {
    sessionId = createSessionId();
    sessionStorage.setItem(SESSION_STORAGE_KEY, sessionId);
  }
  return sessionId;
}

function TraceStep({ step }) {
  const meta = TRACE_LABELS[step.type] || TRACE_LABELS.text;

  return (
    <div className={`trace-step trace-${step.type}`}>
      <div className="trace-step-header">
        <span className="trace-icon">{meta.icon}</span>
        <span className="trace-label">
          {meta.label}
          {step.name ? `: ${step.name}` : ""}
        </span>
      </div>
      {step.type === "tool_call" ? (
        <pre className="trace-args">{JSON.stringify(step.args, null, 2)}</pre>
      ) : (
        <p>{step.type === "tool_result" ? step.content : step.text}</p>
      )}
    </div>
  );
}

function TraceBlock({ trace, open, onToggle }) {
  if (!trace || trace.length === 0) return null;

  return (
    <div className="trace-block">
      <button type="button" className="trace-toggle" onClick={onToggle}>
        {open ? "▼" : "▶"} 에이전트 진행 과정 ({trace.length}단계)
      </button>
      {open && (
        <div className="trace-steps">
          {trace.map((step, i) => (
            <TraceStep key={i} step={step} />
          ))}
        </div>
      )}
    </div>
  );
}

export default function App() {
  const [messages, setMessages] = useState([
    {
      role: "assistant",
      content:
        "안녕하세요! 출장계획 에이전트입니다. 출장자 이름, 목적지, 출장 기간, 목적을 알려주시면 출장 계획 접수를 도와드릴게요.",
      trace: [],
    },
  ]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [collapsedTrace, setCollapsedTrace] = useState(() => new Set());
  const sessionIdRef = useRef(getSessionId());
  const bottomRef = useRef(null);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, loading]);

  function toggleTrace(idx) {
    setCollapsedTrace((prev) => {
      const next = new Set(prev);
      if (next.has(idx)) {
        next.delete(idx);
      } else {
        next.add(idx);
      }
      return next;
    });
  }

  async function sendMessage() {
    const text = input.trim();
    if (!text || loading) return;

    setMessages((prev) => [...prev, { role: "user", content: text }]);
    setInput("");
    setLoading(true);
    setError("");

    try {
      const res = await fetch(`${API_BASE_URL}/api/chat`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ message: text, session_id: sessionIdRef.current }),
      });
      const data = await res.json();

      if (!res.ok) {
        throw new Error(data.error || "요청 처리 중 오류가 발생했습니다.");
      }

      setMessages((prev) => [...prev, { role: "assistant", content: data.reply, trace: data.trace || [] }]);
    } catch (err) {
      setError(err.message || "서버에 연결할 수 없습니다.");
    } finally {
      setLoading(false);
    }
  }

  function handleKeyDown(e) {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      sendMessage();
    }
  }

  return (
    <div className="chat-app">
      <header className="chat-header">
        <h1>출장계획 에이전트</h1>
        <p>대화로 출장 정보를 알려주시면 자동으로 출장 계획을 접수합니다. 에이전트의 추론·도구 호출 과정도 함께 표시됩니다.</p>
      </header>

      <div className="chat-messages">
        {messages.map((msg, idx) => (
          <div key={idx} className={`chat-bubble ${msg.role}`}>
            <span className="chat-role">{msg.role === "user" ? "나" : "에이전트"}</span>
            {msg.role === "assistant" && (
              <TraceBlock trace={msg.trace} open={!collapsedTrace.has(idx)} onToggle={() => toggleTrace(idx)} />
            )}
            <p>{msg.content}</p>
          </div>
        ))}
        {loading && (
          <div className="chat-bubble assistant">
            <span className="chat-role">에이전트</span>
            <p className="typing">생각하는 중...</p>
          </div>
        )}
        <div ref={bottomRef} />
      </div>

      {error && <div className="chat-error">{error}</div>}

      <div className="chat-input-bar">
        <textarea
          value={input}
          onChange={(e) => setInput(e.target.value)}
          onKeyDown={handleKeyDown}
          placeholder="메시지를 입력하세요 (예: 다음주 월요일부터 3일간 도쿄로 고객 미팅 출장 갑니다)"
          rows={2}
        />
        <button onClick={sendMessage} disabled={loading || !input.trim()}>
          보내기
        </button>
      </div>
    </div>
  );
}
