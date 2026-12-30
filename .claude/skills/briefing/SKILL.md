---
name: briefing
description: 사용자가 "/Briefing"(또는 /briefing, "Briefing", "데일리 브리핑 해줘")이라고 입력하면 실행. 오늘·내일 일정(구글·노션 캘린더), 일정 맞춤 날씨(OpenWeather), 최근 24시간 중요 메일(네이버·구글)을 조회해 daily_briefing.md 양식으로 채팅 브리핑한다. 조회·요약만 자동이고, 노션 기록·일정 등록·메일 발송은 승인 후에만 한다.
---

# /Briefing — 데일리 브리핑

> 기준 문서: `ai_agent/workspace/01_Daily_Briefing/Skill/daily_briefing.md` (출력 양식·순서·규칙의 단일 기준)
> 함께 따를 지침 (같은 Skill 폴더): `Calendar_Manager.md`, `weather_check.md`, `email_write.md`, `skill_email.md`
> 상위 기준: `ai_agent/README.md`, `ai_agent/system/ai_style.md`, `ai_agent/system/about_me.md` — 충돌하면 상위 기준을 따른다.

## 실행 순서
1. **지침 읽기:** 위 Skill 폴더의 `.md` 파일을 모두 먼저 읽는다. (새로 추가된 `.md`도 포함)
2. **시각 확정:** 현재 날짜·요일·시각을 KST(`Asia/Seoul`)로 정하고, 오전·오후·저녁 실행 시간대를 판단한다. 월요일이면 주간 요약을 추가한다.
3. **조회 (모두 읽기 전용):**
   - 일정: 구글 캘린더 2개 계정을 동등하게 조회(1번 `config/calender.env`·`client.json`·`google_calendar_token.json`, 2번 `config/calender01.env`·`client01.json`·`google_calendar_token01.json`)하고, 두 계정 모두 보조 캘린더 이름(8종)을 카테고리로 쓴다. 기본 캘린더에 남은 일정만 colorId·말머리로 보조 분류한다. 노션 캘린더(`config/calender.env`의 NOTION_*). 오늘·내일, 3일 내 마감·무료취소, 월요일이면 이번 주.
   - 날씨: OpenWeather(`config/weather.env`) — 현재 날씨, 3시간 예보, 대기질. 장소가 없거나 `[확인 필요]`이면 서울 기준 `장소 미확정`.
   - 메일: 네이버·구글 계정(`config/email.env`) IMAP 읽기 전용(BODY.PEEK). 최근 24시간·미확인 메일 우선. 공통 함수는 `.claude/skills/email-summary-daily/scripts/mail_common.py`를 재사용할 수 있다.
4. **브리핑 작성:** `daily_briefing.md`의 채팅 브리핑 순서·표기(업무 → 개인, 상태 태그, 표 없이 글·목록)대로 보고한다.
5. **승인 대기 정리:** 일정 등록, 회신 초안, 노션 기록 등 다음 단계는 마지막 `확인·승인 필요`에 제안만 하고 실행하지 않는다.

## 노션 기록 (요청·승인 시에만)
- 대상 DB: `config/briefing.env`의 데일리 브리핑 DB.
- DB 열은 `제목 `(이름 끝 공백 포함)·`날짜`·`요약내용` 3개만 채운다. **열을 새로 만들지 않는다.**
- 나머지 8개 항목은 본문 맨 위 `기본 정보` 목록에 적고, 날씨는 넣지 않는다. 세부는 `daily_briefing.md` `<notion_logging_rules>`를 따른다.

## 파일 저장 (요청 시에만)
- `ai_agent/workspace/01_Daily_Briefing/YYYY-MM-DD_briefing.md`로 저장한다. 같은 이름의 파일이 있으면 덮어쓰지 않고 `_HHMM` 등을 붙여 새 파일로 만든다.

## 보안·금지
- `.env`·토큰·DB ID·이메일 주소·좌표·상세 주소 등 값은 화면·노션·파일에 절대 출력하지 않는다.
- 일부 조회가 실패해도 브리핑은 계속하고, 실패 항목만 `[조회 실패]`와 원인 요약으로 표시한다. 과거 데이터나 추측으로 대신하지 않는다.
- 임시 스크립트는 세션 scratchpad에만 만들고, 프로젝트 폴더에는 만들지 않는다.
