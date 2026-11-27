#!/usr/bin/env python3
"""Team video notice: Slack canvas and daily announcement, driven through Aside.

Data: schedule.json (days, media, notice lines, Slack IDs).
Browser: one `aside mcp` stdio session per run, so the canvas page and the
helpers in canvas.js stay loaded between steps. The OS clipboard is set from
here between steps, because only a real Ctrl+V converts Markdown and opens
Slack's "Paste as" -> "Card view" menu.

Commands:
  canvas-init  [--target self|team] [--create]   summary + every Day up to today
  canvas-add   --day N [--target self|team]      one Day block above the newest Day
  notice       --day N [--target self|team] [--pin] [--yes]
  show         --day N                           print the notice and canvas text

Posting or editing on the team target needs --yes. The agent passes it only
after the user approves the self-DM preview.
"""
import argparse
import datetime as dt
import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
WIN_TMP = Path("/mnt/c/Users/benjohnbill/AppData/Local/Temp")
WIN_TMP_W = r"C:\Users\benjohnbill\AppData\Local\Temp"
WEEKDAY = "월화수목금토일"


def load():
    return json.loads((HERE / "schedule.json").read_text(encoding="utf-8"))


def day_of(data, n):
    for d in data["days"]:
        if d["day"] == n:
            return d
    sys.exit(f"Day {n} is not in schedule.json")


def stamp(d):
    date = dt.date.fromisoformat(d["date"])
    return f"{date.month}/{date.day} {WEEKDAY[date.weekday()]}"


def youtube_id(url):
    if "youtube.com/watch?v=" in url:
        return url.split("v=", 1)[1].split("&", 1)[0]
    return None


# ---------- Markdown and Block Kit ----------

def marker(d, k):
    return f"CARDSLOT-{d['day']}-{k}"


def day_markdown(d):
    parts = [f"## Day {d['day']} : {d['scope']}", ""]
    for k, _ in enumerate(d["media"], 1):
        parts += [marker(d, k), ""]
    if d.get("notice"):
        parts.append("> " + d["notice"]["lines"][0])
    return "\n".join(parts).rstrip() + "\n"


def summary_markdown(data):
    rows = ["## 전체 일정", "", "| Day | 날짜 | 범위 | 영상 |", "| --- | --- | --- | --- |"]
    for d in data["days"]:
        links = ", ".join(f"[{m['label']}]({m['url']})" for m in d["media"])
        rows.append(f"| {d['day']} | {stamp(d)} | {d['scope']} | {links} |")
    return "\n".join(rows) + "\n"


def notice_message(d):
    n = d.get("notice")
    if not n:
        sys.exit(f"Day {d['day']} has no notice in schedule.json")
    title = f"[Day {d['day']} · {stamp(d)}] {n['headline']}"
    blocks = [{"type": "section", "text": {"type": "mrkdwn", "text": f"*{title}*"}}]
    by_label = {m["label"]: m for m in d["media"]}
    urls = []
    for label in n["media"]:
        m = by_label[label]
        urls.append(m["url"])
        vid = youtube_id(m["url"])
        if vid:
            blocks.append({
                "type": "video",
                "title": {"type": "plain_text", "text": m["title"][:200]},
                "title_url": m["url"],
                "video_url": f"https://www.youtube.com/embed/{vid}",
                "thumbnail_url": f"https://i.ytimg.com/vi/{vid}/hqdefault.jpg",
                "alt_text": m["label"],
            })
        else:
            blocks.append({"type": "section", "text": {"type": "mrkdwn", "text": f"<{m['url']}|{m['title']}>"}})
    quote = "\n".join(f"> {line}" if line else ">" for line in n["lines"])
    blocks.append({"type": "section", "text": {"type": "mrkdwn", "text": quote}})
    return {"text": f"{title} {' '.join(urls)}", "blocks": blocks}


# ---------- OS clipboard ----------

def set_clipboard(text):
    src = WIN_TMP / "team-notice-clip.txt"
    back = WIN_TMP / "team-notice-clip.check"
    src.write_text(text, encoding="utf-8")
    subprocess.run(
        ["powershell.exe", "-NoProfile", "-Command",
         f"Set-Clipboard -Value (Get-Content -Encoding UTF8 -Raw '{WIN_TMP_W}\\team-notice-clip.txt'); "
         f"(Get-Clipboard -Raw) | Out-File -Encoding utf8 '{WIN_TMP_W}\\team-notice-clip.check'"],
        check=True, capture_output=True)
    got = back.read_text(encoding="utf-8-sig").replace("\r\n", "\n").rstrip("\n")
    if got != text.replace("\r\n", "\n").rstrip("\n"):
        sys.exit("clipboard check failed: the clipboard does not hold the expected text")


# ---------- Aside MCP session ----------

class Aside:
    def __init__(self):
        self.p = subprocess.Popen(["aside", "mcp"], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                  stderr=subprocess.DEVNULL, text=True, encoding="utf-8")
        self.n = 0
        self._rpc("initialize", {"protocolVersion": "2025-06-18", "capabilities": {},
                                 "clientInfo": {"name": "team-notice", "version": "1"}})
        self._send({"jsonrpc": "2.0", "method": "notifications/initialized"})
        self.js((HERE / "canvas.js").read_text(encoding="utf-8"))

    def _send(self, msg):
        self.p.stdin.write(json.dumps(msg) + "\n")
        self.p.stdin.flush()

    def _rpc(self, method, params):
        self.n += 1
        self._send({"jsonrpc": "2.0", "id": self.n, "method": method, "params": params})
        while True:
            line = self.p.stdout.readline()
            if not line:
                sys.exit("aside mcp closed the connection")
            msg = json.loads(line)
            if msg.get("id") == self.n:
                if "error" in msg:
                    sys.exit(f"aside mcp error: {msg['error']}")
                return msg["result"]

    def js(self, code):
        res = self._rpc("tools/call", {"name": "repl", "arguments": {"title": "team-notice", "code": code}})
        out = "\n".join(c.get("text", "") for c in res.get("content", []) if c.get("type") == "text")
        if res.get("isError") or out.lstrip().startswith("Error:"):
            sys.exit(f"browser step failed:\n{out}")
        return out

    def result(self, code):
        """Run code that ends with console.log('RESULT ' + JSON.stringify(x)) and return x.
        Other lines (tab notices, system lines) are ignored."""
        out = self.js(code)
        for line in reversed(out.splitlines()):
            if line.startswith("RESULT "):
                return json.loads(line[len("RESULT "):])
        sys.exit(f"browser step printed no RESULT line:\n{out}")

    def close(self):
        try:
            self.js("for (const t of [...tabs]) await closeTab(t);")
        finally:
            self.p.terminate()


# ---------- Commands ----------

def target_channel(data, target, yes):
    s = data["slack"]
    if target == "team":
        if not yes:
            sys.exit("team target needs --yes (post only after the user approves the self-DM preview)")
        return s["team_channel"]
    return s["self_dm"]


def sections(a):
    return a.result("console.log('RESULT ' + JSON.stringify(await TN.sections()));")


def add_cards(a, d):
    for k, m in enumerate(d["media"], 1):
        set_clipboard(m["url"])
        a.js(f"await TN.cardAt({json.dumps(marker(d, k))}, {json.dumps(m['url'])}); console.log('ok');")


def check_summary(a):
    cols = [s["cols"] for s in sections(a) if s["cols"]]
    if cols[:1] != [4]:
        sys.exit(f"summary table has {cols[:1]} columns, expected 4 (Day, 날짜, 범위, 영상)")


def insert_day(a, d):
    secs = sections(a)
    head = f"Day {d['day']} :"
    if any(s["level"] == "2" and s["text"].startswith(head) for s in secs):
        print(f"Day {d['day']}: already in the canvas, skipped")
        return
    newest = next((s["i"] for s in secs if s["level"] == "2" and s["text"].startswith("Day ")), None)
    if newest is None:
        sys.exit("no Day heading in the canvas; canvas-init writes the first Days")
    a.js(f"await TN.lineAbove({newest}); console.log('ok');")
    set_clipboard(day_markdown(d))
    a.js("await TN.paste(); console.log('ok');")
    add_cards(a, d)
    print(f"Day {d['day']}: added with {len(d['media'])} card(s)")


def cmd_canvas(args, data):
    s = data["slack"]
    channel = target_channel(data, args.target, args.yes)
    a = Aside()
    try:
        state = a.result(f"console.log('RESULT ' + JSON.stringify(await TN.open({json.dumps(s['team_id'])}, {json.dumps(channel)})));")
        if args.cmd == "canvas-init":
            if state == "exists":
                sys.exit("this channel already has a canvas; use canvas-add")
            if not args.create:
                sys.exit("no canvas yet; rerun with --create")
            a.js(f"await TN.createBlank(); await TN.typeTitle({json.dumps(data['title'])}); console.log('ok');")
            today = dt.date.today()
            shown = [d for d in data["days"] if dt.date.fromisoformat(d["date"]) <= today]
            set_clipboard(summary_markdown(data) + "\n" + "\n".join(day_markdown(d) for d in reversed(shown)))
            a.js("await TN.paste(); console.log('ok');")
            check_summary(a)
            for d in shown:
                add_cards(a, d)
            a.js("await TN.fold('전체 일정'); console.log('ok');")
            print(f"summary: folded; Days: {[d['day'] for d in shown]}")
        else:
            if state != "exists":
                sys.exit("this channel has no canvas; run canvas-init first")
            a.js("await TN.showCanvas(); console.log('ok');")
            insert_day(a, day_of(data, args.day))
    finally:
        a.close()


def cmd_notice(args, data):
    s = data["slack"]
    channel = target_channel(data, args.target, args.yes)
    msg = notice_message(day_of(data, args.day))
    code = f"""
const c = await slack.getClient({json.dumps(s['team_id'])});
const r = await c.chat.postMessage({{ channel: {json.dumps(channel)}, ...{json.dumps(msg, ensure_ascii=False)} }});
let pinned = false;
if ({'true' if args.pin else 'false'}) {{
  await c.pins.add({{ channel: {json.dumps(channel)}, timestamp: r.ts }});
  const l = await c.pins.list({{ channel: {json.dumps(channel)} }});
  pinned = l.items.some(i => i.message?.ts === r.ts);
}}
const h = await c.conversations.history({{ channel: {json.dumps(channel)}, latest: r.ts, inclusive: true, limit: 1 }});
console.log('RESULT ' + JSON.stringify({{ ts: r.ts, blocks: h.messages[0].blocks.map(b => b.type), pinned }}));
"""
    a = Aside()
    try:
        res = a.result(code)
    finally:
        a.p.terminate()
    want = [b["type"] for b in msg["blocks"]]
    if res["blocks"] != want:
        sys.exit(f"posted, but blocks read back as {res['blocks']}, expected {want}")
    if args.pin and not res["pinned"]:
        sys.exit("posted, but the pin is not in pins.list")
    print(f"posted ts={res['ts']} blocks={res['blocks']} pinned={res['pinned']}")


def cmd_show(args, data):
    d = day_of(data, args.day)
    print("== canvas block ==")
    print(day_markdown(d))
    if d.get("notice"):
        print("== notice ==")
        print(json.dumps(notice_message(d), ensure_ascii=False, indent=1))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("canvas-init", "canvas-add", "notice", "show"):
        p = sub.add_parser(name)
        if name != "canvas-init":
            p.add_argument("--day", type=int, required=True)
        if name != "show":
            p.add_argument("--target", choices=["self", "team"], default="self")
            p.add_argument("--yes", action="store_true")
        if name == "canvas-init":
            p.add_argument("--create", action="store_true")
        if name == "notice":
            p.add_argument("--pin", action="store_true")
    args = ap.parse_args()
    data = load()
    {"canvas-init": cmd_canvas, "canvas-add": cmd_canvas, "notice": cmd_notice, "show": cmd_show}[args.cmd](args, data)


if __name__ == "__main__":
    main()
