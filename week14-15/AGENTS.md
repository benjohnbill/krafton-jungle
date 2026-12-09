Mode: team project (AI 이해하기, two team repositories). Transcription mode (`../docs/transcription-mode.md`), nearly settled (user said 2026-11-26).

# week14-15 (AI 이해하기)

Two team assignments over two weeks. First `mnist`: a two-layer MNIST classifier in NumPy only. Then `LLM-from-scratch`: a small GPT in plain PyTorch modules, trained on NSMC, with a sentiment-classification head. What must remain: he can explain Forward → Loss → Backward → Update with formulas and array shapes, and text → token → Dataset → attention → GPT → loss and classification, in his own words. Accuracy and fluent generation are not goals.

This file is the personal layer. It sits above the team repositories, so no teammate's clone has it.

Glossary: this folder keeps its own `GLOSSARY.md` for personal terms. It replaces the global one-root-glossary rule (harness-pattern.md § Terminology): the folder sits above two team repositories and has its own entry file (user decided 2026-12-08).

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
- Sheets (`mnist`): `notes/sheets/mnist/<stage>.md`. Glossary: the site glossary, `../benjohnbill.github.io/GLOSSARY.md`: § "Neural networks (week14-15)" for `mnist`, and § "LLM (week14-15)" for `LLM-from-scratch`. It is the one source for the pages and for this work (user decided 2026-12-03). Read the section for the current repository before the first reply, and call every concept by its glossary term, in prose and in ask forms. For a concept the section lacks, propose an entry with a one-line definition (memory `glossary-first`, user said 2026-12-09).

## LLM plan (user decided 2026-12-08)

Tests still gate `main`, so the TODOs are the floor. The work above them has three stages, to be clean by the morning of 2026-12-10 (presentation 13:00, 4 minutes, from the team `README.md`):

1. Experiments on our own Light model. He names each complaint a Problem (1 byte fragments, 2 no answers, 3 repetition, 4 next-token guessing) and runs the loop that `memory/experiment-ownership.md` describes. Logs go in `LLM-from-scratch/experiments/logs/` (his words, one file per revision). Code, results, and figures go in `experiments/` on `CJG`.
2. Load pretrained KoGPT2 into our `GPTModel` and compare with stage 1.
3. Make it conversational. He decides how to judge answers after he reads real outputs.

"Problem 1" and "P1" are not the same thing: P0–P3 in `GLOSSARY.md` are study-priority tiers.

- Daily sharing: one page per Day, `notes/pages/llm-daily/` (shape, build, publish: its `README.md`). PRs only when the team picks an implementation to merge.
- Presentation README (`LLM-from-scratch/README.md` on `CJG`): look at each change with `../scripts/preview-gh-markdown.py <file>` before showing it to him. GitHub drops some HTML and restyles the rest, so the source does not show the page.

## Environment

- Repositories (submodules of the workspace root): `mnist/` (`origin` `jonggeonyu/mnist`, template `krafton-jungle/mnist-lab-v2`) and `LLM-from-scratch/` (`origin` `jonggeonyu/LLM-from-scratch`, template `krafton-jungle/gpt-lab-v2`). A teammate (종건) uploads the templates.
- Python 3.12 in a `uv` venv, not conda. conda is not installed on this machine (user said 2026-11-26: keep `uv`). `week14-15/.venv` serves `mnist` and `lab/dlfs-course/`: `uv venv --python 3.12 .venv`, then `uv pip install --python .venv/bin/python -r mnist/requirements.txt`. `week14-15/.venv-llm` serves `LLM-from-scratch`, with CPU-only torch (no GPU on this machine): `uv venv --python 3.12 .venv-llm`, then `uv pip install --python .venv-llm/bin/python --torch-backend cpu -r LLM-from-scratch/requirements.txt` (about 1 GB; a plain `--index-url` install pulled the CUDA build, 5.4 GB). The template README's conda commands give the same packages. `mnist` code he writes uses numpy, math, random, time, matplotlib, and pytest only.
- Data, checkpoints, tokens, and personal environment files are never committed (course rule).
- CPU only, 22 cores. To generate with several checkpoints, run one process per model (`multiprocessing.Pool`, `torch.set_num_threads(1)`), as `LLM-from-scratch/experiments/problem1_model_broken.py` does: generating one token at a time gains nothing from more threads (12 models: over 20 minutes one after another, 40 seconds in parallel, 2026-12-09).

Verify, in order: (1) the terms for the stage are in the glossary (see "Glossary" above; for `mnist`, also the sheet); (2) agent-generated tests in his own test files, separate from the template `tests/`; (3) `pytest` for the current Day and every earlier Day, and in the same command `ruff check` on the `src/` files he changed (rules from the repository's `pyproject.toml`; only changed files, because the stubs of later Days trip F401); (4) `python tools/selfcheck.py --day N` (`LLM-from-scratch`); gradient check and a falling loss (`mnist`).

Board: none (team board, owned by the team)

## Do not touch

- Template-provided code. `mnist`: `src/data.py`, `download_mnist.py`, `src/network.py`, the provided parts of `src/training.py` and `src/optimizers.py` (Adam), BatchNorm and Dropout in `src/layers.py`, `tests/`. `LLM-from-scratch`: `tests/`, `tools/selfcheck.py`, `download_data.py`, the data files, and the non-TODO code in `src/`.
- The team's repository settings and team-tracked config. Change them only when he asks.
