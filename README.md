# 출장계획 에이전트 (LangChain + Gemini + Flask + React)

LangChain 기반 에이전트가 대화로 출장 정보를 수집하고, 정보가 모이면 tool을 통해 내부 API(`/api/trip-plans`)를 호출해 출장 계획을 접수합니다.
LLM은 Google AI Studio의 Gemini 모델을 사용합니다.

## 구조

```
backend/    Flask API 서버 + LangChain 에이전트
frontend/   React(Vite) 채팅 UI
```

## 1. 백엔드 설정

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
```

`.env` 파일을 열어 아래 값을 채워주세요.

- `GOOGLE_API_KEY`: [Google AI Studio](https://aistudio.google.com/)에서 발급받은 API 키
- `GEMINI_MODEL`: 사용할 Gemini 모델 ID (기본값 `gemini-3.5-flash-lite`, 확인 완료). AI Studio 콘솔에 보이는 표시 이름(예: "Gemini 3.5 Flash Lite")을 그대로 넣으면 `unexpected model name format` 오류가 나므로, 반드시 소문자-하이픈 형식(예: `gemini-3.5-flash-lite`)으로 입력하세요.
- `FLASK_PORT`: 백엔드 포트 (기본 5000)
- `BACKEND_BASE_URL`: 에이전트의 tool이 `/api/trip-plans`를 호출할 때 사용할 베이스 URL (기본 `http://localhost:5000`)

백엔드 실행:

```bash
python app.py
```

## 2. 프론트엔드 설정

```bash
cd frontend
npm install
copy .env.example .env
npm run dev
```

`frontend/.env`의 `VITE_API_BASE_URL`이 백엔드 주소(기본 `http://localhost:5000`)와 일치하는지 확인하세요.

브라우저에서 Vite가 안내하는 주소(기본 `http://localhost:5173`)로 접속하면 채팅 화면이 열립니다.

## 3. 사용 예시

채팅창에 아래처럼 입력해보세요.

```
저는 홍길동이고, 다음주 월요일부터 3일간 도쿄로 고객 미팅 출장을 갑니다. 예산은 150만원 정도예요.
```

에이전트가 부족한 정보(출장자/목적지/기간/목적 등)를 되물어 모두 확인되면, `submit_trip_plan` tool을 호출해 백엔드의 `/api/trip-plans` API로 출장 계획을 접수하고 접수번호를 알려줍니다.

## 4. 확장하기

- `backend/tools.py`의 `submit_trip_plan`을 실제 사내 출장 시스템이나 외부 API 호출로 교체하면 mock에서 실제 서비스로 전환할 수 있습니다.
- 항공/호텔 검색 등 추가 tool이 필요하면 같은 파일에 `@tool`로 정의한 뒤 `TOOLS` 리스트에 추가하고, `backend/agent.py`의 `SYSTEM_PROMPT`에 사용 방법을 안내하면 됩니다.
- 현재 대화 히스토리는 서버 메모리(dict)에 세션 단위로 저장되므로, 서버를 재시작하면 초기화됩니다. 영속 저장이 필요하면 DB나 파일 기반 저장소로 교체하세요.
