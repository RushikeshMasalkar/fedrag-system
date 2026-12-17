"""Optional offline integration check with a newly initialized miniature BERT."""

from pathlib import Path
from tempfile import TemporaryDirectory

from transformers import BertConfig, BertModel, BertTokenizer

from fedrag.experiment import execute
from fedrag.schema import Settings, models

with TemporaryDirectory() as tmp:
    root = Path(tmp)
    model = root / "bert"
    model.mkdir()
    tokens = [
        "[PAD]",
        "[UNK]",
        "[CLS]",
        "[SEP]",
        "[MASK]",
        "station",
        "archive",
        "beacon",
        "blue",
    ] + list(map(str, range(31)))
    (model / "vocab.txt").write_text("\n".join(tokens))
    BertTokenizer(vocab=str(model / "vocab.txt")).save_pretrained(model)
    BertModel(
        BertConfig(
            vocab_size=len(tokens),
            hidden_size=16,
            num_hidden_layers=1,
            num_attention_heads=2,
            intermediate_size=32,
        )
    ).save_pretrained(model)
    models["small"] = [str(model), "fixture", "fixture", 16, 512]
    result = execute(
        Settings(
            clients=2, encoder="small", algorithm="fedprox", disclose=True, pairs=3
        ),
        dest=root / "output",
    )
    r = result["rounds"][0]
    assert (
        r["before"] != r["after"]
        and r["participation"] == 1
        and result["global_metrics"]["em"] == 1
    )
    print("Synthetic BERT training, checkpoint distribution and evaluation passed.")
