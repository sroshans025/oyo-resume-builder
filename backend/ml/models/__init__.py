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
    "m8": "ml.models.m8_spelling",
    "m9": "ml.models.m9_entities",
    "m10": "ml.models.m10_evidence",
    "m11": "ml.models.m11_rewrite",
    "m12": "ml.models.m12_specificity",
    "m13": "ml.models.m13_role_level",
}
