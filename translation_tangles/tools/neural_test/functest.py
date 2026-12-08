import os, sys, json, warnings
warnings.filterwarnings("ignore")
W = sys.argv[1]
T = f"{W}/tiny4"
import torch
from transformers import (BertConfig, BertModel, BertTokenizer,
                          XLMRobertaConfig, XLMRobertaModel, XLMRobertaTokenizer)
words = "the a cat dog sat on mat her his comments followed sharp criticism in debate by former secretary boris johnson".split()

# --- tiny BERT for BERTScore ---
bdir = f"{T}/bert"; os.makedirs(bdir, exist_ok=True)
open(f"{bdir}/vocab.txt", "w").write("\n".join(["[PAD]", "[UNK]", "[CLS]", "[SEP]", "[MASK]"] + words) + "\n")
BertTokenizer(f"{bdir}/vocab.txt").save_pretrained(bdir)
cfg = BertConfig(vocab_size=5 + len(words), hidden_size=32, num_hidden_layers=2, num_attention_heads=2, intermediate_size=64)
BertModel(cfg).save_pretrained(bdir)

from bert_score import BERTScorer
mt = ["her comments followed sharp criticism", "the cat sat on the mat"]
ref = ["his comments followed criticism in debate", "the dog sat on the mat"]
scorer = BERTScorer(model_type=bdir, num_layers=2)
scorer._tokenizer.model_max_length = min(scorer._tokenizer.model_max_length, 512)   # same cap as the notebook
P, R, F = scorer.score(mt, ref, batch_size=2)
print("BERTScore OK:", [round(x, 4) for x in F.tolist()], "mean", round(F.mean().item(), 4))

# --- tiny XLM-R for COMET ---
import sentencepiece as spm
xdir = f"{T}/xlmr"; os.makedirs(xdir, exist_ok=True)
open(f"{T}/spm.txt", "w").write(("\n".join([" ".join(words)] * 50) + "\n"))
spm.SentencePieceTrainer.train(input=f"{T}/spm.txt", model_prefix=f"{T}/spm", vocab_size=30, hard_vocab_limit=False,
                               model_type="unigram", bos_id=-1, eos_id=-1, pad_id=-1, unk_id=0)
tok = XLMRobertaTokenizer(vocab_file=f"{T}/spm.model", model_max_length=512)
tok.save_pretrained(xdir)
xcfg = XLMRobertaConfig(vocab_size=len(tok), hidden_size=32, num_hidden_layers=2, num_attention_heads=2,
                        intermediate_size=64, max_position_embeddings=514, type_vocab_size=1, pad_token_id=1)
XLMRobertaModel(xcfg).save_pretrained(xdir)

from comet.models import RegressionMetric
from comet import load_from_checkpoint
# --- PATCH (same code as the notebook): transformers 5 returns 2 values with return_dict=False; read by name ---
import comet.encoders.xlmr as _xlmr
def _xlmr_forward(self, input_ids, attention_mask, **kwargs):
    out = self.model(input_ids=input_ids, attention_mask=attention_mask,
                     output_hidden_states=True, return_dict=True)
    last = out.last_hidden_state
    return {"sentemb": last[:, 0, :], "wordemb": last,
            "all_layers": out.hidden_states, "attention_mask": attention_mask}
_xlmr.XLMREncoder.forward = _xlmr_forward
model = RegressionMetric(pretrained_model=xdir, hidden_sizes=[16], layer="mix", load_pretrained_weights=True)
data = [{"src": s, "mt": m, "ref": r} for s, m, r in zip(["x y", "a b"], mt, ref)]
out = model.predict(data, batch_size=2, gpus=0, progress_bar=False)
print("COMET predict OK (direct model): system_score", round(out.system_score, 4), "| segment scores", [round(x, 4) for x in out.scores])

# --- save a checkpoint in COMET's layout and reload it with load_from_checkpoint (the notebook's path) ---
import pytorch_lightning as pl, yaml
ck = f"{T}/comet_ckpt"; os.makedirs(f"{ck}/checkpoints", exist_ok=True)
trainer = pl.Trainer(accelerator="cpu", logger=False, enable_checkpointing=False, enable_progress_bar=False)
trainer.strategy.connect(model)
trainer.save_checkpoint(f"{ck}/checkpoints/model.ckpt")
hp = dict(model.hparams); hp["class_identifier"] = "regression_metric"
yaml.safe_dump(json.loads(json.dumps(hp, default=str)), open(f"{ck}/hparams.yaml", "w"))
m2 = load_from_checkpoint(f"{ck}/checkpoints/model.ckpt")
out2 = m2.predict(data, batch_size=2, gpus=0, progress_bar=False)
print("COMET load_from_checkpoint + predict OK: system_score", round(out2.system_score, 4))
print("ALL TESTS PASSED")
