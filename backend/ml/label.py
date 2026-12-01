"""Quick labelling CLI for hand-written or opted-in examples (docs/ML_LABELLING.md).

    python -m ml.label m6 answers.txt --out ml/data/test/m6.jsonl     # one example per line
    python -m ml.label m1 resume.txt --out ml/data/test/m1.jsonl      # one resume per file (keeps context)
    python -m ml.label stats                                          # counts per model/label

Keys: type the number (or first letters) of a label, Enter to accept the
suggestion in [brackets], "s" to skip, "q" to save and quit. Suggestions come
from the current rule-based code so labelling stays fast, but you decide.
Rows are appended with source="hand", split="test" unless --train is given.
"""

from __future__ import annotations

import sys
from collections import Counter
from pathlib import Path

from .config import TEST_DIR
from .data_io import read_jsonl, write_jsonl

LABELS = {
    "m1": [
        "none",
        "summary",
        "experience",
        "education",
        "skills",
        "projects",
        "certifications",
        "awards",
        "volunteering",
        "publications",
        "languages",
        "references",
    ],
    "m2.kind": ["required", "preferred", "responsibility", "other"],
    "m2.category": ["skill", "experience", "education", "soft", "other"],
    "m5": ["weak", "ok", "strong"],
    "m6": ["situation", "task", "action", "result", "none"],
}


def _ask(text: str, labels: list[str], suggestion: str | None) -> str | None:
    opts = "  ".join(f"{i}:{lab}" for i, lab in enumerate(labels))
    while True:
        raw = input(f"\n{text}\n  {opts}  [{suggestion or ''}] > ").strip().lower()
        if raw == "" and suggestion:
            return suggestion
        if raw in ("s", "q"):
            return raw
        if raw.isdigit() and int(raw) < len(labels):
            return labels[int(raw)]
        match = [lab for lab in labels if lab.startswith(raw)]
        if len(match) == 1:
            return match[0]


def _suggest(key: str, text: str) -> str | None:
    try:
        from .evaluate import BASELINES  # rule-based predictions

        return BASELINES[key](text) if key in BASELINES else None
    except Exception:
        return None


def label_file(key: str, src: Path, out: Path, split: str) -> int:
    lines = [ln.rstrip("\n") for ln in src.read_text(encoding="utf-8").splitlines() if ln.strip()]
    existing = read_jsonl(out)
    rows = list(existing)
    for i, text in enumerate(lines):
        if key == "m1":
            ans = _ask(text, LABELS["m1"], _suggest("m1", text))
            extra = {
                "pos": round(i / max(1, len(lines) - 1), 3),
                "prev": lines[i - 1] if i else "",
                "next": lines[i + 1] if i + 1 < len(lines) else "",
                "doc": src.stem,
            }
            if ans in ("s", "q"):
                if ans == "q":
                    break
                continue
            rows.append({"text": text, "label": ans, **extra, "source": "hand", "split": split})
        elif key == "m2":
            kind = _ask(text, LABELS["m2.kind"], None)
            if kind in ("s", "q"):
                if kind == "q":
                    break
                continue
            cat = _ask(text, LABELS["m2.category"], None)
            rows.append({"text": text, "kind": kind, "category": cat, "heading": "", "source": "hand", "split": split})
        else:
            ans = _ask(text, LABELS[key], _suggest(key, text))
            if ans in ("s", "q"):
                if ans == "q":
                    break
                continue
            rows.append({"text": text, "label": ans, "source": "hand", "split": split})
    write_jsonl(out, rows)
    return len(rows) - len(existing)


def stats() -> None:
    for f in sorted(TEST_DIR.glob("*.jsonl")):
        rows = read_jsonl(f)
        field = "label" if rows and "label" in rows[0] else ("kind" if rows and "kind" in rows[0] else None)
        counts = Counter(r.get(field) for r in rows) if field else {}
        print(f"{f.stem}: {len(rows)} rows  " + ", ".join(f"{k}={v}" for k, v in sorted(counts.items())))


def main(argv: list[str]) -> int:
    if not argv or argv[0] == "stats":
        stats()
        return 0
    key, src = argv[0], Path(argv[1])
    out = Path(argv[argv.index("--out") + 1]) if "--out" in argv else TEST_DIR / f"{key}.jsonl"
    added = label_file(key, src, out, "train" if "--train" in argv else "test")
    print(f"Added {added} row(s) to {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
