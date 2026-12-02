Mode: team project (AI 이해하기, two team repositories). Transcription mode (`../docs/transcription-mode.md`), nearly settled (user said 2026-11-26).

# week14-15 (AI 이해하기)

Two team assignments over two weeks. First `mnist`: a two-layer MNIST classifier in NumPy only. Then `LLM-from-scratch`: a small GPT in plain PyTorch modules, trained on NSMC, with a sentiment-classification head. What must remain: he can explain Forward → Loss → Backward → Update with formulas and array shapes, and text → token → Dataset → attention → GPT → loss and classification, in his own words. Accuracy and fluent generation are not goals.

This file is the personal layer. It sits above the team repositories, so no teammate's clone has it.

## Mode

Course words (LMS `learning/1325`, read 2026-11-26): "AI는 개념 이해, PyTorch API 확인, 자신이 작성한 코드의 오류 메시지 해석에 사용할 수 있습니다. TODO 함수 전체 구현이나 테스트 정답 코드를 생성해 붙여 넣는 용도로는 사용하지 않습니다. 받은 설명은 작은 tensor나 테스트로 직접 검증하고 REPORT.md의 "참고와 AI 사용"에 기록합니다."

- The mode does not meet that wording: his questions start from agent-generated code. His reading (2026-11-26): typing the code and asking questions teaches faster than writing it alone; the failure to prevent is copy-paste. The AI use goes into `REPORT.md` § "참고와 AI 사용".
- `mnist`: the TODOs are short NumPy formulas that the statement already gives. Whether he writes a formula first or types generated code is decided per function, as he goes (user said 2026-11-26).
- `LLM-from-scratch`: generate, then transcribe.
- AI-generated code goes on his personal branch `CJG` and may be pushed. `main` takes changes only through a team-reviewed PR. Never push to `main` directly (course rule).
- Course team rules: each member implements every core TODO on their own branch (no split by file); the team reviews in core time and merges one chosen implementation; the merged branch holds only code that passes the tests.
- His commits and PRs carry no Claude trace: no `Co-Authored-By: Claude` trailer, no "Generated with Claude Code" line.

## Statement and spoilers

- Week guide: `statement-1327.md` (LMS `learning/1327`): schedule, presentations, submissions.
- `mnist`: `statement-1326.md` (LMS `learning/1326`) and the template README. Book: 『밑바닥부터 시작하는 딥러닝』 chapters 1–6.
- `LLM-from-scratch`: `statement-1325.md` (LMS `learning/1325`), the template README and `HINTS.md`. Book: 『밑바닥부터 만들면서 배우는 LLM』, source https://github.com/rickiepark/llm-from-scratch.
- Spoiler list: none. Quote the statements, `HINTS.md`, and the book source freely (user said 2026-11-26).
- Sheets (`mnist`): `notes/sheets/mnist/<stage>.md`. Glossary: `GLOSSARY.md` in this directory.

## LLM plan (grilling, user approved 2026-12-01)

The coach's direction outranks LMS fidelity: study when a device is used, by running it, plotting the problem, and choosing the fix. Tests still gate `main`, so the TODOs are the floor, not the focus.

- **P0**: the 12 TODOs pass; he can place each TODO in the README flow in one line; Smoke and Light runs; `REPORT.md`. Math goes as far as following shapes.
- **P1**: hyperparameter experiments, each written as problem → device → result: (a) `learning_rate` and the loss curve, (b) model size and the train–val gap, (c) `drop_rate` and `weight_decay` against that gap, (d) `temperature` and `top_k` in generation, (e) which layers to freeze in fine-tuning. Cut order is decided on Day 7.
- **P2**: one-line definitions: softmax, GELU, LayerNorm internals, byte-level UTF-8 details, AdamW, `grad_clip`. **P3**: backprop derivations for attention and LayerNorm, Basic on CPU to the end, KV cache, instruction tuning, the Karpathy 3.5-hour talk.
- A tier is a draft: a P2 item moves to P1 when an experiment breaks its definition.
- Definitions: one line in `GLOSSARY.md`, enough to predict an experiment result. When an experiment breaks one, overwrite it; the old definition and why it broke go in that day's page.
- Schedule: transcription of Day 2–7 by 2026-12-05; 2026-12-06 to 12-09 for P1 experiments and `REPORT.md`. Presentation 2026-12-10. On a transcription day, check only one sentence per part: what problem appears without it.
- No transcription sheet for `LLM-from-scratch`. `selfcheck.py` shows progress. Open questions go in `notes/llm-questions.md`, each with the Day whose code answers it. Work on a question after he passes that Day. His one-line answer goes on that day's page.
- Experiment code and PNG figures: `LLM-from-scratch/experiments/` on `CJG`, so teammates can rerun them and `REPORT.md` §4 can use them.
- Daily sharing: one page per day, `notes/pages/llm-daily/YYYY-MM-DD.html`, figures embedded so the page is one file. A second Day on the same date gets `YYYY-MM-DD-dayN.html`, and its fixes file sets `"select": {"day": N}` (first: Day 3 on 2026-12-02). The agent writes it at close. No Claude trace and no form of address. Deploy per memory `notes-always-deploy`; on Pages, the "LLM" hub in the week14-15 group, phase `Daily`.
- Daily page shape (user said 2026-12-02): under the h1, only the date. Then four sections in this order: `1. Table` (the flow, with today's part marked), `2. Summary`, `3. Evidence`, `4. Questions` (h3 `Solved Problems` and `Questions to Day N+1`). Section and h3 names are English. Do not add agent lead lines, color legends, or pass lines.
- `2. Summary` is his Logseq summary (user approved 2026-12-02). Build: `python3 notes/pages/llm-daily/build/render.py YYYY-MM-DD --fetch`. The renderer reads the journal page of that date in graph `main-trial`. The summary starts at the h1 block `Day N - …` and ends before the next h1. It keeps his tree, his heading levels (one level lower), and his numbered blocks. Spelling fixes, corrections (red strike, fix in green), and `Evidence →` links go in `build/fixes/YYYY-MM-DD.json`. His own `~~strike~~` stays gray. Never edit his Logseq blocks. If the journal has no `Day N` block, publish without section 2 and say so in the close report: a close does not always follow his notes.
- `3. Evidence` keeps only what his summary does not hold. Transcription day: hand trace, measurements with his prediction quoted above them, `selfcheck` answers in a fold. Experiment day: problem figure, changed value, prediction, result figure, next improvement.
- PRs: open one only when the team picks an implementation to merge. Daily sharing is the Pages URL in Slack.

## Environment

- Repositories (submodules of the workspace root): `mnist/` (`origin` `jonggeonyu/mnist`, template `krafton-jungle/mnist-lab-v2`) and `LLM-from-scratch/` (`origin` `jonggeonyu/LLM-from-scratch`, template `krafton-jungle/gpt-lab-v2`). A teammate (종건) uploads the templates.
- Python 3.12 in a `uv` venv, not conda. conda is not installed on this machine (user said 2026-11-26: keep `uv`). `week14-15/.venv` serves `mnist` and `lab/dlfs-course/`: `uv venv --python 3.12 .venv`, then `uv pip install --python .venv/bin/python -r mnist/requirements.txt`. `week14-15/.venv-llm` serves `LLM-from-scratch`, with CPU-only torch (no GPU on this machine): `uv venv --python 3.12 .venv-llm`, then `uv pip install --python .venv-llm/bin/python --torch-backend cpu -r LLM-from-scratch/requirements.txt` (about 1 GB; a plain `--index-url` install pulled the CUDA build, 5.4 GB). The template README's conda commands give the same packages. `mnist` code he writes uses numpy, math, random, time, matplotlib, and pytest only.
- Data, checkpoints, tokens, and personal environment files are never committed (course rule).

Verify, in order: (1) the terms for the stage are in `GLOSSARY.md` (and, for `mnist`, the sheet); (2) agent-generated tests in his own test files, separate from the template `tests/`; (3) `pytest` for the current Day and every earlier Day, and in the same command `ruff check` on the `src/` files he changed (rules from the repository's `pyproject.toml`; only changed files, because the stubs of later Days trip F401); (4) `python tools/selfcheck.py --day N` (`LLM-from-scratch`); gradient check and a falling loss (`mnist`).

Board: none (team board, owned by the team)

## Do not touch

- Template-provided code. `mnist`: `src/data.py`, `download_mnist.py`, `src/network.py`, the provided parts of `src/training.py` and `src/optimizers.py` (Adam), BatchNorm and Dropout in `src/layers.py`, `tests/`. `LLM-from-scratch`: `tests/`, `tools/selfcheck.py`, `download_data.py`, the data files, and the non-TODO code in `src/`.
- The team's repository settings and team-tracked config. Change them only when he asks.
