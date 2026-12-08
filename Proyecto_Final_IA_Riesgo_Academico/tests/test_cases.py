"""Automated test suite covering data quality, model metrics, representative cases, and edge validation."""

import json
import math
import sys
from pathlib import Path

import pytest

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.predict import REPRESENTATIVE_CASES, load_bundle, predict_student
from src.preprocessing import ALL_FEATURES, CLASS_ORDER, load_dataset


def test_dataset_integrity():
    X, y, df = load_dataset(PROJECT_ROOT / "data" / "data.csv")
    assert df.shape == (4424, 37)
    assert list(X.columns) == ALL_FEATURES
    assert df.isnull().sum().sum() == 0
    assert df.duplicated().sum() == 0
    assert set(y.unique()) == set(CLASS_ORDER)


def test_metrics_summary_exists_and_beats_baseline():
    summary_path = PROJECT_ROOT / "models" / "metrics_summary.json"
    assert summary_path.exists()
    summary = json.loads(summary_path.read_text(encoding="utf-8"))

    by_name = {row["model_name"]: row for row in summary["model_comparison"]}
    dummy_f1 = by_name["Baseline: Dummy (Mayoritaria)"]["test_metrics"]["macro_f1"]
    best_name = summary["best_model_name"]
    best_f1 = by_name[best_name]["test_metrics"]["macro_f1"]
    best_acc = by_name[best_name]["test_metrics"]["accuracy"]

    assert best_f1 > dummy_f1 + 0.40
    assert best_acc > 0.70


@pytest.mark.parametrize("case", REPRESENTATIVE_CASES, ids=[c["id"] for c in REPRESENTATIVE_CASES])
def test_representative_and_edge_cases(case):
    bundle = load_bundle()
    result = predict_student(case["input"], bundle)

    assert result["predicted_class"] == case["expected_class"]
    probs = result["probabilities"]
    assert set(probs.keys()) == set(CLASS_ORDER)
    assert math.isclose(sum(probs.values()), 1.0, rel_tol=1e-4, abs_tol=1e-4)
    assert len(result["top_drivers"]) >= 2
    assert result["risk_level"] in {"ALTO", "MODERADO", "BAJO"}


def test_invalid_inputs_raise_value_error():
    bundle = load_bundle()

    # Grade above 20-point scale
    with pytest.raises(ValueError, match="fuera de rango"):
        predict_student({"Curricular units 1st sem (grade)": 25.0}, bundle)

    # Approved units exceeding enrolled + credited
    with pytest.raises(ValueError, match="no pueden superar"):
        predict_student(
            {
                "Curricular units 1st sem (enrolled)": 4,
                "Curricular units 1st sem (credited)": 0,
                "Curricular units 1st sem (approved)": 6,
            },
            bundle,
        )

    # Non-binary flag
    with pytest.raises(ValueError, match="debe ser 0 o 1"):
        predict_student({"Debtor": 3}, bundle)
