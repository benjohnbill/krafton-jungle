# Day 3 probe: gpt-lab.ipynb cells 16-17, run as a script (.venv-llm has no jupyter).
# Run from week14-15/:  .venv-llm/bin/python lab/llm-day3/embedding_probe.py
import sys
from pathlib import Path

import torch

ROOT = Path(__file__).resolve().parents[2] / "LLM-from-scratch"
sys.path.insert(0, str(ROOT / "src"))

from bpe import BPETokenizer  # noqa: E402
from configs import SMOKE_CONFIG, SMOKE_DATA  # noqa: E402
from dataset import create_dataloader_v1  # noqa: E402

torch.manual_seed(42)
corpus = (ROOT / "data/nsmc_lm_train.txt").read_text(encoding="utf-8")
tokenizer = BPETokenizer(vocab_size=SMOKE_DATA["vocab_size"])
tokenizer.load(str(ROOT / SMOKE_DATA["vocab_path"]))

# Cell 16: the first batch; target is input moved one token later.
loader = create_dataloader_v1(corpus[:2000], tokenizer, batch_size=2, max_length=16,
                              stride=16, shuffle=False)
xb, yb = next(iter(loader))
print("batch xb shape:", tuple(xb.shape), "| yb shape:", tuple(yb.shape))
print("input  ids:", xb[0].tolist())
print("target ids:", yb[0].tolist())
print("input[1:] == target[:-1] ?", xb[0, 1:].tolist() == yb[0, :-1].tolist())
print("input  text:", repr(tokenizer.decode(xb[0].tolist())))
print("target text:", repr(tokenizer.decode(yb[0].tolist())))
print()

# Cell 17: token embedding + position embedding (book 2.7-2.8).
vocab_size, output_dim, context_length = SMOKE_CONFIG["vocab_size"], 8, 4
token_embedding_layer = torch.nn.Embedding(vocab_size, output_dim)
pos_embedding_layer = torch.nn.Embedding(context_length, output_dim)

inputs = xb[:, :context_length]                                      # (B=2, T=4)
token_embeddings = token_embedding_layer(inputs)                     # (2, 4, 8)
pos_embeddings = pos_embedding_layer(torch.arange(context_length))   # (4, 8)
input_embeddings = token_embeddings + pos_embeddings                 # broadcasting -> (2, 4, 8)
print("inputs", tuple(inputs.shape), "| token", tuple(token_embeddings.shape),
      "| position", tuple(pos_embeddings.shape), "| input", tuple(input_embeddings.shape))

same = token_embedding_layer(torch.tensor([[7, 7, 7, 7]])) + pos_embeddings
print("same token 7 at positions 0 and 1, equal vectors?",
      torch.allclose(same[0, 0], same[0, 1]), " <- False is correct")
