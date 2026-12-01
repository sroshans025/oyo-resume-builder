# backend/ml — Infyro's in-house models

Training, evaluation and artefacts for the optional models used by AI Resume Builder. Full documentation:
[docs/ML.md](../../docs/ML.md) · measured results: [RESULTS.md](RESULTS.md) · labelling: [docs/ML_LABELLING.md](../../docs/ML_LABELLING.md).

```bash
pip install -r requirements-ml.txt   # training-only dependencies (scikit-learn, SciPy)
python -m ml.train all               # train M1–M13 from scratch (deterministic)
python -m ml.evaluate                # compare with the rules; exit 1 if a gate fails
```

Then enable at runtime with `ML_ENABLED=1` (and `ML_MODELS=gated`, the default, to load only models that passed).
Runtime inference uses NumPy only. Missing, corrupt or ungated artefacts fall back to the rules automatically.
