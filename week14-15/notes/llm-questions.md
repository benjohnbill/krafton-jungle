---
role: Open questions for LLM-from-scratch, each tagged with the Day whose code answers it
truth: The question text is his (as shared in Slack). Day and tier tags are the agent's proposal; he may move them
updated: 2026-12-03
---

# LLM 질문 기록

## 규칙

- 새 질문은 원문 그대로 적고, 답하는 코드가 있는 **Day**를 붙여요.
- 그 Day를 이미 통과했으면 바로 다뤄요. 통과하지 않았으면 그 Day의 개념 공부 때 함께 다뤄요.
- 한 질문이 여러 Day에 걸치면 (a), (b)로 나눠요. 부분마다 따로 닫아요.
- 코드로 닫히지 않는 질문(영상과 교재의 개념만 묻는 질문)은 Day 대신 tier로 처리해요. P2는 한 줄 정의로 닫고, P3은 언제 다시 볼지만 적어요.
- 닫을 때: 오라버니가 한 줄로 쓴 답을 그 질문 아래 `답:`으로 적고, 그날 daily page(`notes/pages/llm-daily/`)로 옮겨요.
- 쌓인 답과 남은 질문은 `REPORT.md` §6 "질문·참고 내용"과 §7 "남은 질문"의 재료예요.

## Index

|Q|부분|Day|Tier|상태|
|---|---|---|---|---|
|1|(a) 50,257행은 어디서 나오나|2|P0|닫힘|
|1|(b) 같은 모양인데 왜 행렬이 두 개인가|7|P0, weight tying은 P2|열림|
|2|(a) 위치 정보|3, 7|P0|Day 3 부분 닫힘|
|2|(b) 블록 사이 정규화|6|P0, 내부 수식 P2|열림|
|3|의미의 방향|8 이후 (Light 학습 뒤)|P2, 실험하면 P1|열림|
|4|feature 수와 weight 수|3, 5|P0|열림|
|5|(a) "효율적": 모든 위치가 동시에 예측|3, 7|P0|Day 3 부분 닫힘|
|5|(b) attention 안의 softmax|4|P0|열림|
|6|context size|3, 5, 7|P0, 비용 P2, KV cache P3|Day 3 부분 닫힘|
|7|(a) vocab 축|2|P0|닫힘|
|7|(b) 12,288 축, 왜 token×token이 아닌가|3|P0, `emb_dim` 실험은 P1 (b)|열림|
|8|전체 흐름과 정의|6, 7|P0|열림|
|9|(a) 학습할 때와 쓸 때 무엇이 갱신되나|7, 8|P0, 고정할 층 선택은 P1 (e)|열림|
|9|(b) Q, K, V는 버려지나|4, 5|P0, KV cache는 P3|열림|
|10|causal mask의 이유와 위치|4, 5|P0|열림|
|11|attention 흐름 확인|4, 5, 6, 7|P0|열림|
|12|(a) 코드에서 Q, K, V를 어떻게 만드나|4, 5|P0|열림|
|12|(b) 학습이 어떻게 역할을 만드나|—|P2, 미분 유도는 P3|열림|
|13|K와 V의 관계, 이름의 유래|4|P2|열림|
|14|(a) Multi-head attention|5|P0|닫힘|
|14|(b) value up, value down|5|P2|열림|

## 2026-12-02 · DL5 트랜스포머

https://www.youtube.com/watch?v=g38aoGttLhI (괄호 안 시각은 해당 챕터의 시작 시각)

### Q1. embedding과 unembedding의 파라미터 수 (20:22)

W_E와 W_U가 둘 다 약 617M개다. 행과 열만 바뀐 같은 모양이라면, 왜 행렬을 따로 두나?

- (a) Day 2: `src/bpe.py:108` 병합 루프, `src/configs.py:82` `assert_vocab_match`
  - 답 (12-02): 사전 크기 = 특수 4 + byte 256 + merge 개수. 그 사전 크기가 W_E의 행 수가 된다. GPT-3의 50,257도 같은 식으로 정해진 사전 크기다.
- (b) Day 7: `src/model.py:107` `tok_emb`, `:112` `out_head`, `src/utils.py:21` `count_parameters`. weight tying은 과제 문서 8절 선택 심화

### Q2. 영상이 건너뛴 두 가지

- 위치 정보 (18:25): embedding 벡터에 단어 위치도 담긴다고만 했다. 어디서, 어떻게 넣나?
- 블록 사이 정규화 (3:03): attention과 MLP 사이에 정규화 단계가 있다고만 했다. 무엇을 정규화하고, 왜 하나?

- (a) Day 3: 핵심 질문 "같은 token의 위치는 어떻게 표현하는가?". Day 7: `model.py:108` `pos_emb`를 `GPTModel.forward`에서 더함
  - 답 (12-02, Day 3): `position embedding`은 이 `token`이 `sample`의 몇 번째 칸에 있는지를 나타내는 벡터. "attention이 순서를 모르기 때문에 위치를 벡터에 미리 더한다". 더하는 코드는 Day 7.
- (b) Day 6: `LayerNorm.forward` (`model.py:30`), `norm1`, `norm2`, `final_norm`

### Q3. 의미의 방향 (12:27)

W_E는 랜덤에서 시작해 학습된다. 그런데 학습이 끝나면 방향이 의미를 가진다(woman−man ≈ queen−king). 아무도 방향을 정해 주지 않는데, 학습이 어떻게 이런 배치를 만드나?

- Light 학습 뒤 `tok_emb.weight`로 서로 가까운 token 찾기를 하면 P1이 돼요.

### Q4. feature 수와 weight 수 (12:27)

W_E에서 token 하나는 12,288개 숫자(열 하나)를 가진다. 그러면 token 하나의 feature 수가 그 token에 딸린 weight 수인가? embedding이 아닌 행렬도 그런가?

- Day 3: embedding의 `(B, T) → (B, T, C)`. Day 5: `src/attention.py`의 `W_query` shape. Day 6: `FeedForward` shape
- Q7 (b)와 함께 닫아요.

### Q5. "효율적"과 softmax

- (20:22) 왜 마지막 벡터만 가지고 다음 token을 예측하나? 앞의 벡터들도 문맥을 담고 있는데, "효율성 때문"이라고만 하고 넘어갔다. 더빙은 "제일 마지막 벡터를 쓰는 방식이 효율적"이라고 하고, 영어 원본은 "학습 때는 모든 벡터가 각자 다음 token을 동시에 예측하는 게 효율적"이라고 한다. 무엇이 효율적인가?
- (22:22) softmax는 맨 끝에만 있나? attention에서 다시 나온다고 했는데, 또 어디에 들어가나?

- (a) Day 3: `src/dataset.py` `GPTDatasetV1` (input과 target이 한 칸 차이). Day 7: `src/train.py:29` `calc_loss_batch`와 `generate_text_simple` (`model.py:135` "마지막 위치의 logits만") 비교
  - 답 (12-02, Day 3): `max_length`개 내의 `token`을 통해 다음 `token`을 예측. target을 한 칸 밀어 두면 sample 하나에 문제가 `max_length`개 들어 있어서, 한 번에 모두 푼다. "생성은 왜 마지막 칸만 쓰나"는 Day 7.
  - 12-01에 미뤄 둔 "학습은 문장 전체를 한 번에, 생성은 새 token마다 한 번" 항목과 같은 질문이라 여기로 합쳤어요.
- (b) Day 4: `src/attention_practice.py` `scaled_dot_product_attention`. `model.py:124`, `train.py:38`, `train.py:158`

### Q6. context size (18:25)

GPT-3의 context size는 2048이었다. 이 값은 어떻게 정하나? 무작정 늘리면 무엇이 문제인가? 파라미터 수가 정해지면 context size의 상한도 구조상 정해지나?

- Day 3: `GPTDatasetV1`의 `max_length`. Day 5: `attention.py:35` mask 크기 = `context_length`. Day 7: `model.py:108` `pos_emb`, `generate_text_simple`의 1단계 (`model.py:134`)
  - 답 (12-02, Day 3): `max_length`는 `sample` 하나의 최대 input 길이(token 개수). "`max_length` <= `context_length`(모델 전체)". 상한이 구조로 정해지는지는 Day 5, 7.
- `configs.py`의 `context_length` 32, 64, 128. `src/finetune.py:12-13`

### Q7. 왜 token×token이 아닌가 (12:27)

vocab이 50,257개라서 token×token(50,257²) 표를 떠올렸다. 그런데 W_E는 50,257×12,288(약 617M)이다. 12,288이라는 축은 무엇이고, 왜 token×token이 아닌가? (Q4와 연결)

- (a) Day 2: Q1 (a)와 같은 코드
  - 답 (12-02): Q1 (a)와 같음. 50,257은 vocabulary 크기이고, W_E는 token ID 하나에 행 하나다.
- (b) Day 3: token embedding. Q4와 함께 닫아요.

### Q8. 전체 흐름, 이렇게 이해했는데 맞나? (3:03)

- embedding: token마다 W_E에서 벡터를 꺼낸다(+위치 정보). 단어 사이 관계는 학습 중에 W_E에 담긴다
- attention: token끼리 정보를 주고받아 문맥에 맞게 벡터를 갱신한다
- MLP: token끼리 주고받지 않고, token마다 같은 연산으로 벡터를 갱신한다
- attention ↔ MLP를 여러 번 반복 → 마지막 벡터 → unembedding → softmax

- Day 6: `TransformerBlock.forward`의 shortcut ("갱신"의 근거). Day 7: `GPTModel.forward` 전체, `LLM-from-scratch/README.md:7-11` 흐름도, `REPORT.md` §1

## 2026-12-03 · DL6 어텐션

https://www.youtube.com/watch?v=_Z3rXeJahMs

### Q9. 학습할 때와 쓸 때

학습시킬 때에는 `token embedding`을 업데이트하고, 실제 test 및 사용 시에는 `token embedding`을 고정시키는 구조인가? → `Attention Embedding`의 $Qw$, $Kw$, $Vw$는 임시적으로 생성되는 값이고, 버려지나?

- (a) Day 7: `src/train.py:65-66` `model.eval()`과 `torch.no_grad()`, `src/model.py:142`. Day 8: `src/finetune.py:99` 전체 동결 뒤 일부만 다시 학습
- (b) Day 4, 5: `src/attention.py:28-30` `W_query`, `W_key`, `W_value`(parameter)와 `forward` 1단계의 `queries`, `keys`, `values`(중간값)

### Q10. Masking

`Masking`처리를 하는 이유는 무엇일까? 매번 하나의 문장 입력을 받을 때마다 `token` 단위로 전체 연산을 실시하는데, 그 때 뒤에 있는 `token`을 참고하지 않기 위해서인가? 그 단계는 `attention` 단계에서 일어나는 일인가?

- Day 4: `scaled_dot_product_attention`의 `mask` 인자. Day 5: `src/attention.py:34-35` `self.mask`, mask를 끄는 실험. Q5 (a)의 Day 3 답과 연결

### Q11. attention 흐름 확인

$Qw$는 특정 문맥에 대한 `query`를 보내는 것이고, $Kw$는 그러한 `query`에 대한 답변이라고 한다. $Qw$와 $Kw$로 계산한 가중치가 `softmax()`를 거친 이후 $Vw$와 곱해진다. 그 값은 `token embedding`과 더해짐에 따라 실질적인 다음 토큰 추론을 위한 `weight`값을 만든다. 이 과정이 맞는가?

- Day 4: score → softmax → value 가중합. Day 5: `out_proj`. Day 6: `TransformerBlock.forward` shortcut. Day 7: `final_norm` → `out_head` → logits

### Q12. Q, K, V는 어떻게 유도되나

$Q$와 $W$는 각각 "얼마나 참고할 지"를 의미하고, $V$는 "무슨 정보를 가져올 지"를 의미한다고 한다. 그렇다면, 이들은 각각 어떻게 유도가 되는가? 우리 코드에서는 어떻게 구현이 되어있는가? ($Q$와 $W$는 $Q$와 $K$로 읽음)

- (a) Day 4, 5: `src/attention.py:28-30`, `src/attention_practice.py:6-7`
- (b) Q3(의미의 방향)과 같은 질문. attention backprop 유도는 P3

### Q13. K와 V의 관계

$E1$ -> $K1$와 $E1$ -> $V1$은 강력한 의미 연관이 있다고 한다. 일견 key : value의 구도를 떠올리게 한다. 혹시, 이러한 이름상의 의미적인 연관이 있는가? $K$와 $V$는 서로 어떠한 연관이 있는가?

- Day 4: score의 j열과 values의 j행이 같은 token에서 나옴. 한 줄 정의로 닫아요

### Q14. Multi-head attention, value up, value down

`Multi-head Attenton`, `Value up`, `Value down`과 같은 개념들은, 우리 교육과정 범위 내에 있는가? 만약 쓰인다면 어디에 쓰이고, 어떠한 문제의식 혹은 필요성에 의해 등장한 개념인가?

- (a) Day 5: `MultiHeadAttention.forward`, `src/model.py:77-84` `self.att`, `src/configs.py`의 `n_heads`. `selfcheck --day 5` 두 번째 질문
  - 답 (12-03): `token`마다 자기 자신과 앞에 있는 `token`만 보고 `context_vector`를 만드는데, 이 계산을 여러 번 한다.
- (b) Day 5: value down = `W_value`의 head별 구간, value up = `out_proj`의 head별 구간 (영상의 "output matrix")
