"""One module per model. Each exposes `Predictor.from_artefact(arrays, meta)`
(NumPy-only inference) and `train(...)` (scikit-learn, imported lazily)."""

PREDICTORS = {
    "m1": "ml.models.m1_section",
    "m2": "ml.models.m2_requirement",
    "m3": "ml.models.m3_skill_tagger",
    "m4": "ml.models.m4_embeddings",
    "m5": "ml.models.m5_bullet",
    "m6": "ml.models.m6_star",
    "m7": "ml.models.m7_parse_confidence",
}
