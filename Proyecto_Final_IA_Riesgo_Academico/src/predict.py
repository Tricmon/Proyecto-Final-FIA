"""Inference, local explainability, and representative test cases for SIAT-IA."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any, Dict, List

import joblib
import numpy as np

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.preprocessing import CLASS_ORDER, FEATURE_LABELS_ES, validate_and_complete_record

BUNDLE_PATH = PROJECT_ROOT / "models" / "model_bundle.joblib"

# Representative & edge cases required by the project specification (>= 3 cases + boundary)
REPRESENTATIVE_CASES: List[Dict[str, Any]] = [
    {
        "id": "caso_1_exito",
        "title": "Caso 1 (Representativo): Trayectoria sólida hacia Graduación",
        "description": "Estudiante regular diurno, colegiatura al corriente, aprueba 6/6 materias en ambos semestres con promedio 15.2/20.",
        "expected_class": "Graduate",
        "input": {
            "Daytime/evening attendance": 1,
            "Admission grade": 148.0,
            "Previous qualification (grade)": 152.0,
            "Age at enrollment": 19,
            "Scholarship holder": 1,
            "Tuition fees up to date": 1,
            "Debtor": 0,
            "Curricular units 1st sem (enrolled)": 6,
            "Curricular units 1st sem (evaluations)": 6,
            "Curricular units 1st sem (approved)": 6,
            "Curricular units 1st sem (grade)": 15.0,
            "Curricular units 2nd sem (enrolled)": 6,
            "Curricular units 2nd sem (evaluations)": 6,
            "Curricular units 2nd sem (approved)": 6,
            "Curricular units 2nd sem (grade)": 15.4,
        },
    },
    {
        "id": "caso_2_alto_riesgo",
        "title": "Caso 2 (Representativo): Alto riesgo de deserción temprana",
        "description": "Estudiante con adeudo financiero, colegiatura vencida, 0 materias aprobadas en 1.º y 2.º semestre.",
        "expected_class": "Dropout",
        "input": {
            "Daytime/evening attendance": 1,
            "Admission grade": 115.0,
            "Previous qualification (grade)": 118.0,
            "Age at enrollment": 24,
            "Scholarship holder": 0,
            "Tuition fees up to date": 0,
            "Debtor": 1,
            "Curricular units 1st sem (enrolled)": 6,
            "Curricular units 1st sem (evaluations)": 4,
            "Curricular units 1st sem (approved)": 0,
            "Curricular units 1st sem (grade)": 0.0,
            "Curricular units 2nd sem (enrolled)": 6,
            "Curricular units 2nd sem (evaluations)": 2,
            "Curricular units 2nd sem (approved)": 0,
            "Curricular units 2nd sem (grade)": 0.0,
        },
    },
    {
        "id": "caso_3_intermedio",
        "title": "Caso 3 (Frontera / Intermedio): Avance parcial con rezago moderado",
        "description": "Estudiante inscrito que aprueba parcialmente (4/6 y 3/6 materias) con promedio cercano a 11.4/20; requiere seguimiento.",
        "expected_class": "Enrolled",
        "input": {
            "Daytime/evening attendance": 1,
            "Admission grade": 124.0,
            "Previous qualification (grade)": 128.0,
            "Age at enrollment": 20,
            "Scholarship holder": 0,
            "Tuition fees up to date": 1,
            "Debtor": 0,
            "Curricular units 1st sem (enrolled)": 6,
            "Curricular units 1st sem (evaluations)": 8,
            "Curricular units 1st sem (approved)": 4,
            "Curricular units 1st sem (grade)": 11.5,
            "Curricular units 2nd sem (enrolled)": 6,
            "Curricular units 2nd sem (evaluations)": 8,
            "Curricular units 2nd sem (approved)": 3,
            "Curricular units 2nd sem (grade)": 11.3,
        },
    },
    {
        "id": "caso_4_limite",
        "title": "Caso 4 (Caso Límite): Cero materias inscritas / ingreso atípico (edad 55)",
        "description": "Caso extremo en los límites del dominio (0 materias inscritas/evaluadas, edad 55, colegiatura vencida) para verificar estabilidad.",
        "expected_class": "Dropout",
        "input": {
            "Daytime/evening attendance": 0,
            "Admission grade": 100.0,
            "Previous qualification (grade)": 100.0,
            "Age at enrollment": 55,
            "Scholarship holder": 0,
            "Tuition fees up to date": 0,
            "Debtor": 1,
            "Curricular units 1st sem (enrolled)": 0,
            "Curricular units 1st sem (evaluations)": 0,
            "Curricular units 1st sem (approved)": 0,
            "Curricular units 1st sem (grade)": 0.0,
            "Curricular units 2nd sem (enrolled)": 0,
            "Curricular units 2nd sem (evaluations)": 0,
            "Curricular units 2nd sem (approved)": 0,
            "Curricular units 2nd sem (grade)": 0.0,
        },
    },
]


def load_bundle(bundle_path: Path = BUNDLE_PATH) -> Dict[str, Any]:
    """Load persisted model bundle."""
    if not bundle_path.exists():
        raise FileNotFoundError(
            f"No se encontró el modelo entrenado en {bundle_path}. Ejecute primero src/train_evaluate.py."
        )
    return joblib.load(bundle_path)


def explain_prediction(record_row: Dict[str, Any], bundle: Dict[str, Any], predicted_class: str) -> List[Dict[str, str]]:
    """Build transparent human-readable drivers comparing student values against Dropout/Graduate medians."""
    drivers: List[Dict[str, str]] = []
    grad_med = bundle["class_medians"]["Graduate"]
    drop_med = bundle["class_medians"]["Dropout"]

    # 1. Approval progress 2nd and 1st semester
    for sem, label in [("2nd sem", "2.º semestre"), ("1st sem", "1.º semestre")]:
        enr = float(record_row[f"Curricular units {sem} (enrolled)"])
        app = float(record_row[f"Curricular units {sem} (approved)"])
        grd = float(record_row[f"Curricular units {sem} (grade)"])
        ratio = (app / enr * 100.0) if enr > 0 else 0.0
        if enr == 0:
            drivers.append({
                "factor": f"Carga académica ({label})",
                "detail": "0 materias inscritas en el periodo (registro extremo / sin carga activa).",
                "impact": "Riesgo",
            })
        elif ratio >= 80 and grd >= 12.0:
            drivers.append({
                "factor": f"Rendimiento en {label}",
                "detail": f"{int(app)}/{int(enr)} materias aprobadas ({ratio:.0f}%), promedio {grd:.1f}/20 (similar a mediana Graduate: {grad_med[f'Curricular units {sem} (grade)']:.1f}).",
                "impact": "Favorable",
            })
        elif ratio < 50 or grd < 10.0:
            drivers.append({
                "factor": f"Rendimiento en {label}",
                "detail": f"Solo {int(app)}/{int(enr)} materias aprobadas ({ratio:.0f}%), promedio {grd:.1f}/20 (cercano a patrón Dropout).",
                "impact": "Riesgo",
            })
        else:
            drivers.append({
                "factor": f"Rendimiento en {label}",
                "detail": f"Aprobación intermedia ({int(app)}/{int(enr)}, promedio {grd:.1f}/20); zona de seguimiento.",
                "impact": "Mixto",
            })

    # 2. Financial status
    tuition_ok = int(record_row["Tuition fees up to date"]) == 1
    debtor = int(record_row["Debtor"]) == 1
    if not tuition_ok or debtor:
        drivers.append({
            "factor": "Situación financiera",
            "detail": f"Colegiatura al corriente={'Sí' if tuition_ok else 'No'}, Adeudo={'Sí' if debtor else 'No'} (factor crítico asociado a deserción).",
            "impact": "Riesgo",
        })
    else:
        drivers.append({
            "factor": "Situación financiera",
            "detail": "Colegiatura al corriente y sin adeudos registrados.",
            "impact": "Favorable",
        })

    # 3. Scholarship & Age context
    if int(record_row["Scholarship holder"]) == 1:
        drivers.append({
            "factor": "Apoyo económico (Beca)",
            "detail": "Cuenta con beca activa (históricamente correlacionada con mayor retención).",
            "impact": "Favorable",
        })
    age = float(record_row["Age at enrollment"])
    if age >= 25:
        drivers.append({
            "factor": "Edad al ingreso",
            "detail": f"{int(age)} años al ingreso (mediana Dropout={drop_med['Age at enrollment']:.0f} vs Graduate={grad_med['Age at enrollment']:.0f}).",
            "impact": "Riesgo",
        })

    return drivers[:5]


def get_recommendation(predicted_class: str, dropout_prob: float) -> Dict[str, str]:
    """Map model output to a human-in-the-loop institutional action."""
    if predicted_class == "Dropout" or dropout_prob >= 0.50:
        return {
            "risk_level": "ALTO",
            "action": "Prioridad alta: canalizar con tutor académico y apoyo financiero/psicopedagógico antes de cierre de semestre. Decisión sujeta a revisión humana.",
        }
    if predicted_class == "Enrolled" or dropout_prob >= 0.25:
        return {
            "risk_level": "MODERADO",
            "action": "Seguimiento preventivo: programar asesoría académica focalizada en materias no aprobadas y verificar continuidad de inscripción.",
        }
    return {
        "risk_level": "BAJO",
        "action": "Trayectoria estable: mantener seguimiento estándar y reforzar opciones de desarrollo académico.",
    }


def predict_student(payload: Dict[str, Any], bundle: Dict[str, Any] | None = None) -> Dict[str, Any]:
    """Validate input, run inference pipeline, and return prediction + probabilities + explanation."""
    if bundle is None:
        bundle = load_bundle()

    df_row = validate_and_complete_record(payload, bundle["default_profile"])
    pipe = bundle["pipeline"]
    raw_proba = pipe.predict_proba(df_row)[0]
    clf_classes = list(pipe.named_steps["clf"].classes_)
    probs = {cls: float(raw_proba[clf_classes.index(cls)]) for cls in CLASS_ORDER}
    predicted_class = max(probs, key=probs.get)

    record_dict = df_row.iloc[0].to_dict()
    drivers = explain_prediction(record_dict, bundle, predicted_class)
    rec = get_recommendation(predicted_class, probs["Dropout"])

    return {
        "predicted_class": predicted_class,
        "probabilities": probs,
        "risk_level": rec["risk_level"],
        "recommended_action": rec["action"],
        "top_drivers": drivers,
        "model_used": bundle["best_model_name"],
        "completed_input": {FEATURE_LABELS_ES.get(k, k): v for k, v in record_dict.items()},
    }


if __name__ == "__main__":
    loaded_bundle = load_bundle()
    print(f"=== Demostración de Casos Representativos ({loaded_bundle['best_model_name']}) ===")
    for case in REPRESENTATIVE_CASES:
        res = predict_student(case["input"], loaded_bundle)
        print(f"\n[{case['title']}]")
        print(f"  Esperado: {case['expected_class']} | Predicho: {res['predicted_class']} (Riesgo: {res['risk_level']})")
        print(f"  Probabilidades: {json.dumps({k: round(v, 3) for k, v in res['probabilities'].items()})}")
        print(f"  Acción: {res['recommended_action']}")
