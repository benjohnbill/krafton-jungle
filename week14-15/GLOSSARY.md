# AI 이해하기 (week14-15)

Terms for the two team assignments: an MNIST classifier in NumPy, and a small GPT in PyTorch. Each term is defined once, before the code that uses it.

## Language

### 신경망 (mnist)

**이미지 샘플**:
One image in a batch: one row of `x` and of every array computed from it. The hand-calculation Notes use three, A, B, and C.
_Avoid_: 샘플 (alone), 입력, data point

**픽셀 밝기**:
The value of one pixel of an **이미지 샘플**: one column of `x`. MNIST scales it to 0–1 (`src/data.py` divides by 255); the hand-calculation Notes use small integers.
_Avoid_: 입력, 입력값, pixel value

### LLM (LLM-from-scratch)

The `LLM-from-scratch` terms are in the site glossary, `../benjohnbill.github.io/GLOSSARY.md` § "LLM (week14-15)". That file is the one source for the pages and for this work (user decided 2026-12-03).

