---
name: email-summary-daily
description: 사용자가 "email/summary/daily"라고 입력하면(또는 /email-summary-daily) 실행. 최근 3일간 받은 네이버·구글 메일 중 노션 '메일 요약' DB에 아직 정리되지 않은 첫 메일부터 명령어 입력 시점까지 모두 요약해 노션에 적재하고 보고한다.
---

# email/summary/daily — 최근 3일 미정리 메일 → 노션 적재 → 보고

> 상위 기준: `ai_agent/workspace/01_Daily_Briefing/Skill/skill_email.md` (특히 3장 분류, 5장 노션 적재 규칙)과 `ai_agent/README.md`, `ai_agent/system/ai_style.md`.
> 자격 증명 파일: `ai_agent/config/email.env` — 값은 절대 출력·기록하지 않는다.

## 기간
- **시작:** 최근 3일(72시간) 안에서 노션에 아직 없는 가장 첫 메일
- **끝:** 사용자가 명령어를 입력한 시점 (스크립트 실행 시각)
- 이미 노션에 있는 메일(`제목 + 날짜(분)`이 같은 행)은 건너뛴다.

## 실행 순서
1. **수집 (읽기 전용):** 세션 스크래치패드에 결과 파일을 만든다.
   ```
   python3 -I .claude/skills/email-summary-daily/scripts/fetch_unloaded.py ai_agent/config/email.env <스크래치패드>/unloaded.json
   ```
   - 로그인 실패·노션 조회 실패 등 `문제:`/`중단:` 줄이 나오면 **적재하지 말고 사용자에게 먼저 보고**한다.
   - 적재 대상이 0통이면 그렇게 보고하고 끝낸다.
2. **분류·요약:** `unloaded.json`을 읽고 메일마다 아래 값을 만든다 (`skill_email.md` 3장·5장 기준).
   - `prefix`: 스크립트가 넣은 말머리 그대로 (없으면 `-`)
   - `company`: 업무 메일은 본문 서명·인사말 회사(제목과 본문이 다르면 본문 기준), 광고·알림은 발신 서비스·회사명, 모르면 `-`
   - `summary`: `[P1 긴급·네이버] …` 형식 1줄. 인증 코드·비밀번호·카드·전화번호 등 민감 정보는 넣지 않는다.
   - `date`, `title`, `sender`는 수집값 그대로.
   - 결과를 `<스크래치패드>/rows.json`으로 저장한다.
3. **노션 적재:**
   ```
   python3 -I .claude/skills/email-summary-daily/scripts/notion_load.py ai_agent/config/email.env <스크래치패드>/rows.json
   ```
   - 오류가 나면 즉시 중단된다. 그 상태를 사용자에게 보고하고 지시를 기다린다.
   - 기존 행은 수정·삭제하지 않는다.
4. **보고:** `ai_style.md` 3-1 형식(5줄 요약 + 항목별 표). 포함 항목:
   - 기간(첫 미정리 메일 시각 ~ 명령어 시각), 계정별 새 메일 수, 노션 새로 기록·건너뜀 건수, 검증 결과
   - `날짜 | 말머리 | 중요도 | 제목 | 회사명 | 1줄 내용` 목록
   - P1 메일은 처리 필요 사항을 짚고, 답장 초안은 사용자가 원할 때 작성
   - 보고서를 `ai_agent/workspace/01_Daily_Briefing/email_summary/YYYY-MM-DD_HHMM_email_briefing.md`로 저장 (같은 이름 파일이 있으면 덮어쓰지 않고 이름을 바꾼다)

## 금지
- 메일 발송·삭제·읽음 상태 변경 금지 (읽기 전용 접속만)
- email.env 값 출력 금지
- 3일보다 앞선 메일은 대상이 아니다. 3일 넘게 실행하지 않았다면 그 공백을 보고에 알린다.
