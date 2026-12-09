#!/usr/bin/env python3
"""Stop hook: block a week14-15 reply that uses an _Avoid_ word of the LLM glossary.

Rule: the site glossary (benjohnbill.github.io/GLOSSARY.md, section "LLM (week14-15)")
is the one source of terms for this work (week14-15/AGENTS.md, "Glossary"). Each entry's
_Avoid_ line lists the words that must not stand in for the term. Retro 2026-12-09: the
agent coined words ("흔들림", "외우기") that the glossary now lists as _Avoid_.

Checked: Hangul words on _Avoid_ lines without a qualifier. A word with "(for ...)",
"(alone)", or another parenthesis depends on context and is skipped, and so is an
English-only word, which would hit code. A match needs a non-Hangul character before the
word and, after it, either a non-Hangul character or a Korean particle ("흔들림이" matches,
"키우기" does not match "키"). Text in code fences, inline code, block quotes, and double
quotes is skipped: quoting his own words is allowed.

Input: the Stop hook JSON on stdin. Acts only when cwd is under week14-15.
Self-test: check-glossary-avoid.py --test
"""

import importlib.util
import json
import os
import re
import sys

ROOT = os.path.expanduser("~/dev/learning/krafton-jungle")
WEEK = os.path.join(ROOT, "week14-15")
GLOSSARY = os.path.join(ROOT, "benjohnbill.github.io", "GLOSSARY.md")
SECTION = "### LLM (week14-15)"

HANGUL = "[가-힣]"
PARTICLES = (
    "이",
    "가",
    "은",
    "는",
    "을",
    "를",
    "의",
    "에",
    "로",
    "으로",
    "와",
    "과",
    "도",
    "만",
    "에서",
    "처럼",
    "보다",
    "이다",
    "예요",
    "이에요",
    "까지",
)
FENCE = re.compile(r"^\s*(```|~~~)")
QUOTED = re.compile(r'`[^`]*`|"[^"\n]*"|“[^”\n]*”')


def load_reply_reader():
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "check-numbering.py")
    spec = importlib.util.spec_from_file_location("check_numbering", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.get_last_reply


def avoid_words(glossary_text):
    """Hangul _Avoid_ words without a qualifier, from the LLM section."""
    words = []
    in_section = False
    for line in glossary_text.splitlines():
        if line.startswith(SECTION):
            in_section = True
            continue
        if in_section and line.startswith("##"):
            break
        if not in_section or not line.startswith("_Avoid_:"):
            continue
        for item in line[len("_Avoid_:") :].split(","):
            word = item.strip()
            if "(" in word or not re.search(HANGUL, word):
                continue
            words.append(word)
    return words


def visible_lines(text):
    """Lines outside code fences and block quotes, with inline code and quotes removed."""
    in_fence = False
    for line in text.splitlines():
        if FENCE.match(line):
            in_fence = not in_fence
            continue
        if in_fence or line.lstrip().startswith(">"):
            continue
        yield QUOTED.sub(" ", line)


def find_avoided(text, words):
    particle_group = "|".join(sorted(PARTICLES, key=len, reverse=True))
    found = []
    for word in words:
        pattern = re.compile(
            f"(?<!{HANGUL}){re.escape(word)}(?=$|[^가-힣]|(?:{particle_group})(?:$|[^가-힣]))"
        )
        for line in visible_lines(text):
            if pattern.search(line):
                found.append(word)
                break
    return found


def main():
    hook_input = json.load(sys.stdin)
    if hook_input.get("stop_hook_active"):
        return
    cwd = os.path.realpath(hook_input.get("cwd") or os.getcwd())
    if not (cwd + "/").startswith(WEEK + "/"):
        return
    if not os.path.exists(GLOSSARY):
        return
    reply = hook_input.get("last_assistant_message")
    if not isinstance(reply, str):
        path = hook_input.get("transcript_path")
        if not path or not os.path.exists(path):
            return
        reply = load_reply_reader()(path)
    with open(GLOSSARY, encoding="utf-8") as glossary:
        words = avoid_words(glossary.read())
    found = find_avoided(reply, words)
    if not found:
        return
    print(
        json.dumps(
            {
                "decision": "block",
                "reason": (
                    f"Your last reply uses glossary _Avoid_ words: {', '.join(found)}. "
                    "Use the glossary term instead (benjohnbill.github.io/GLOSSARY.md, "
                    '"LLM (week14-15)"). Send the reply again, corrected, and say in one '
                    "line that it replaces the last one."
                ),
            },
            ensure_ascii=False,
        )
    )


def self_test():
    glossary = (
        "### LLM (week14-15)\n"
        "_Avoid_: 키\n"
        "_Avoid_: 흔들림, 오차, 노이즈\n"
        "_Avoid_: 조각 (for a sample), 샘플\n"
        "_Avoid_: 학습량 (alone), test loss\n"
        "### Other\n"
        "_Avoid_: 모양\n"
    )
    words = avoid_words(glossary)
    assert words == ["키", "흔들림", "오차", "노이즈", "샘플"], words
    cases = [
        ("seed 흔들림이 커요.", ["흔들림"]),
        ("모델 키우기를 했어요.", []),
        ("key는 키예요.", ["키"]),
        ("byte 조각이 많아요.", []),
        ('그는 "흔들림"이라고 썼어요.', []),
        ("> 흔들림이 크다\n", []),
        ("```\n오차\n```\n", []),
        ("`오차`는 코드예요.", []),
        ("모양이 달라요.", []),
        ("오차범위", []),
    ]
    for text, expected in cases:
        got = find_avoided(text, words)
        assert got == expected, (text, got, expected)
    print("self-test ok")


if __name__ == "__main__":
    if sys.argv[1:] == ["--test"]:
        self_test()
    else:
        main()
