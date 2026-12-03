#!/usr/bin/env python3
"""Build one LLM daily page from its template and his Logseq notes.

    python3 render.py PAGE           render from snapshots/PAGE.json
    python3 render.py PAGE --fetch   read the Logseq journal first, then render

PAGE is the date (YYYY-MM-DD), or YYYY-MM-DD-dayN for a second Day on the same date;
the journal page is always the one of the date.
Inputs per page:
    pages/PAGE.html      page template with /*STYLE*/ and <!--SUMMARY-->
    fixes/PAGE.json      optional source page, spelling, corrections, evidence links, image alt text, block selection
    snapshots/PAGE.json  the selected Logseq blocks (written by --fetch)
Output: ../PAGE.html. Rules and steps: ../README.md.
"""
import base64
import hashlib
import html
import json
import re
import subprocess
import sys
import time
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[5] / "benjohnbill.github.io/tools"))
from code_window import code_window  # noqa: E402

HERE = Path(__file__).resolve().parent
GRAPH = "main-trial"
LOGSEQ_ASSETS = Path("/mnt/c/Users/benjohnbill/logseq/graphs/main-trial/assets")
KEEP = ("db/id", "block/title", "logseq.property/heading", "logseq.property/order-list-type",
        "logseq.property.asset/checksum", "logseq.property.code/lang")
# KaTeX turns TeX into MathML at build time, so the page needs no client-side library.
KATEX = 'import katex from "katex@0.16.22"; const a = JSON.parse(await Bun.stdin.text()); ' \
        'console.log(JSON.stringify(a.map(([s, d]) => katex.renderToString(s, ' \
        '{output: "mathml", displayMode: d, throwOnError: true}))))'
MATH = {}
INLINE_MATH = re.compile(r"(`[^`]+`)|\$([^$\n]+?)\$")


def tex(items):
    """Render (tex, display) pairs into MATH with one Bun call."""
    todo = sorted({i for i in items if i not in MATH})
    if not todo:
        return
    out = subprocess.run(["bun", "-e", KATEX], input=json.dumps(todo), capture_output=True,
                         text=True, cwd="/tmp")
    if out.returncode:
        sys.exit(f"KaTeX failed: {out.stderr[:400]}")
    MATH.update(zip(todo, json.loads(out.stdout)))


def math_of(blocks, display_ids=()):
    """Every TeX string in the blocks: a #Math block, a block named in fixes `math`, or $...$."""
    for b in walk(blocks):
        t = b.get("block/title", "").strip()
        if b.get("math") or str(b.get("db/id")) in display_ids:
            yield (t.strip("*").strip(), True)
        elif not b.get("logseq.property.code/lang"):
            yield from ((m.group(2), False) for m in INLINE_MATH.finditer(t) if m.group(2))


def walk(blocks):
    for b in blocks:
        yield b
        yield from walk(b.get("block/children", []))


def journal_title(d):
    suffix = "th" if 11 <= d.day <= 13 else {1: "st", 2: "nd", 3: "rd"}.get(d.day % 10, "th")
    return f"{d:%b} {d.day}{suffix}, {d.year}"


def logseq_page(title):
    # The app renames its state file during a read; a second read succeeds (logseq skill).
    for _ in range(6):
        out = subprocess.run(["logseq", "show", "--graph", GRAPH, "--page", title, "-o", "json"],
                             capture_output=True, text=True).stdout
        if "EPERM" not in out:
            data = json.loads(out)
            if data.get("status") != "ok":
                sys.exit(f"logseq show failed for {title!r}: {out[:300]}")
            return data["data"]["root"].get("block/children", [])
        time.sleep(1)
    sys.exit(f"logseq show kept failing with EPERM for {title!r}")


def slim(b):
    s = {k: b[k] for k in KEEP if k in b}
    if "logseq.property/order-list-type" in s:
        s["logseq.property/order-list-type"] = True
    if any(t.get("block/title") == "Math" for t in b.get("block/tags", [])):
        s["math"] = True
    kids = [slim(c) for c in b.get("block/children", [])]
    if kids:
        s["block/children"] = kids
    return s


def select(blocks, rule):
    """Default: the first h1 block `Day N - ...` ({"day": N}: that Day's), its children,
    then its siblings up to the next h1."""
    if rule and "children_of" in rule:  # the children of each block, a gap between groups
        out = []
        for i in rule["children_of"]:
            if out:
                out.append({})
            out += next(b for b in walk(blocks) if b.get("db/id") == i).get("block/children", [])
        return out
    head = rf"Day {rule['day']}\b" if rule else r"Day \d+\b"
    for n, b in enumerate(blocks):
        if b.get("logseq.property/heading") == 1 and re.match(head, b.get("block/title", "")):
            out = list(b.get("block/children", []))
            for s in blocks[n + 1:]:
                if s.get("logseq.property/heading") == 1:
                    break
                out.append(s)
            return out
    return []


def asset_path(checksum):
    return HERE / "assets" / f"{checksum[:16]}.webp"


def fetch_assets(blocks):
    for b in walk(blocks):
        c = b.get("logseq.property.asset/checksum")
        if not c or asset_path(c).exists():
            continue
        src = next((p for p in LOGSEQ_ASSETS.iterdir()
                    if hashlib.sha256(p.read_bytes()).hexdigest() == c), None)
        if src is None:
            sys.exit(f"no Logseq asset with checksum {c}")
        subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", str(src),
                        "-c:v", "libwebp", "-quality", "82", str(asset_path(c))], check=True)


def inline(s, agent_strike=False):
    maths = []

    def keep_math(m):
        if m.group(1):  # a code span: its $ stays text
            return m.group(1)
        maths.append(MATH[(m.group(2), False)])
        return f"\x06{len(maths) - 1}\x07"

    s = html.escape(INLINE_MATH.sub(keep_math, s))
    codes = []

    def keep(m):
        codes.append(m.group(1))
        return f"\x04{len(codes) - 1}\x05"

    s = re.sub(r"`([^`]+)`", keep, s)
    # Logseq emits plain <ins> pairs for underline. Code spans stay protected.
    s = re.sub(r"&lt;ins&gt;(.+?)&lt;/ins&gt;", r"<ins>\1</ins>", s)
    # Plain <del> and <mark> pairs: a correction written inside a block he underlined.
    s = re.sub(r"&lt;del&gt;(.+?)&lt;/del&gt;", r'<del class="fix">\1</del>', s)
    s = re.sub(r"&lt;mark&gt;(.+?)&lt;/mark&gt;", r'<ins class="fix">\1</ins>', s)
    s = re.sub(r"\[([^\]]+)\]\(\{\{video ([^\s<>\x04\x05]+)\}\}\)", r'<a href="\2">\1</a>', s)
    s = re.sub(r"\[([^\]]+)\]\((https?://[^\s<>)\x04\x05]+)\)", r'<a href="\2">\1</a>', s)
    s = re.sub(r"\*\*\*(.+?)\*\*\*", r"<strong><em>\1</em></strong>", s)
    s = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", s)
    s = re.sub(r"(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])", r"<em>\1</em>", s)
    # ~~old~~ is his own strike (gray), unless the page records corrections written into his blocks.
    s = re.sub(r"~~(.+?)~~", r'<del class="fix">\1</del>' if agent_strike else r'<s class="own">\1</s>', s)
    s = re.sub(r"==(.+?)==", r'<ins class="fix">\1</ins>', s)
    s = re.sub(r"\x04(\d+)\x05", lambda m: f"<code>{codes[int(m.group(1))]}</code>", s)
    s = re.sub(r"\x06(\d+)\x07", lambda m: maths[int(m.group(1))], s)
    return (s.replace("\x01", '<del class="fix">')
             .replace("\x02", '</del> <ins class="fix">')
             .replace("\x03", "</ins>"))


def table(t, agent_strike=False):
    rows = [r for r in t.splitlines() if r.strip() and not re.fullmatch(r"\|[-| :]+\|", r.strip())]
    cells = [[c.strip() for c in r.strip().strip("|").split("|")] for r in rows]
    # page-check needs a visible cue right before a block that scrolls sideways (phones only).
    out = ['<p class="hint" data-scroll-hint>표를 옆으로 밀어 보세요</p>', '<div class="scroll"><table>',
           "<tr>" + "".join(f"<th>{inline(c, agent_strike)}</th>" for c in cells[0]) + "</tr>"]
    out += ["<tr>" + "".join(f"<td>{inline(c, agent_strike)}</td>" for c in r) + "</tr>"
            for r in cells[1:]]
    return "\n".join(out + ["</table></div>"])


class Renderer:
    def __init__(self, fixes):
        self.spell = fixes.get("spell", {})
        self.fix = fixes.get("fix", {})
        self.evidence = fixes.get("evidence", {})
        self.alt = fixes.get("alt", {})
        self.math = set(fixes.get("math", []))
        self.agent_strike = fixes.get("agent_strike", False)
        self.used = set()


    def text_of(self, b):
        t = b.get("block/title", "").strip()
        for a, z in self.spell.items():
            t = t.replace(a, z)
        key = str(b["db/id"])
        for old, new in self.fix.get(key, []):
            if old not in t:
                sys.exit(f"fix for block {key} no longer matches: {old!r}")
            t = t.replace(old, f"\x01{old}\x02{new}\x03", 1)
        self.used.add(("fix", key))
        return t

    def items(self, children, ind):
        out, gap = [], False
        for b in children:
            t, kids = b.get("block/title", "").strip(), b.get("block/children", [])
            if not t and not kids:
                gap = True
                continue
            cls = ["gap"] if gap else []
            if b.get("logseq.property/order-list-type"):
                cls.append("num")
            key = str(b.get("db/id"))
            if b.get("logseq.property.asset/checksum"):
                if key not in self.alt:
                    sys.exit(f"image block {key} needs alt text in fixes")
                self.used.add(("alt", key))
                data = base64.b64encode(asset_path(b["logseq.property.asset/checksum"]).read_bytes())
                body = f'<img src="data:image/webp;base64,{data.decode()}" alt="{html.escape(self.alt[key])}">'
                cls.append("pic")
            elif not t or re.fullmatch(r"#+", t):  # an empty block, or an empty heading
                body = ""
                cls.append("blank")
            elif t == "---":
                body = "<hr>"
                cls.append("rule")
            elif b.get("math") or key in self.math:
                self.used.add(("math", key))
                body = MATH[(t.strip("*").strip(), True)]
                cls.append("eq")
            elif language := b.get("logseq.property.code/lang"):
                body = code_window(b["block/title"].strip("\n"), language, language)
                cls.append("src")
            elif t.startswith("|"):
                body = table(t, self.agent_strike)
                cls.append("tbl")
            elif "\n" in t:  # his hand-aligned lines: one line each, the alignment indent dropped
                first, *rest = inline(self.text_of(b), self.agent_strike).split("\n")
                body = first + "".join(f'<span class="cont">{line.strip()}</span>' for line in rest)
            else:
                body = inline(self.text_of(b), self.agent_strike)
                h = b.get("logseq.property/heading")
                if h:  # Logseq h1 is the page h1, so each level moves one down
                    body = f"<h{min(h + 1, 6)}>{body}</h{min(h + 1, 6)}>"
            if key in self.evidence:
                self.used.add(("evidence", key))
                body += f' <a class="ev" href="{self.evidence[key]}">Evidence →</a>'
            c = f' class="{" ".join(cls)}"' if cls else ""
            if kids:
                out.append(f"{ind}<li{c}>{body}\n{ind}  <ul>\n"
                           + self.items(kids, ind + "  ") + f"{ind}  </ul></li>\n")
            else:
                out.append(f"{ind}<li{c}>{body}</li>\n")
            gap = False
        return "".join(out)

    def check_unused(self):
        for kind, table_ in (("fix", self.fix), ("evidence", self.evidence), ("alt", self.alt),
                             ("math", self.math)):
            stale = [k for k in table_ if (kind, k) not in self.used]
            if stale:
                sys.exit(f"{kind} entries for blocks not on the page: {stale}")


def main():
    day = sys.argv[1]
    fixes_path = HERE / "fixes" / f"{day}.json"
    fixes = json.loads(fixes_path.read_text()) if fixes_path.exists() else {}
    snap = HERE / "snapshots" / f"{day}.json"
    if "--fetch" in sys.argv:
        if source_page := fixes.get("source_page"):
            source = logseq_page(source_page)
        else:
            title = journal_title(date.fromisoformat(day[:10]))
            source = select(logseq_page(title), fixes.get("select"))
        blocks = [slim(b) for b in source]
        fetch_assets(blocks)
        snap.write_text(json.dumps(blocks, ensure_ascii=False, indent=1) + "\n")
    blocks = json.loads(snap.read_text())
    tex(math_of(blocks, set(fixes.get("math", []))))

    r = Renderer(fixes)
    summary = ""
    if blocks:
        heading = fixes.get("heading", "2. Summary")
        summary = f'<h2>{heading}</h2>\n<ul class="tree">\n' + r.items(blocks, "") + "</ul>"
        r.check_unused()
    else:
        print(f"{day}: no Day block in the journal, section 2 is omitted")

    tpl = (HERE / "pages" / f"{day}.html").read_text()
    if tpl.count("/*STYLE*/") != 1 or tpl.count("<!--SUMMARY-->") != 1:
        sys.exit("template needs one /*STYLE*/ and one <!--SUMMARY-->")
    style = (HERE / "style.css").read_text().rstrip("\n")
    # `out`: a page outside llm-daily (a note that is not a Day), relative to llm-daily/.
    out = (HERE.parent / fixes.get("out", f"{day}.html")).resolve()
    out.write_text(tpl.replace("/*STYLE*/", style).replace("<!--SUMMARY-->", summary))
    print(f"wrote {out.name}: {len(blocks)} top blocks")


if __name__ == "__main__":
    main()
