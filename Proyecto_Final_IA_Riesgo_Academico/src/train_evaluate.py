"""Reproducible training, baseline comparison, unseen-test evaluation, and chart generation."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any, Dict, List

import joblib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.dummy import DummyClassifier
from sklearn.ensemble import HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.inspection import permutation_importance
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.model_selection import StratifiedKFold, cross_validate, train_test_split
from sklearn.pipeline import Pipeline
from sklearn.tree import DecisionTreeClassifier

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.preprocessing import (
    ALL_FEATURES,
    CLASS_ORDER,
    FEATURE_LABELS_ES,
    build_preprocessor,
    compute_default_profile,
    load_dataset,
)

RANDOM_SEED = 42
DATA_PATH = PROJECT_ROOT / "data" / "data.csv"
MODELS_DIR = PROJECT_ROOT / "models"
FIGURES_DIR = PROJECT_ROOT / "reports" / "figures"


def build_candidate_models() -> Dict[str, Pipeline]:
    """Return baseline and advanced model pipelines."""
    return {
        "Baseline: Dummy (Mayoritaria)": Pipeline([
            ("prep", build_preprocessor(scale_numeric=False, onehot_nominal=False)),
            ("clf", DummyClassifier(strategy="most_frequent", random_state=RANDOM_SEED)),
        ]),
        "Baseline: Árbol de Decisión (prof=5)": Pipeline([
            ("prep", build_preprocessor(scale_numeric=False, onehot_nominal=True)),
            ("clf", DecisionTreeClassifier(max_depth=5, random_state=RANDOM_SEED)),
        ]),
        "Baseline: Regresión Logística": Pipeline([
            ("prep", build_preprocessor(scale_numeric=True, onehot_nominal=True)),
            ("clf", LogisticRegression(max_iter=1500, random_state=RANDOM_SEED)),
        ]),
        "Random Forest (200 árboles)": Pipeline([
            ("prep", build_preprocessor(scale_numeric=False, onehot_nominal=True)),
            ("clf", RandomForestClassifier(
                n_estimators=200,
                min_samples_leaf=2,
                random_state=RANDOM_SEED,
                n_jobs=1,
            )),
        ]),
        "HistGradientBoosting": Pipeline([
            ("prep", build_preprocessor(scale_numeric=False, onehot_nominal=True)),
            ("clf", HistGradientBoostingClassifier(
                max_iter=250,
                learning_rate=0.06,
                max_leaf_nodes=31,
                min_samples_leaf=20,
                random_state=RANDOM_SEED,
            )),
        ]),
    }


def compute_metrics(y_true: pd.Series, y_pred: np.ndarray, y_proba: np.ndarray | None) -> Dict[str, Any]:
    """Compute standardized classification metrics."""
    metrics: Dict[str, Any] = {
        "accuracy": float(accuracy_score(y_true, y_pred)),
        "macro_precision": float(precision_score(y_true, y_pred, average="macro", zero_division=0)),
        "macro_recall": float(recall_score(y_true, y_pred, average="macro", zero_division=0)),
        "macro_f1": float(f1_score(y_true, y_pred, average="macro", zero_division=0)),
        "weighted_f1": float(f1_score(y_true, y_pred, average="weighted", zero_division=0)),
    }
    if y_proba is not None:
        try:
            metrics["roc_auc_ovr_macro"] = float(
                roc_auc_score(y_true, y_proba, multi_class="ovr", average="macro", labels=CLASS_ORDER)
            )
        except ValueError:
            metrics["roc_auc_ovr_macro"] = None
    else:
        metrics["roc_auc_ovr_macro"] = None
    return metrics


def plot_class_distribution(y: pd.Series, out_path: Path) -> None:
    """Save bar chart of dataset target class counts."""
    counts = y.value_counts().reindex(CLASS_ORDER)
    colors = ["#D9534F", "#F0AD4E", "#2E8B57"]
    labels_es = ["Deserción\n(Dropout)", "Inscrito\n(Enrolled)", "Graduado\n(Graduate)"]

    fig, ax = plt.subplots(figsize=(7.5, 4.5), dpi=180)
    bars = ax.bar(labels_es, counts.values, color=colors, width=0.55, edgecolor="#222222", linewidth=0.6)
    total = len(y)
    for bar, val in zip(bars, counts.values):
        pct = 100.0 * val / total
        ax.text(
            bar.get_x() + bar.get_width() / 2,
            bar.get_height() + 45,
            f"{val:,} ({pct:.1f}%)",
            ha="center",
            va="bottom",
            fontsize=10,
            fontweight="bold",
        )
    ax.set_ylim(0, max(counts.values) * 1.18)
    ax.set_ylabel("Número de estudiantes")
    ax.set_title("Distribución de Clases en el Conjunto Real (UCI ID 697, n = 4,424)", fontweight="bold", pad=12)
    ax.grid(axis="y", linestyle="--", alpha=0.35)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    plt.tight_layout()
    fig.savefig(out_path, dpi=180)
    plt.close(fig)


def plot_model_comparison(results: List[Dict[str, Any]], out_path: Path) -> None:
    """Save grouped bar chart comparing CV and Test Macro-F1 & Test Accuracy."""
    names = [r["model_name"].replace("Baseline: ", "Base: ") for r in results]
    cv_f1 = [r["cv_macro_f1_mean"] * 100 for r in results]
    test_f1 = [r["test_metrics"]["macro_f1"] * 100 for r in results]
    test_acc = [r["test_metrics"]["accuracy"] * 100 for r in results]

    x = np.arange(len(names))
    w = 0.25
    fig, ax = plt.subplots(figsize=(9.5, 5.0), dpi=180)
    b1 = ax.bar(x - w, cv_f1, width=w, label="CV 5-Fold Macro-F1 (Train)", color="#5B8DB8")
    b2 = ax.bar(x, test_f1, width=w, label="Macro-F1 (Test no visto)", color="#1F4E78")
    b3 = ax.bar(x + w, test_acc, width=w, label="Exactitud / Accuracy (Test)", color="#2E8B57")

    for bars in (b1, b2, b3):
        for bar in bars:
            h = bar.get_height()
            ax.text(bar.get_x() + bar.get_width() / 2, h + 1.0, f"{h:.1f}%", ha="center", va="bottom", fontsize=7.5)

    ax.set_xticks(x)
    ax.set_xticklabels(names, rotation=15, ha="right", fontsize=8.5)
    ax.set_ylim(0, 95)
    ax.set_ylabel("Porcentaje (%)")
    ax.set_title("Comparación de Líneas Base vs. Modelos Avanzados (CV y Test No Visto)", fontweight="bold", pad=12)
    ax.legend(loc="upper left", frameon=True, fontsize=8.5)
    ax.grid(axis="y", linestyle="--", alpha=0.35)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    plt.tight_layout()
    fig.savefig(out_path, dpi=180)
    plt.close(fig)


def plot_confusion_matrix(cm: np.ndarray, out_path: Path, model_name: str) -> None:
    """Save annotated confusion matrix heatmap with counts and row percentages."""
    cm_norm = cm.astype(float) / cm.sum(axis=1, keepdims=True)
    fig, ax = plt.subplots(figsize=(6.8, 5.4), dpi=180)
    im = ax.imshow(cm_norm, cmap="Blues", vmin=0.0, vmax=1.0)
    plt.colorbar(im, ax=ax, fraction=0.046, pad=0.04, label="Proporción por clase real")

    tick_labels = ["Dropout\n(Deserción)", "Enrolled\n(Inscrito)", "Graduate\n(Graduado)"]
    ax.set_xticks(np.arange(len(CLASS_ORDER)))
    ax.set_yticks(np.arange(len(CLASS_ORDER)))
    ax.set_xticklabels(tick_labels, fontsize=9.5)
    ax.set_yticklabels(tick_labels, fontsize=9.5)
    ax.set_xlabel("Predicción del modelo", fontweight="bold", labelpad=8)
    ax.set_ylabel("Valor real (etiqueta verdadera)", fontweight="bold", labelpad=8)
    ax.set_title(f"Matriz de Confusión en Prueba No Vista (n = {cm.sum()})\n{model_name}", fontweight="bold", pad=12)

    for i in range(cm.shape[0]):
        for j in range(cm.shape[1]):
            val = cm[i, j]
            pct = cm_norm[i, j] * 100
            color = "white" if cm_norm[i, j] > 0.55 else "#111111"
            ax.text(j, i, f"{val}\n({pct:.1f}%)", ha="center", va="center", color=color, fontsize=10, fontweight="bold")

    plt.tight_layout()
    fig.savefig(out_path, dpi=180)
    plt.close(fig)


def plot_feature_importance(importances: List[Dict[str, Any]], out_path: Path) -> None:
    """Save horizontal bar chart of top 12 permutation importances on unseen test data."""
    top = importances[:12][::-1]
    labels = [item["label_es"] for item in top]
    vals = [item["importance_mean"] for item in top]
    errs = [item["importance_std"] for item in top]

    fig, ax = plt.subplots(figsize=(8.8, 5.2), dpi=180)
    y_pos = np.arange(len(labels))
    ax.barh(y_pos, vals, xerr=errs, color="#2B6CB0", edgecolor="#1A365D", alpha=0.9, capsize=3)
    ax.set_yticks(y_pos)
    ax.set_yticklabels(labels, fontsize=8.8)
    ax.set_xlabel("Caída promedio en Macro-F1 al permutar la variable (Test no visto)")
    ax.set_title("Top 12 Variables Más Influyentes (Importancia por Permutación)", fontweight="bold", pad=12)
    ax.grid(axis="x", linestyle="--", alpha=0.35)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    plt.tight_layout()
    fig.savefig(out_path, dpi=180)
    plt.close(fig)


def plot_fairness_audit(fairness_rows: List[Dict[str, Any]], out_path: Path) -> None:
    """Save grouped bar chart for subgroup fairness audit."""
    groups = [r["subgroup"] for r in fairness_rows]
    acc = [r["accuracy"] * 100 for r in fairness_rows]
    f1 = [r["macro_f1"] * 100 for r in fairness_rows]
    rec_drop = [r["dropout_recall"] * 100 for r in fairness_rows]

    x = np.arange(len(groups))
    w = 0.25
    fig, ax = plt.subplots(figsize=(8.6, 4.8), dpi=180)
    b1 = ax.bar(x - w, acc, width=w, label="Exactitud (Accuracy)", color="#4A90E2")
    b2 = ax.bar(x, f1, width=w, label="Macro-F1", color="#2E8B57")
    b3 = ax.bar(x + w, rec_drop, width=w, label="Recall en Deserción (Dropout)", color="#D9534F")

    for bars in (b1, b2, b3):
        for bar in bars:
            h = bar.get_height()
            ax.text(bar.get_x() + bar.get_width() / 2, h + 1.0, f"{h:.1f}%", ha="center", va="bottom", fontsize=7.8)

    ax.set_xticks(x)
    ax.set_xticklabels(groups, fontsize=9)
    ax.set_ylim(0, 100)
    ax.set_ylabel("Porcentaje (%)")
    ax.set_title("Auditoría de Sesgo y Equidad por Subgrupos (Conjunto de Prueba No Visto)", fontweight="bold", pad=12)
    ax.legend(loc="upper right", fontsize=8.5)
    ax.grid(axis="y", linestyle="--", alpha=0.35)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    plt.tight_layout()
    fig.savefig(out_path, dpi=180)
    plt.close(fig)


def run_first_semester_ablation(
    X_train: pd.DataFrame, y_train: pd.Series, X_test: pd.DataFrame, y_test: pd.Series
) -> Dict[str, Any]:
    """Evaluate early-warning performance using only admission + 1st semester features (excluding 2nd sem)."""
    early_cols = [c for c in ALL_FEATURES if "2nd sem" not in c]
    from sklearn.compose import ColumnTransformer
    from sklearn.preprocessing import OneHotEncoder
    from src.preprocessing import BINARY_COLS, NOMINAL_COLS

    early_num = [c for c in early_cols if c not in NOMINAL_COLS and c not in BINARY_COLS]
    prep = ColumnTransformer([
        ("nominal", OneHotEncoder(handle_unknown="ignore", sparse_output=False), NOMINAL_COLS),
        ("binary", "passthrough", BINARY_COLS),
        ("numeric", "passthrough", early_num),
    ])
    pipe = Pipeline([
        ("prep", prep),
        ("clf", HistGradientBoostingClassifier(
            max_iter=200, learning_rate=0.06, max_leaf_nodes=31, min_samples_leaf=20, random_state=RANDOM_SEED
        )),
    ])
    pipe.fit(X_train[early_cols], y_train)
    pred = pipe.predict(X_test[early_cols])
    proba = pipe.predict_proba(X_test[early_cols])
    # Ensure column order matches CLASS_ORDER
    clf_classes = list(pipe.named_steps["clf"].classes_)
    col_idx = [clf_classes.index(c) for c in CLASS_ORDER]
    proba = proba[:, col_idx]
    metrics = compute_metrics(y_test, pred, proba)
    dropout_rec = float(recall_score(y_test, pred, labels=["Dropout"], average=None, zero_division=0)[0])
    metrics["dropout_recall"] = dropout_rec
    metrics["num_features"] = len(early_cols)
    return metrics


def train_and_evaluate() -> Dict[str, Any]:
    """Run full reproducible experiment pipeline and persist artifacts."""
    MODELS_DIR.mkdir(parents=True, exist_ok=True)
    FIGURES_DIR.mkdir(parents=True, exist_ok=True)

    X, y, full_df = load_dataset(DATA_PATH)
    plot_class_distribution(y, FIGURES_DIR / "01_distribucion_clases.png")

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.20, stratify=y, random_state=RANDOM_SEED
    )

    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=RANDOM_SEED)
    candidates = build_candidate_models()
    comparison_results: List[Dict[str, Any]] = []
    fitted_models: Dict[str, Pipeline] = {}

    for name, pipe in candidates.items():
        print(f"Evaluating model: {name}...", flush=True)
        cv_scores = cross_validate(
            pipe,
            X_train,
            y_train,
            cv=cv,
            scoring={"accuracy": "accuracy", "macro_f1": "f1_macro"},
            n_jobs=1,
        )
        pipe.fit(X_train, y_train)
        fitted_models[name] = pipe

        y_pred = pipe.predict(X_test)
        y_proba = None
        if hasattr(pipe, "predict_proba"):
            raw_proba = pipe.predict_proba(X_test)
            clf_classes = list(pipe.named_steps["clf"].classes_)
            col_idx = [clf_classes.index(c) for c in CLASS_ORDER]
            y_proba = raw_proba[:, col_idx]

        test_metrics = compute_metrics(y_test, y_pred, y_proba)
        comparison_results.append({
            "model_name": name,
            "cv_accuracy_mean": float(cv_scores["test_accuracy"].mean()),
            "cv_accuracy_std": float(cv_scores["test_accuracy"].std()),
            "cv_macro_f1_mean": float(cv_scores["test_macro_f1"].mean()),
            "cv_macro_f1_std": float(cv_scores["test_macro_f1"].std()),
            "test_metrics": test_metrics,
        })

    # Select best model strictly by 5-fold CV Macro-F1 on training set (no test leakage)
    best_entry = max(comparison_results, key=lambda r: r["cv_macro_f1_mean"])
    best_name = best_entry["model_name"]
    best_pipe = fitted_models[best_name]

    y_test_pred = best_pipe.predict(X_test)
    cm = confusion_matrix(y_test, y_test_pred, labels=CLASS_ORDER)
    cls_report = classification_report(y_test, y_test_pred, labels=CLASS_ORDER, output_dict=True, zero_division=0)

    print(f"Computing permutation importance for {best_name}...", flush=True)
    perm = permutation_importance(
        best_pipe,
        X_test,
        y_test,
        scoring="f1_macro",
        n_repeats=5,
        random_state=RANDOM_SEED,
        n_jobs=1,
    )
    importances: List[Dict[str, Any]] = []
    for idx, feat in enumerate(ALL_FEATURES):
        importances.append({
            "feature": feat,
            "label_es": FEATURE_LABELS_ES.get(feat, feat),
            "importance_mean": float(perm.importances_mean[idx]),
            "importance_std": float(perm.importances_std[idx]),
        })
    importances.sort(key=lambda d: d["importance_mean"], reverse=True)

    # Subgroup fairness audit on unseen test set
    fairness_specs = [
        ("Género: Femenino (0)", X_test["Gender"] == 0),
        ("Género: Masculino (1)", X_test["Gender"] == 1),
        ("Sin beca (0)", X_test["Scholarship holder"] == 0),
        ("Con beca (1)", X_test["Scholarship holder"] == 1),
    ]
    fairness_rows: List[Dict[str, Any]] = []
    for label, mask in fairness_specs:
        sub_y = y_test[mask]
        sub_pred = y_test_pred[mask.to_numpy()]
        dropout_rec = float(recall_score(sub_y, sub_pred, labels=["Dropout"], average=None, zero_division=0)[0])
        fairness_rows.append({
            "subgroup": label,
            "n_test": int(mask.sum()),
            "accuracy": float(accuracy_score(sub_y, sub_pred)),
            "macro_f1": float(f1_score(sub_y, sub_pred, average="macro", zero_division=0)),
            "dropout_recall": dropout_rec,
        })

    # Secondary ablation: 1st-semester-only early warning
    early_ablation = run_first_semester_ablation(X_train, y_train, X_test, y_test)

    # Generate all visual artifacts
    plot_model_comparison(comparison_results, FIGURES_DIR / "02_comparacion_modelos.png")
    plot_confusion_matrix(cm, FIGURES_DIR / "03_matriz_confusion.png", best_name)
    plot_feature_importance(importances, FIGURES_DIR / "04_importancia_variables.png")
    plot_fairness_audit(fairness_rows, FIGURES_DIR / "05_auditoria_equidad.png")

    # Compute reference class medians for local explainability in prototype
    class_medians: Dict[str, Dict[str, float]] = {}
    for cls in CLASS_ORDER:
        sub = full_df[full_df["Target"] == cls]
        class_medians[cls] = {col: float(sub[col].median()) for col in ALL_FEATURES}

    default_profile = compute_default_profile(X_train)

    summary = {
        "random_seed": RANDOM_SEED,
        "dataset": {
            "rows": int(len(full_df)),
            "features": len(ALL_FEATURES),
            "train_rows": int(len(X_train)),
            "test_rows": int(len(X_test)),
            "class_counts": {k: int(v) for k, v in y.value_counts().reindex(CLASS_ORDER).items()},
            "train_class_counts": {k: int(v) for k, v in y_train.value_counts().reindex(CLASS_ORDER).items()},
            "test_class_counts": {k: int(v) for k, v in y_test.value_counts().reindex(CLASS_ORDER).items()},
        },
        "best_model_name": best_name,
        "model_comparison": comparison_results,
        "best_classification_report": cls_report,
        "confusion_matrix": {"labels": CLASS_ORDER, "matrix": cm.tolist()},
        "top_importances": importances[:15],
        "fairness_audit": fairness_rows,
        "early_warning_1st_sem_ablation": early_ablation,
    }

    with open(MODELS_DIR / "metrics_summary.json", "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2, ensure_ascii=False)

    bundle = {
        "pipeline": best_pipe,
        "best_model_name": best_name,
        "class_order": CLASS_ORDER,
        "features": ALL_FEATURES,
        "default_profile": default_profile,
        "class_medians": class_medians,
        "top_importances": importances[:15],
        "summary": summary,
    }
    joblib.dump(bundle, MODELS_DIR / "model_bundle.joblib")
    return summary


if __name__ == "__main__":
    result = train_and_evaluate()
    print(f"Best model (by 5-fold CV Macro-F1): {result['best_model_name']}")
    for row in result["model_comparison"]:
        tm = row["test_metrics"]
        print(
            f" - {row['model_name']}: CV F1={row['cv_macro_f1_mean']:.4f} | "
            f"Test Acc={tm['accuracy']:.4f}, Macro-F1={tm['macro_f1']:.4f}, AUC={tm['roc_auc_ovr_macro']}"
        )
