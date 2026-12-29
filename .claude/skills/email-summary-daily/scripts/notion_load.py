"""요약 JSON을 노션 '메일 요약' DB에 적재한다. 중복(제목+분 단위 날짜)은 건너뛰고, 오류가 나면 즉시 중단한다.
사용: python3 -I notion_load.py <email.env> <rows.json>
rows.json: [{"date":"YYYY-MM-DDTHH:MM","prefix":"긴급","title":"…","sender":"…","company":"…","summary":"[P1 긴급·네이버] …"}, …]"""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mail_common import Notion, load_env, norm

env = load_env(sys.argv[1]); rows = json.load(open(sys.argv[2], encoding="utf-8"))
for r in rows:
    r["title"] = norm(r["title"])
n = Notion(env)
try:
    before = n.existing_keys()
except Exception as e:
    print("중단:", e); sys.exit(1)

def rt(s):
    return [{"text": {"content": (s or "-")[:2000]}}]

ok = skip = 0
for r in rows:
    if (r["title"], r["date"]) in before:
        skip += 1; continue
    body = {"parent": {"database_id": n.db}, "properties": {
        "말머리": {"select": {"name": (r.get("prefix") or "-").replace(",", " ")[:100]}},
        "제목": {"title": rt(r["title"])},
        "발신자": {"rich_text": rt(r["sender"])},
        "회사명": {"rich_text": rt(r.get("company"))},
        "날짜": {"date": {"start": r["date"] + ":00+09:00"}},
        "내용 요약": {"rich_text": rt(r["summary"])}}}
    s, d = n.call("POST", "/pages", body)
    if s != 200:
        print(f"중단: {r['date']} {r['title'][:30]} → HTTP {s} {d.get('code')} {d.get('message', '')[:150]}")
        print(f"지금까지 새로 기록 {ok}건, 건너뜀 {skip}건"); sys.exit(1)
    ok += 1

after = n.existing_keys()
missing = [r["title"][:40] for r in rows if (r["title"], r["date"]) not in after]
print(f"완료: 새로 기록 {ok}건, 이미 있어 건너뜀 {skip}건, 요청 {len(rows)}건")
print("검증:", "모두 노션에 있음" if not missing else f"누락 {len(missing)}건 {missing}")
