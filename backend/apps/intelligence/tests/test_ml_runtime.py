"""ml_runtime: loading, checksum verification, gating, thresholds and fallback."""

import json

import numpy as np
import pytest

from apps.intelligence import ml_runtime
from ml import registry
from ml.features import TextVectorizer, ngram_features
from ml.models import PREDICTORS
from ml.models.linear_text import LinearTextPredictor


class Predictor(LinearTextPredictor):
    """Toy predictor used only by these tests."""

    @classmethod
    def from_artefact(cls, arrays, meta):
        return cls.from_saved(arrays, meta)


def toy_artefact(root, gate_passed=True, version="0.0.1"):
    """Two-class model: 'experience' if the text contains 'experience', else 'none'."""
    vec = TextVectorizer().fit([ngram_features("experience"), ngram_features("hello world")], min_df=1)
    coef = np.zeros((2, vec.size), dtype=np.float32)
    j = vec.vocab["w1:experience"]
    coef[0, j], coef[1, j] = -40.0, 40.0  # classes: none, experience
    return registry.save(
        "section_classifier",
        {**vec.to_arrays(), "label.coef": coef, "label.intercept": np.array([1.0, -1.0], dtype=np.float32)},
        {
            **vec.to_meta(),
            "heads": {"label": ["none", "experience"]},
            "version": version,
            "gate": {"passed": gate_passed},
        },
        root,
    )


@pytest.fixture
def ml_on(settings, tmp_path, monkeypatch):
    settings.ML_ENABLED = True
    settings.ML_MODELS = "gated"
    settings.ML_ARTEFACT_DIR = str(tmp_path)
    monkeypatch.setitem(PREDICTORS, "m1", __name__)
    ml_runtime.reset()
    yield tmp_path
    ml_runtime.reset()


def test_disabled_by_default_returns_none(settings, tmp_path):
    settings.ML_ENABLED = False
    ml_runtime.reset()
    toy_artefact(tmp_path)
    assert ml_runtime.predictor("m1") is None


def test_loads_and_predicts_with_confidence(ml_on):
    toy_artefact(ml_on)
    p = ml_runtime.predictor("m1")
    assert p is not None
    label, conf = p.predict("Work Experience")
    assert label == "experience" and conf > 0.99
    assert p.predict("Hello there")[0] == "none"
    assert ml_runtime.versions() == {"m1": "0.0.1"}
    assert ml_runtime.decision("m1", conf).as_dict()["engine"] == "model"


def test_missing_artefact_falls_back(ml_on):
    assert ml_runtime.predictor("m1") is None
    assert ml_runtime.versions() == {}


def test_corrupt_or_tampered_artefact_is_rejected(ml_on):
    toy_artefact(ml_on)
    arr = ml_on / "section_classifier" / "arrays.npz"
    arr.write_bytes(arr.read_bytes()[:-20] + b"x" * 20)
    assert ml_runtime.predictor("m1") is None
    with pytest.raises(registry.ArtefactError, match="checksum"):
        registry.load("section_classifier", ml_on)


def test_bad_meta_and_shape_mismatch_fall_back(ml_on):
    toy_artefact(ml_on)
    meta_file = ml_on / "section_classifier" / "meta.json"
    meta = json.loads(meta_file.read_text())
    meta["vocab"] = meta["vocab"][:-1]  # vocabulary no longer matches the coefficient width
    meta_file.write_text(json.dumps(meta))
    assert ml_runtime.predictor("m1") is None
    meta_file.write_text("{not json")
    ml_runtime.reset()
    assert ml_runtime.predictor("m1") is None


def test_ungated_model_is_skipped_unless_listed_explicitly(ml_on, settings):
    toy_artefact(ml_on, gate_passed=False)
    assert ml_runtime.predictor("m1") is None
    settings.ML_MODELS = "m1"
    ml_runtime.reset()
    assert ml_runtime.predictor("m1") is not None
    settings.ML_MODELS = "m2"
    ml_runtime.reset()
    assert ml_runtime.predictor("m1") is None


def test_thresholds_come_from_settings(settings):
    settings.ML_THRESHOLDS = {"m1": 0.9}
    assert ml_runtime.threshold("m1") == 0.9
    assert ml_runtime.threshold("m6") == ml_runtime.DEFAULT_THRESHOLDS["m6"]


def test_safe_call_swallows_prediction_errors(ml_on):
    toy_artefact(ml_on)
    assert ml_runtime.safe_call("m1", lambda p: p.predict(None)) is not None  # None text is tolerated
    assert ml_runtime.safe_call("m1", lambda p: 1 / 0) is None


def test_artefacts_are_deterministic(tmp_path):
    a = toy_artefact(tmp_path / "a")
    b = toy_artefact(tmp_path / "b")
    assert a["sha256"] == b["sha256"]


def test_runtime_never_imports_sklearn():
    import subprocess
    import sys

    code = (
        "import sys, ml.features, ml.registry, ml.models.linear_text; "
        "sys.exit(1 if any(m.startswith('sklearn') for m in sys.modules) else 0)"
    )
    assert subprocess.run([sys.executable, "-c", code], check=False).returncode == 0
