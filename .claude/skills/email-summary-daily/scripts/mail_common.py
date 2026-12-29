"""딱지 메일·노션 공통 함수. 자격 증명은 절대 출력하지 않는다."""
import email, imaplib, json, re, urllib.error, urllib.request
from email.header import decode_header, make_header
from html import unescape


def load_env(path):
    env = {}
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            v = v.strip()
            if len(v) >= 2 and v[0] == v[-1] and v[0] in "\"'":
                v = v[1:-1]
            env[k.strip()] = v
    return env


def accounts(env):
    out = [("네이버", env.get("NAVER_EMAIL"), env.get("NAVER_PASSWORD", ""), env.get("NAVER_IMAP_SERVER", "imap.naver.com"))]
    for n in ("1", "2"):
        pw = re.sub(r"[\s “”\"']", "", env.get(f"GOOGLE_PASSWORD_{n}", ""))  # 메모리에서만 정리
        out.append((f"구글{n}", env.get(f"GOOGLE_EMAIL_{n}"), pw, env.get("GOOGLE_IMAP_SERVER", "imap.gmail.com")))
    return out


def dec(value):
    if not value:
        return ""
    try:
        return str(make_header(decode_header(value)))
    except Exception:
        return value


def html_to_text(html):
    html = re.sub(r"(?is)<(script|style).*?</\1>", " ", html)
    html = re.sub(r"(?i)<br\s*/?>|</p>|</div>|</tr>", "\n", html)
    return unescape(re.sub(r"<[^>]+>", " ", html))


def body_and_attachments(msg):
    plain, html, atts = [], [], []
    for part in msg.walk():
        if part.is_multipart():
            continue
        disp = (part.get("Content-Disposition") or "").lower()
        fname = part.get_filename()
        if fname or "attachment" in disp:
            atts.append(dec(fname) or "(이름 없음)")
            continue
        ctype = part.get_content_type()
        if ctype not in ("text/plain", "text/html"):
            continue
        payload = part.get_payload(decode=True) or b""
        try:
            txt = payload.decode(part.get_content_charset() or "utf-8", errors="replace")
        except LookupError:
            txt = payload.decode("utf-8", errors="replace")
        (plain if ctype == "text/plain" else html).append(txt)
    text = "\n".join(plain) if plain else html_to_text("\n".join(html))
    text = re.sub(r"https?://\S+", "[링크]", text)
    text = re.sub(r"[͏­​-‏﻿⁠]+", "", text)
    return re.sub(r"\s{2,}", " ", text).strip(), atts


def norm(title):
    """비교용: 연속 공백을 한 칸으로."""
    return re.sub(r"\s+", " ", title or "").strip()


def prefix_of(title):
    """제목 맨 앞 [ ] 안의 글자. '공지]'처럼 여는 괄호가 빠진 경우도 인정. 없으면 '-'."""
    m = re.match(r"\s*\[([^\]]+)\]", title) or re.match(r"\s*([^\s\[\]()]{1,10})\]", title)
    return m.group(1).strip() if m else "-"


class Notion:
    def __init__(self, env):
        self.db = env["NOTION_DATABASE_ID"]
        self.h = {"Authorization": f"Bearer {env['NOTION_TOKEN']}", "Notion-Version": "2022-06-28",
                  "Content-Type": "application/json"}

    def call(self, method, path, body=None):
        req = urllib.request.Request("https://api.notion.com/v1" + path, method=method, headers=self.h,
                                     data=json.dumps(body).encode() if body is not None else None)
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                return r.status, json.load(r)
        except urllib.error.HTTPError as e:
            return e.code, json.loads(e.read() or b"{}")

    def existing_keys(self):
        """전체 행을 페이지 단위로 조회해 (제목, 'YYYY-MM-DDTHH:MM') 집합을 만든다.
        노션 날짜 필터는 UTC 기준이라 쓰지 않는다."""
        keys, cur = set(), None
        while True:
            body = {"page_size": 100, **({"start_cursor": cur} if cur else {})}
            s, q = self.call("POST", f"/databases/{self.db}/query", body)
            if s != 200:
                raise RuntimeError(f"노션 조회 실패 HTTP {s} {q.get('code')}")
            for r in q["results"]:
                p = r["properties"]
                t = norm("".join(i["plain_text"] for i in p["제목"]["title"]))
                d = (p["날짜"]["date"] or {}).get("start") or ""
                keys.add((t, d[:16]))
            if not q.get("has_more"):
                return keys
            cur = q["next_cursor"]
