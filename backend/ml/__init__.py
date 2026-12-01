"""Infyro's in-house ML models.

Everything here is trained from scratch on our own (synthetic, hand-written or
explicitly opted-in) data. Training uses scikit-learn (requirements-ml.txt);
inference uses only NumPy, reading versioned, checksummed artefacts. No
pretrained weights, downloaded embeddings or external AI services are used.
See docs/ML.md.
"""
