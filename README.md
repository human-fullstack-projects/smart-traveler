# Smart Traveler

AI 대화로 여행 조건을 수집해 여행 코스를 추천하고, 사람이 직접 작성한 코스 공유·숙소 검색/예약/결제까지 이어지는 여행 플랫폼입니다.

React(프런트엔드) + Spring Boot(백엔드) + Python/FastAPI(AI 서버) + MariaDB로 구성된 멀티 서비스 구조이며, 모든 서비스를 함께 실행해야 전체 기능이 동작합니다.

## 목차

- [소개](#소개)
- [주요 기능](#주요-기능)
- [기술 스택](#기술-스택)
- [아키텍처](#아키텍처)
- [폴더 구조](#폴더-구조)
- [시작하기](#시작하기)
  - [요구 사항](#요구-사항)
  - [1. 저장소 클론](#1-저장소-클론)
  - [2. 데이터베이스 준비](#2-데이터베이스-준비)
  - [3. 시크릿 및 환경 변수 준비](#3-시크릿-및-환경-변수-준비)
  - [4. AI 서버 실행](#4-ai-서버-실행)
  - [5. 백엔드(Spring Boot) 실행](#5-백엔드spring-boot-실행)
  - [6. 프런트엔드 실행](#6-프런트엔드-실행)
  - [7. 접속 확인](#7-접속-확인)
- [환경 변수](#환경-변수)
- [테스트](#테스트)
- [문서](#문서)
- [문제 해결](#문제-해결)

## 소개

Smart Traveler는 다음 네 가지 서비스가 함께 동작하는 팀 프로젝트입니다.

| 구분 | 역할 | 기본 주소 |
| --- | --- | --- |
| MariaDB | 대화·여행 조건·지역·관광지·예약·결제 등 전체 데이터 저장 | `3306` |
| AI 서버 (Python/FastAPI) | LangChain·LangGraph 기반 대화 조건 추출, 코스 추천 RAG, 관광공사 API 연동 | `http://127.0.0.1:8001` |
| 백엔드 (Spring Boot) | 화면 요청 처리, 인증, 예약/결제/관리자 기능, AI 서버 호출 | `http://localhost:8080` |
| 프런트엔드 (React) | 대화형 AI 추천, 코스 공유, 숙소 검색/예약, 마이페이지, 관리자 화면 | Vite 실행 시 표시되는 주소(기본 `5173`) |

## 주요 기능

- **AI 여행 대화 추천**: 자연어 대화에서 여행 조건(지역·기간·인원·동행·교통수단 등)을 추출하고, 저장된 코스를 임베딩 검색 + 취향 리랭킹(RAG)으로 추천합니다.
- **관광지 조회·저장**: 한국관광공사 TourAPI에서 지역별 관광지를 조회해 DB에 저장하고, 추천 후보로 사용합니다.
- **휴먼 코스(사람이 작성한 코스)**: 회원이 직접 작성한 여행 코스를 등록·검색·공유하고, 신고/관리자 처리 흐름을 제공합니다.
- **숙소 검색 및 예약**: 지역·일정 기준 숙소 검색, 객실 선택, 날짜별 재고 점유(홀드) 후 예약을 진행합니다.
- **결제(Toss Payments 연동)**: 예약 건에 대한 결제 준비·승인·상태 재조회를 테스트 연동으로 제공합니다.
- **인증/소셜 로그인**: 일반 로그인과 Google·Kakao OAuth2 로그인을 지원합니다.
- **마이페이지**: 내 코스, 예약, 후기, 취향 설정, 저장한 추천 코스 등을 조회·관리합니다.
- **업주(Owner) 페이지**: 사업자 정보·숙소 등록, 심사 상태 확인 등을 제공합니다.
- **관리자 대시보드**: 회원/업주/숙소/예약/결제/휴먼 코스/AI 코스 현황 관리, 승인·반려, 접근 로그를 제공합니다.
- **브라우저 푸시 알림**: VAPID 기반 Web Push로 예약 알림 등을 테스트할 수 있습니다.
- **카카오맵 연동**: 날짜별 코스와 숙소 위치를 지도에 표시합니다.

각 기능의 구현 범위와 제한 사항은 [문서](#문서) 절의 세부 문서를 참고하세요.

## 기술 스택

| 영역 | 스택 |
| --- | --- |
| 프런트엔드 | React 19, Vite |
| 백엔드 | Java 21, Spring Boot, Spring Security, Spring Data JPA, OAuth2 Client, Thymeleaf(관리자 화면), MariaDB JDBC |
| AI 서버 | Python 3.11+, FastAPI, LangChain/LangGraph, OpenAI API, ChromaDB(코스 벡터 검색) |
| 데이터베이스 | MariaDB |
| 외부 연동 | 한국관광공사 TourAPI(KorService2), Toss Payments(테스트), Web Push(VAPID), Kakao Map SDK, Google/Kakao OAuth2 |

## 아키텍처

```
React(frontend, Vite)
   │  /api 요청 (Vite 프록시)
   ▼
Spring Boot(smarttraveler) ── MariaDB (대화/조건/지역/관광지/예약/결제/회원 등)
   │  /internal/dialogue 호출
   ▼
Python AI 서버(ai-server, FastAPI)
   ├─ OpenAI API (조건 추출·추천)
   ├─ 한국관광공사 TourAPI (지역/관광지 조회)
   └─ ChromaDB (코스 임베딩 검색, 코스 RAG)
```

## 폴더 구조

```
smart-traveler/
├─ frontend/          # React + Vite 화면 (대화, 코스, 숙소, 마이페이지, 관리자 등)
├─ smarttraveler/     # Spring Boot 백엔드 (도메인별 패키지: auth, chat, human_course,
│                      #   mypage, owner, payment, push, recommendation, reservation,
│                      #   stay, tour, admin 등)
├─ ai-server/         # Python/FastAPI AI 서버 (대화 조건 추출, 코스 RAG, 벡터 DB)
├─ docs/              # 기능별 작업 결과/가이드 문서, DB 설정 안내
├─ data/              # 초기 데이터 및 DB 점검용 SQL
├─ db-backups/        # DB 백업 스냅샷
└─ secrets/           # 소셜 로그인 키(google.json, kakao.json) — Git 미추적
```

## 시작하기

### 요구 사항

- Java 21
- Python 3.11 이상
- Node.js / npm
- MariaDB
- OpenAI API 키 (AI 대화·추천용)
- 공공데이터포털 한국관광공사 국문 관광정보 서비스 일반 인증키(Decoding) (관광지 조회용)
- (선택) Toss Payments 테스트 키, Google/Kakao OAuth 키, Kakao Map JavaScript 키

### 1. 저장소 클론

```powershell
git clone https://github.com/human-fullstack-projects/smart-traveler.git
cd smart-traveler
```

### 2. 데이터베이스 준비

1. MariaDB를 실행하고 `docs/smart_travle db 설정.txt`에 따라 DB와 계정을 만듭니다.
2. 팀에서 공유한 기존 전체 스키마(예: `chat_sessions`, `chat_messages`, `region`, `place` 등)를 적용합니다.
3. 필요 시 `smarttraveler/db/chat_session_conditions.sql` 등 추가 SQL을 실행합니다(전체 스키마를 대신하지 않습니다).
4. 기본 연결 대상은 `smarttraveler/src/main/resources/application.properties`에서 확인하며, 로컬 DB를 쓰려면 실행 환경에서 `DB_URL`, `DB_USERNAME`, `DB_PASSWORD`를 재정의합니다.

> 기본값은 팀 공유 DB(`192.168.0.198:3306`)를 가리킵니다. 로컬 DB(`localhost:3306`)를 쓰려면 반드시 `DB_URL`을 지정하세요.

### 3. 시크릿 및 환경 변수 준비

- 소셜 로그인: `secrets/google.json`, `secrets/kakao.json`을 전달받아 `secrets/` 폴더에 둡니다.
- Kakao Map: `frontend/.env.example`을 `frontend/.env.local`로 복사하고 `VITE_KAKAO_MAP_APP_KEY`를 채웁니다.
- Toss Payments(선택): `smarttraveler/toss-test.properties`에 `TOSS_TEST_CLIENT_KEY`, `TOSS_TEST_SECRET_KEY`를 설정합니다.
- 전체 환경 변수 목록은 [환경 변수](#환경-변수) 절을 참고하세요.

### 4. AI 서버 실행

```powershell
cd ai-server
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt

$env:OPENAI_API_KEY = Read-Host "OpenAI API 키를 입력하세요"
$env:TOUR_API_KEY = Read-Host "공공데이터 일반 인증키(Decoding)를 입력하세요"

.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8001
```

`http://127.0.0.1:8001/health`가 `{"status":"ok"}`를 반환하면 정상 실행 중입니다.

### 5. 백엔드(Spring Boot) 실행

새 터미널에서 실행합니다.

```powershell
cd smarttraveler
.\gradlew.bat bootRun
```

AI 서버 주소를 변경했다면 `AI_SERVICE_URL` 환경 변수를 함께 설정합니다.

### 6. 프런트엔드 실행

새 터미널에서 실행합니다.

```powershell
cd frontend
npm ci
npm run dev
```

터미널에 표시되는 주소로 접속합니다. `/api` 요청은 Vite 프록시를 통해 `http://localhost:8080`으로 전달됩니다.

### 7. 접속 확인

1. 메인 화면에서 여행 계획 문장을 입력하고 대화를 시작합니다.
2. 부족한 조건에 답변하고, 필요하면 관광지를 가져와 조건에 반영합니다.
3. 조건 확인 후 추천을 요청해 코스 추천 결과를 확인합니다.

자세한 사용 흐름과 화면별 조작법은 [`docs/스마트트래블_실행_및_사용방법.md`](docs/스마트트래블_실행_및_사용방법.md)를 참고하세요.

## 환경 변수

| 변수 | 사용처 | 설명 |
| --- | --- | --- |
| `DB_URL`, `DB_USERNAME`, `DB_PASSWORD` | Spring Boot | MariaDB 접속 정보. 기본값은 팀 공유 DB |
| `AI_SERVICE_URL` | Spring Boot | Python AI 서버 주소 (기본 `http://127.0.0.1:8001`) |
| `APP_FRONTEND_URL` | Spring Boot | 프런트엔드 주소 (기본 `http://localhost:5173`) |
| `APP_DUMMY_DATA_ENABLED` | Spring Boot | 더미 데이터 삽입 여부 |
| `TOSS_TEST_CLIENT_KEY`, `TOSS_TEST_SECRET_KEY` | Spring Boot | Toss Payments 테스트 연동 키 |
| `WEB_PUSH_PUBLIC_KEY`, `WEB_PUSH_PRIVATE_KEY`, `WEB_PUSH_SUBJECT`, `WEB_PUSH_KEY_FILE` | Spring Boot | 브라우저 Web Push(VAPID) 설정 |
| `OPENAI_API_KEY` | AI 서버 | OpenAI API 키 (대화 조건 추출·추천) |
| `OPENAI_MODEL` | AI 서버 | 사용할 OpenAI 모델 (기본 `gpt-4o-mini`) |
| `TOUR_API_KEY` | AI 서버 | 한국관광공사 TourAPI 일반 인증키(Decoding) |
| `COURSE_RAG_ENABLED` | Spring Boot | 코스 RAG 추천 경로 사용 여부 (기본 `true`) |
| `VITE_KAKAO_MAP_APP_KEY` | 프런트엔드 | Kakao Map JavaScript SDK 키 |

API 키와 DB 비밀번호는 저장소나 공유 문서에 기록하지 않습니다.

## 테스트

```powershell
# Spring Boot
cd smarttraveler
.\gradlew.bat test

# AI 서버 (OpenAI 실제 호출 없음)
cd ai-server
.\.venv\Scripts\python.exe -m pytest -q
```

## 문서

- [`docs/스마트트래블_실행_및_사용방법.md`](docs/스마트트래블_실행_및_사용방법.md) — 전체 실행 순서와 대화·추천 사용 방법
- [`docs/smart_travle db 설정.txt`](docs/smart_travle%20db%20%EC%84%A4%EC%A0%95.txt) — DB 초기 설정
- [`ai-server/README.md`](ai-server/README.md) — AI 서버 상세 설정, 코스 RAG 동작 방식
- [`docs/auth-api.md`](docs/auth-api.md) / [`docs/auth-admin-api.md`](docs/auth-admin-api.md) — 인증/관리자 인증 API
- [`docs/human-course-api.md`](docs/human-course-api.md) — 휴먼 코스 API
- [`docs/toss-payment.md`](docs/toss-payment.md) — 결제 연동 및 테스트 방법
- [`docs/kakao-map-usage.md`](docs/kakao-map-usage.md) — 지도 컴포넌트 사용법
- [`smarttraveler/README_관리자.md`](smarttraveler/README_관리자.md) — 관리자 화면 구현 범위
- [`smarttraveler/README_브라우저_푸시.md`](smarttraveler/README_브라우저_푸시.md) — 브라우저 푸시 테스트 방법

## 문제 해결

실행 중 자주 발생하는 문제(서버 미실행, API 키 미설정, 포트 충돌 등)는 [`docs/스마트트래블_실행_및_사용방법.md`](docs/스마트트래블_실행_및_사용방법.md)의 "자주 발생하는 문제" 절을 참고하세요. 오류를 공유할 때는 API 키·DB 비밀번호·전체 인증 URL을 지우고 상태 코드와 오류 문구만 공유합니다.
