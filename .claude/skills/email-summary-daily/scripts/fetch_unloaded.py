"""최근 N시간(기본 72) 동안 받은 메일 중 노션에 아직 없는 메일만 JSON으로 저장한다.
사용: python3 -I fetch_unloaded.py <email.env> <출력.json> [시간=72]
읽기 전용(readonly, BODY.PEEK) — 읽음 표시를 바꾸지 않는다. 자격 증명은 출력하지 않는다."""
import email, imaplib, json, os, sys
from datetime import datetime, timedelta
from email.utils import parsedate_to_datetime
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mail_common import Notion, accounts, body_and_attachments, dec, load_env, norm, prefix_of

env_path, out_path = sys.argv[1], sys.argv[2]
hours = int(sys.argv[3]) if len(sys.argv) > 3 else 72
env = load_env(env_path)
now = datetime.now().astimezone()                 # 명령어 입력 시점
start = now - timedelta(hours=hours)
print(f"기간: {start:%Y-%m-%d %H:%M} ~ {now:%Y-%m-%d %H:%M} (KST)")

try:
    loaded = Notion(env).existing_keys()
except Exception as e:
    print("중단:", e); sys.exit(1)
print(f"노션 기존 행: {len(loaded)}개")

mails, problems = [], []
for name, user, pw, server in accounts(env):
    if not user or not pw:
        problems.append(f"{name}: 계정 정보 없음"); continue
    try:
        conn = imaplib.IMAP4_SSL(server, 993); conn.login(user, pw)
    except Exception as e:
        problems.append(f"{name}: 로그인 실패 ({type(e).__name__})"); continue
    try:
        conn.select("INBOX", readonly=True)
        typ, data = conn.search(None, "SINCE", start.strftime("%d-%b-%Y"))
        ids = data[0].split() if typ == "OK" else []
        got = skip = 0
        for mid in ids:
            typ, md = conn.fetch(mid, "(BODY.PEEK[] FLAGS)")
            raw = next(p[1] for p in md if isinstance(p, tuple))
            msg = email.message_from_bytes(raw)
            try:
                when = parsedate_to_datetime(msg["Date"]).astimezone()
            except Exception:
                problems.append(f"{name}: 날짜를 읽을 수 없는 메일 1통 (제목: {dec(msg['Subject'])[:40]})"); continue
            if not (start <= when <= now):
                continue
            title = norm(dec(msg["Subject"]))
            text, atts = body_and_attachments(msg)
            if not title:
                title = norm("(제목 없음) " + (text[:40] if text else ""))
            key = when.strftime("%Y-%m-%dT%H:%M")
            # 제목 없는 메일은 '(제목 없음)'으로 시작하는 같은 시각 행이 있으면 이미 적재된 것으로 본다
            if (title, key) in loaded or (title.startswith("(제목 없음)") and
                                          any(t.startswith("(제목 없음)") and d == key for t, d in loaded)):
                skip += 1; continue
            bulk = bool(msg.get("List-Unsubscribe")) or "광고" in title[:6]
            limit = 400 if bulk else 1800
            mails.append({"account": name, "date": when.strftime("%Y-%m-%dT%H:%M"), "title": title,
                          "sender": dec(msg["From"]).strip(), "prefix": prefix_of(title),
                          "read": "Seen" in str(md[0][0]), "bulk": bulk, "attachments": atts,
                          "body": text[:limit]})
            got += 1
        print(f"{name}: 기간 내 새 메일 {got}통, 이미 노션에 있음 {skip}통")
    finally:
        conn.logout()

mails.sort(key=lambda m: m["date"])
with open(out_path, "w", encoding="utf-8") as f:
    json.dump({"start": start.isoformat(), "end": now.isoformat(), "mails": mails}, f, ensure_ascii=False, indent=1)
print(f"적재 대상 {len(mails)}통 → {out_path}")
if mails:
    print(f"정리 안 된 첫 메일: {mails[0]['date']} | {mails[0]['title'][:50]}")
for p in problems:
    print("문제:", p)
