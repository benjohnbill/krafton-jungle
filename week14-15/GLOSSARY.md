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

Terms from Day 2 (byte-level BPE). The written pages use the same terms (site `GLOSSARY.md`).

**token**:
One unit of text that the model reads or writes. In `LLM-from-scratch`, a token is a run of UTF-8 bytes.
_Avoid_: 토큰, 단어 (for a token)

**token ID**:
The number of a **token** in the **vocabulary**. The model takes a list of token IDs, not text.
_Avoid_: 토큰 번호, 번호 (alone), 인덱스

**vocabulary**:
The table of every **token** that the tokenizer knows, each with its **token ID**. Its size is `vocab_size`: 4 special tokens + 256 **byte tokens** + the **merge tokens**. It is also the number of rows of `tok_emb`.
_Avoid_: 사전 (it collides with 사전 학습), 어휘, 단어장

**byte token**:
A **token** that holds one byte, 0–255. Its **token ID** is the byte value + 4 (IDs 4–259).
_Avoid_: 바이트 토큰, 기본 토큰

**merge token**:
A **token** that **BPE** makes from one **pair**. Its bytes are the bytes of the two tokens, in order. IDs start at 260.
_Avoid_: 병합 토큰, 합친 토큰

**pair**:
Two tokens that are next to each other in a list of **token IDs**, in that order.
_Avoid_: 쌍, 짝, 인접 쌍

**BPE**:
Byte pair encoding: the tokenizer that joins the most frequent **pair** into a new **merge token** again and again, until the **vocabulary** reaches its size or no pair occurs twice.
_Avoid_: 바이트 페어 인코딩, 토크나이저 (for BPE alone)

**sample**:
One (input, target) pair that `GPTDatasetV1` cuts from the list of **token IDs**: `dataset[i]`. Both rows have `max_length` **tokens**; the target row is the input row moved one token later. Not the sampling step of generation (picking one token by probability).
_Avoid_: 조각, 샘플, 윈도, chunk

**token embedding**:
The table `tok_emb` (`vocab_size` rows, `emb_dim` columns) and the row it gives for one **token ID**: a vector for what the token is. The same token gives the same row at every position. Random at first, then trained.
_Avoid_: 토큰 임베딩, 단어 벡터

**position embedding**:
The table `pos_emb` (`context_length` rows) and the row it gives for one position in a **sample**: a vector for where the token is. The model adds it to the **token embedding**, so the same token at two positions gives two vectors. Random at first, then trained.
_Avoid_: 위치 임베딩, 위치 정보 (for the table)
