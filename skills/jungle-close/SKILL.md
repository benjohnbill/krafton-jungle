---
name: jungle-close
description: Day-close routine for a Krafton Jungle week repository — verify, commit, push, update the board, write the progress memo.
disable-model-invocation: true
---

# jungle-close

One pass, no pauses between steps. The only stop: a verify that fails on an
exercise he calls done (step 1). Report at the end as a numbered list.

## 0. Facts

- `WEEK` = `git rev-parse --show-toplevel`.
- Week dir = the directory directly under `~/dev/learning/krafton-jungle/` that
  holds `cwd` (`week13` for `week13/mini-webserver`). It can differ from
  `WEEK`: `week11-12/` and `week13/` are not repositories, and `week13/`'s
  personal rules sit above the team repository.
- Week file = the file that holds the week's rules (`docs/tutor-spine.md`
  § Mode selection), in the week dir: `CLAUDE.local.md` if it exists
  (`jungle-week-init` § 6), else `AGENTS.md`, else `CLAUDE.md`. A `CLAUDE.md`
  that only imports `@AGENTS.md` is a shim: never read its first line as the
  mode.
- The week file's slot 3 gives the
  lines `Verify:` (the verify chain) and `Board: N`.
- Touched exercises = paths under the exercise directory in
  `git status --porcelain` (week05: `challenges/NN_name/`), plus what he
  named in the request.
- Memory dir = `~/.claude/projects/<WEEK with every "/" replaced by "-">/memory/`
  (`/home/benjohnbill/dev/learning/krafton-jungle/week05` →
  `-home-benjohnbill-dev-krafton-jungle-week05`).

## 1. Verify

For each touched exercise, run the week's verify chain. Week05: `make r_<name>`
on the host, then `make dr_<name> DOCKER_TTY=-i` in the container.

Criterion: every command exits 0 → the exercise is **Solve**. Any other exit →
it is **WIP**. If he called it done and it is WIP, stop here and show him the
failing output; nothing is committed yet.

## 1b. Shape and test checks — weeks with `notes/sheets/` and `pintos/tests/`

Trial from 2026-10-31 (`docs/dialectic/2026-10-31-rules-barriers/JUDGMENT.md`).
Run both checks yourself; report only differences. Neither check stops the
close.

1. **Sheet against card.** The sheet row holds the intended shape; the
   `pintos-index` card shows the actual shape. Rebuild the index
   (`cd ~/dev/learning/krafton-jungle/tools/pintos-index && uv run pintos-index`).
   For each function changed since the last close
   (`git diff --name-only` plus today's commits, then the functions in those
   hunks) that has a row in `notes/sheets/<stage>/`, compare the row's
   호출자, 인자, 인자의 사용·변화, 반환값 with the card
   `.code-index/symbols/<name>.md`. Each difference is a candidate: a stale
   sheet row or code that drifted from the design. He decides which.
   If the rebuild exits non-zero (the tree does not compile mid-stage), do
   not stop: report "index stale" with the first error line, compare with the
   cards of the last good build, and mark each difference "stale card" when
   the function changed after that build.
2. **Upstream tests.** The edit hook (`.claude/hooks/protect-upstream-tests.py`)
   cannot see shell edits or human edits. Run
   `git diff --stat $(git rev-list --max-parents=0 HEAD) -- pintos/tests`
   and list modified files that exist in the root commit, `Make.tests`
   excepted. New files are allowed.

Retire check 1 after one stage in which it finds no difference.

## 2. Commit

One commit per exercise. Several exercises share one commit only when he asked
for that ("오늘치 다 커밋"); then the body is a numbered list, one item per
exercise, each item in the four-part shape.

Solve title: `Solve NN_name: <the cause, as one clause>`. Body: four parts,
prose, no headers.

1. What the buggy code did (which pointers, which order).
2. Why that produced the observed signal. Quote the glibc or signal text
   verbatim.
3. What the fix changed and what it deliberately left alone.
4. Where it was verified and the exit code ("Verified on the host and in the
   container (glibc 2.39): exit 0.").

Reference: `git -C ~/dev/learning/krafton-jungle/week05 show eca29f3`.

WIP title: `WIP NN_name: <where he stopped>`. Body: what was confirmed, what
was killed, the next step.

Stage only the exercise files and `lab/` files he touched. Criterion:
`git status` is clean of those paths and `git log -1` shows the title.

The repository's own rules win over the title and the staging rule above when
they prescribe one: the week file first, then, in a team week, the team's
commit rules in `AGENTS.md`, `README.md`, or `CONVENTION.md`. Team week
`week09` does (`README.md`, its commit section): the title is a Korean
sentence of the change's purpose and result, the body has one line per file
in the form `파일 / Create|Update|Delete|Fix: 함수 / 설명`, and no commit carries
a Claude trace (`week09/AGENTS.md`). Solve and WIP titles do not apply there.
`c-workshop` does: the Solve title is
`Solve NN-<brief name>: <cause>`, and `LEARNING_LOG.md` is staged with the
exercise files, because a pass entry lands in the Solve commit.

## 3. Push

After the commit, `git push origin HEAD` (the current branch). Criterion: the push
exits 0 and `git status -sb` shows no `ahead`.

## 4. Board — when `Board:` is a number

```
gh project item-list N --owner benjohnbill --format json --limit 100
gh project field-list N --owner benjohnbill --format json
gh project item-edit --id <item id> --project-id <project id> \
  --field-id <Status field id> --single-select-option-id <option id>
```

Match items by title suffix (`… - NN_name`). Solve → `Done`. WIP → `In
Progress`. The exercise he says he takes next → `In Progress`. Look every ID
up each time; cache nothing. Criterion: a fresh `item-list` shows the new
status for every changed item.

## 5. Next hints

Take the board's `Todo` items in board order, `구현 -` titles only, three of
them (or the number he asked). For each, read only the statement blocks that
slot 2 of the week file names (week05: `[시나리오]`, `[기대 동작]`) and give:
the name, the statement in one line, the concept it exercises (ownership,
lifetime, bounds, realloc, stack frame). The spoiler blocks stay unread.

## 6. Logseq lines

Two lines, chat only: line 1 = the invariant broken today, or the lesson;
line 2 = next. He pastes them.

## 7. Blog card

When he names the blog (`benjohnbill.github.io/` beside the week
repositories). A page that a step 7b task publishes gets its card in that
task's procedure. Ask for the card's target when it is unclear. When the
week group has a project hub for the page (the site's `AGENTS.md`, "Project
hubs"), the target is a phase inside that hub. Ask which phase when it is
unclear.

## 7b. Week file close tasks

The week file can give tasks to the close (week14-15: the LLM daily page,
"The agent writes it at close"). Read the week file for such tasks. Do each
one here, before the progress memo, with the procedure that the week file
names. A task that publishes a page needs no request (week14-15: memory
`notes-always-deploy`). Criterion: the report names each task with its
result, or the reason it was skipped.

## 8. Progress memo

Overwrite `<memory dir>/progress.md`:

```markdown
---
name: progress
description: Where he stopped at the last close — exercise, step, confirmed, next
metadata:
  type: project
---

**Exercise:** NN_name · **Step:** N of 5 · **Status:** Solve | WIP
**Confirmed:** …
**Killed:** …
**Next:** …
**Drill mode:** none | 03, 09, 19
**Closed:** YYYY-MM-DD
```

The memo holds state only: where he stopped, what he confirmed, what comes
next, with the commits. A procedure stays in its source file. The memo names
that file in one line and never copies its steps.

Ensure `MEMORY.md` in the same dir carries the line
`- [Progress](progress.md) — where he stopped at the last close`; the first
close adds it. Criterion: `progress.md` carries today's date and
`grep progress.md MEMORY.md` finds the line.

## 9. Signals audit

Checks that the agent still follows `docs/tutor-spine.md` § His signals.
Design and its reasons: `~/.claude/plans/signals-audit/FINAL.md`.

```
python3 ~/dev/learning/krafton-jungle/scripts/signals-audit.py scan > <scratchpad>/signals.json
```

- `{"skip": N}` → the last report is under 14 days old. The close report
  gets no audit line. Stop this step.
- Else dispatch one subagent with `signals.json` and the spine section. It
  judges agent behavior only, never his complaints:
  - `numbered`: does one reply reuse a number across two lists? Judge the 10
    newest.
  - `stall`: did the reply test the storage model before re-explaining?
  - `walkthrough`: did the agent say anything ahead of his line?
  - `probe`: read line 1 of the week file (§ 0, with `cwd`, `branch`) for
    the mode. Transcription mode, or a waiver in `prior` ("알아서", an
    explicit grant, a waiver branch) → not a violation.
  - `message_sample`: a recurring situation across 2 or more weeks, where a
    quoted agent reply went wrong. Vocabulary alone is not a candidate.
  - `retirement`: list as is.
- Rows: verified violations, habit candidates, retirement candidates. Skip a
  row in `declined_rows` unless its count has doubled. Add `pending_rows`.
  Keep the 3 strongest. Each row: id, evidence quotes (120 chars at most),
  and a proposed spine diff. A new bullet names one to cut when the spine
  already has 6.
- Write `~/dev/learning/krafton-jungle/signals/YYYY-MM-DD.md`: counts, every judged
  case with session id and timestamp, the rows. Put the rows into
  `signals/state.json` `rows` with `status: pending`. Then run
  `signals-audit.py record YYYY-MM-DD '<counts JSON>'`.
- Commit in `~/dev/learning/krafton-jungle`: `git add signals/` only. If
  `git diff --cached --name-only` shows any path outside `signals/`, unstage
  and stop. Title `Signals audit YYYY-MM-DD`. Push under the rule of step 3.
- Do not edit the spine here. He answers rows by number, now or at a later
  close. Accepted → edit the spine, set `accepted`. Declined → `declined`.
  Silence keeps a row `pending`.

## Report

Numbered: commits (hash, title), push result, board changes, the week file
close tasks, the hints, the two Logseq lines. Last: the audit — "신호 점검: 이상 없음", or the numbered
rows, ending with ⏸. Before either, add the line "신호 점검: 25일 이상 공백,
앞부분 로그 일부 삭제됐을 수 있음" when `gap_warning` is true. No audit line
on a skip.
