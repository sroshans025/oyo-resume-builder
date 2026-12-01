"""M7 — parse confidence (entry level): an entry header and what the import parser's fixed split made of it ->
P(the parser got the entry's main fields right).

The import parser splits an experience or education header on the first separator it finds. That works for
"Role, Company" and fails for "Company — Role". This model reads the *shape* of the header (what kind of word each
token is, which separators appear, how many lines) together with what the split produced (does the "role" contain a
role word? does the "institution" contain a school word?) and says how likely the split is right. The import review
uses it to say "check this entry" where the answer is low.

It is trained on synthetic headers with known answers and evaluated on the hand-written entry headers (shared with
M9). It judges single entries, not whole documents: whole-document correctness needs opted-in real resumes
(docs/ML.md). Baseline: a role-word heuristic — confident only when the first part looks like a role and the second
part does not (education: when the second part looks like a school and the first does not)."""

from __future__ import annotations

import re
from collections import Counter

from ml.models.linear_text import LinearTextPredictor, fit_linear_text
from ml.models.m9_entities import DEG_WORDS, INST_WORDS, ORG_WORDS, ROLE_WORDS, SEPARATORS, tokenize

VERSION = "1.0.0"
LABELS = ["wrong", "correct"]
DENSE = [
    "two_lines",
    "n_tokens",
    "n_segments",
    "role_has_role_word",
    "org_has_role_word",
    "role_has_org_word",
    "org_has_org_word",
    "empty_role",
    "empty_org",
    "has_pipe",
    "has_dash",
]


def _cls(tok: str) -> str:
    low = tok.lower().strip(".,)(")
    if tok in SEPARATORS or low == "at":
        return "S" + (tok if tok in SEPARATORS else "at")
    for name, vocab in (("ROLE", ROLE_WORDS), ("ORG", ORG_WORDS), ("INST", INST_WORDS), ("DEG", DEG_WORDS)):
        if low in vocab:
            return name
    if tok.isdigit():
        return "NUM"
    if tok[:1].isupper():
        return "CAP"
    return "low"


def features(_text: str, ctx: dict | None = None) -> tuple[Counter, dict[str, float]]:
    kind, lines, fields = ctx["kind"], ctx["lines"], ctx["fields"]
    toks = [t for t, _s, _e in tokenize(" ¶ ".join(lines))]
    seq = [_cls(t) for t in toks]
    f: Counter = Counter()
    f[f"kind:{kind}"] += 1
    for n in (1, 2, 3):
        for i in range(len(seq) - n + 1):
            f[f"{kind}:{n}:" + " ".join(seq[i : i + n])] += 1
    first_a, first_b = ("role", "org") if kind == "exp" else ("inst", "deg")
    a, b = fields.get(first_a, ""), fields.get(first_b, "")

    def has(text: str, vocab: set[str]) -> float:
        return float(any(w.strip(".,)(").lower() in vocab for w in text.split()))

    exp = kind == "exp"
    role_like = ROLE_WORDS if exp else INST_WORDS
    other_like = ORG_WORDS if exp else DEG_WORDS
    dense = {
        "two_lines": float(len(lines) > 1),
        "n_tokens": min(len(toks), 30) / 30,
        "n_segments": min(sum(1 for t in toks if t in SEPARATORS or t.lower() == "at"), 6) / 6,
        "role_has_role_word": has(a, role_like),
        "org_has_role_word": has(b, role_like),
        "role_has_org_word": has(a, other_like),
        "org_has_org_word": has(b, other_like),
        "empty_role": float(not a.strip()),
        "empty_org": float(not b.strip()),
        "has_pipe": float(any("|" in ln for ln in lines)),
        "has_dash": float(any(d in ln for ln in lines for d in (" — ", " – ", " - "))),
    }
    for k, v in dense.items():
        f[f"d:{kind}:{k}:{int(v > 0.5)}"] += 1
    return f, dense


class Predictor(LinearTextPredictor):
    @classmethod
    def from_artefact(cls, arrays, meta):
        return cls.from_saved(arrays, meta, feature_fn=features)

    def p_correct(self, kind: str, lines: list[str], fields: dict[str, str]) -> float:
        label, p = self.predict("", {"kind": kind, "lines": lines, "fields": fields})
        return p if label == "correct" else 1.0 - p


CORE = {"exp": ["role", "org"], "edu": ["inst", "deg"]}


def _norm(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", (s or "").lower()).strip()


def is_correct(kind: str, fields: dict[str, str], gold: dict[str, str]) -> bool:
    return all(_norm(fields.get(k, "")) == _norm(gold.get(k, "")) for k in CORE[kind] if k in gold)


def _truth(row: dict) -> dict[str, str]:
    names = {"ROLE": "role", "ORG": "org", "INST": "inst", "DEG": "deg"}
    out: dict[str, str] = {}
    for s, e, tag in row["spans"]:
        if tag in names and names[tag] not in out:
            out[names[tag]] = row["text"][s:e]
    return out


def training_rows(scale: float = 1.0) -> list[dict]:
    """Synthetic entry headers (M9's generator, a different seed); the label is whether the parser's fixed split
    reproduces the generator's known answer."""
    from ml.data_io import train_rows
    from ml.models.m9_entities import rule_fields
    from ml.synth import entries

    rows = []
    for r in entries.generate(max(300, int(9000 * scale)), seed=91):
        kind, lines = r["kind"], [p.strip() for p in r["text"].split("¶")]
        fields = rule_fields(kind, lines)
        gold = _truth(r)
        rows.append(
            {**r, "lines": lines, "fields": fields, "label": "correct" if is_correct(kind, fields, gold) else "wrong"}
        )
    return train_rows("m7", rows)


def train(rows: list[dict], seed: int):
    arrays, meta = fit_linear_text(
        [r["text"] for r in rows],
        {"label": [r["label"] for r in rows]},
        ctxs=[{"kind": r["kind"], "lines": r["lines"], "fields": r["fields"]} for r in rows],
        feature_fn=features,
        dense=DENSE,
        min_df=3,
        C=1.0,
        seed=seed,
    )
    return arrays, {**meta, "version": VERSION, "labels": LABELS}


# --- Rules baseline and evaluation -----------------------------------------------------------------
def rule_confidence(kind: str, fields: dict[str, str]) -> float:
    a, b = (
        (fields.get("role", ""), fields.get("org", ""))
        if kind == "exp"
        else (fields.get("inst", ""), fields.get("deg", ""))
    )

    def has(text: str, vocab: set[str]) -> bool:
        return any(w.strip(".,)(").lower() in vocab for w in text.split())

    if kind == "exp":
        return 0.9 if has(a, ROLE_WORDS) and not has(b, ROLE_WORDS) else 0.3
    return 0.9 if has(a, INST_WORDS) and not has(b, INST_WORDS) else 0.3


def _lines(row: dict) -> list[str]:
    return [p.strip() for p in row["text"].split("¶")]


def evaluate(pred: Predictor, rows: list[dict], threshold: float) -> dict:
    from sklearn.metrics import roc_auc_score

    from ml.models.m9_entities import rule_fields

    parsed = [rule_fields(r["kind"], _lines(r)) for r in rows]
    correct = [int(is_correct(r["kind"], f, r["gold"])) for r, f in zip(rows, parsed, strict=True)]
    base = [rule_confidence(r["kind"], f) for r, f in zip(rows, parsed, strict=True)]
    model = [pred.p_correct(r["kind"], _lines(r), f) for r, f in zip(rows, parsed, strict=True)]
    result, extra = {}, []
    for name, conf in (("rules", base), ("model", model), ("deployed", model)):
        auc = float(roc_auc_score(correct, conf))
        flagged = [i for i, c in enumerate(conf) if c < threshold]
        wrong = [i for i, ok in enumerate(correct) if not ok]
        caught = len(set(flagged) & set(wrong))
        prec = caught / len(flagged) if flagged else 0.0
        rec = caught / len(wrong) if wrong else 0.0
        result[name] = {"accuracy": auc, "macro_f1": auc, "auc": auc, "flag_precision": prec, "flag_recall": rec}
        extra.append(
            f"{name:9} AUC {auc * 100:5.1f}% · entries flagged 'check this' {len(flagged)}/{len(rows)} · "
            f"of the {len(wrong)} wrong parses, caught {rec * 100:4.0f}% · flags that were really wrong {prec * 100:4.0f}%"
        )
    extra.append(f"parser got both core fields right on {sum(correct)}/{len(rows)} test entries")
    result["model_share"] = 1.0
    result["extra_lines"] = extra
    return result


def predict_row(pred: Predictor, row: dict):
    from ml.models.m9_entities import rule_fields

    f = rule_fields(row["kind"], _lines(row))
    return round(pred.p_correct(row["kind"], _lines(row), f), 6), 1.0


def baseline(row: dict) -> str:
    from ml.models.m9_entities import rule_fields

    return str(rule_confidence(row["kind"], rule_fields(row["kind"], _lines(row))))
