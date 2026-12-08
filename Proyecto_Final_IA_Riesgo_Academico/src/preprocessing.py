"""Data loading, schema metadata, and input validation for SIAT-IA."""

from pathlib import Path
from typing import Any, Dict, List, Tuple
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import OneHotEncoder, StandardScaler

TARGET_COL = "Target"
CLASS_ORDER = ["Dropout", "Enrolled", "Graduate"]

NOMINAL_COLS = [
    "Marital status",
    "Application mode",
    "Course",
    "Previous qualification",
    "Nacionality",
    "Mother's qualification",
    "Father's qualification",
    "Mother's occupation",
    "Father's occupation",
]

BINARY_COLS = [
    "Daytime/evening attendance",
    "Displaced",
    "Educational special needs",
    "Debtor",
    "Tuition fees up to date",
    "Gender",
    "Scholarship holder",
    "International",
]

NUMERIC_COLS = [
    "Application order",
    "Previous qualification (grade)",
    "Admission grade",
    "Age at enrollment",
    "Curricular units 1st sem (credited)",
    "Curricular units 1st sem (enrolled)",
    "Curricular units 1st sem (evaluations)",
    "Curricular units 1st sem (approved)",
    "Curricular units 1st sem (grade)",
    "Curricular units 1st sem (without evaluations)",
    "Curricular units 2nd sem (credited)",
    "Curricular units 2nd sem (enrolled)",
    "Curricular units 2nd sem (evaluations)",
    "Curricular units 2nd sem (approved)",
    "Curricular units 2nd sem (grade)",
    "Curricular units 2nd sem (without evaluations)",
    "Unemployment rate",
    "Inflation rate",
    "GDP",
]

ALL_FEATURES = NOMINAL_COLS + BINARY_COLS + NUMERIC_COLS

# Human-readable Spanish labels for UI, explainability, and reports
FEATURE_LABELS_ES: Dict[str, str] = {
    "Marital status": "Estado civil",
    "Application mode": "Modalidad de admisión",
    "Application order": "Orden de preferencia",
    "Course": "Carrera / Programa",
    "Daytime/evening attendance": "Turno diurno (1) / vespertino (0)",
    "Previous qualification": "Estudio previo",
    "Previous qualification (grade)": "Promedio de estudio previo (0-200)",
    "Nacionality": "Nacionalidad",
    "Mother's qualification": "Escolaridad de la madre",
    "Father's qualification": "Escolaridad del padre",
    "Mother's occupation": "Ocupación de la madre",
    "Father's occupation": "Ocupación del padre",
    "Admission grade": "Calificación de admisión (0-200)",
    "Displaced": "Estudiante foráneo / desplazado",
    "Educational special needs": "Necesidades educativas especiales",
    "Debtor": "Adeudos financieros",
    "Tuition fees up to date": "Colegiatura al corriente",
    "Gender": "Género (1=M, 0=F)",
    "Scholarship holder": "Cuenta con beca",
    "Age at enrollment": "Edad al ingreso",
    "International": "Estudiante internacional",
    "Curricular units 1st sem (credited)": "1.º sem: materias revalidadas",
    "Curricular units 1st sem (enrolled)": "1.º sem: materias inscritas",
    "Curricular units 1st sem (evaluations)": "1.º sem: evaluaciones",
    "Curricular units 1st sem (approved)": "1.º sem: materias aprobadas",
    "Curricular units 1st sem (grade)": "1.º sem: promedio (0-20)",
    "Curricular units 1st sem (without evaluations)": "1.º sem: sin evaluaciones",
    "Curricular units 2nd sem (credited)": "2.º sem: materias revalidadas",
    "Curricular units 2nd sem (enrolled)": "2.º sem: materias inscritas",
    "Curricular units 2nd sem (evaluations)": "2.º sem: evaluaciones",
    "Curricular units 2nd sem (approved)": "2.º sem: materias aprobadas",
    "Curricular units 2nd sem (grade)": "2.º sem: promedio (0-20)",
    "Curricular units 2nd sem (without evaluations)": "2.º sem: sin evaluaciones",
    "Unemployment rate": "Tasa de desempleo (%)",
    "Inflation rate": "Tasa de inflación (%)",
    "GDP": "Crecimiento del PIB (%)",
}

# Validation bounds for interactive prototype and automated tests
VALIDATION_BOUNDS: Dict[str, Tuple[float, float]] = {
    "Previous qualification (grade)": (0.0, 200.0),
    "Admission grade": (0.0, 200.0),
    "Age at enrollment": (15.0, 90.0),
    "Curricular units 1st sem (credited)": (0.0, 30.0),
    "Curricular units 1st sem (enrolled)": (0.0, 30.0),
    "Curricular units 1st sem (evaluations)": (0.0, 60.0),
    "Curricular units 1st sem (approved)": (0.0, 30.0),
    "Curricular units 1st sem (grade)": (0.0, 20.0),
    "Curricular units 1st sem (without evaluations)": (0.0, 30.0),
    "Curricular units 2nd sem (credited)": (0.0, 30.0),
    "Curricular units 2nd sem (enrolled)": (0.0, 30.0),
    "Curricular units 2nd sem (evaluations)": (0.0, 60.0),
    "Curricular units 2nd sem (approved)": (0.0, 30.0),
    "Curricular units 2nd sem (grade)": (0.0, 20.0),
    "Curricular units 2nd sem (without evaluations)": (0.0, 30.0),
    "Application order": (0.0, 9.0),
}


def load_dataset(csv_path: str | Path) -> Tuple[pd.DataFrame, pd.Series, pd.DataFrame]:
    """Load the UCI CSV, normalize column names, and return (X, y, full_df)."""
    df = pd.read_csv(csv_path, sep=";")
    df.columns = df.columns.str.strip()
    missing = [c for c in ALL_FEATURES + [TARGET_COL] if c not in df.columns]
    if missing:
        raise ValueError(f"Missing expected columns in dataset: {missing}")
    X = df[ALL_FEATURES].copy()
    y = df[TARGET_COL].copy()
    return X, y, df


def build_preprocessor(scale_numeric: bool = True, onehot_nominal: bool = True) -> ColumnTransformer:
    """Create a scikit-learn ColumnTransformer with zero data leakage."""
    transformers = []
    if onehot_nominal:
        transformers.append(
            (
                "nominal",
                OneHotEncoder(handle_unknown="ignore", min_frequency=15, sparse_output=False),
                NOMINAL_COLS,
            )
        )
    else:
        transformers.append(("nominal", "passthrough", NOMINAL_COLS))

    transformers.append(("binary", "passthrough", BINARY_COLS))

    if scale_numeric:
        transformers.append(("numeric", StandardScaler(), NUMERIC_COLS))
    else:
        transformers.append(("numeric", "passthrough", NUMERIC_COLS))

    return ColumnTransformer(transformers=transformers, remainder="drop")


def compute_default_profile(X: pd.DataFrame) -> Dict[str, Any]:
    """Compute median/mode baseline values from training data for partial-form defaults."""
    defaults: Dict[str, Any] = {}
    for col in NOMINAL_COLS + BINARY_COLS:
        defaults[col] = int(X[col].mode().iloc[0])
    for col in NUMERIC_COLS:
        val = float(X[col].median())
        defaults[col] = int(round(val)) if pd.api.types.is_integer_dtype(X[col]) else round(val, 2)
    return defaults


def validate_and_complete_record(
    payload: Dict[str, Any], default_profile: Dict[str, Any]
) -> pd.DataFrame:
    """Validate incoming student record, fill optional fields from defaults, and return 1-row DataFrame."""
    record: Dict[str, Any] = {}
    for col in ALL_FEATURES:
        raw_val = payload.get(col, default_profile[col])
        try:
            val = float(raw_val)
        except (TypeError, ValueError) as exc:
            raise ValueError(f"Valor inválido para '{col}': {raw_val}") from exc

        if col in BINARY_COLS and val not in (0.0, 1.0):
            raise ValueError(f"'{col}' debe ser 0 o 1 (recibido: {val}).")
        if col in VALIDATION_BOUNDS:
            lo, hi = VALIDATION_BOUNDS[col]
            if not (lo <= val <= hi):
                raise ValueError(
                    f"'{col}' fuera de rango permitido [{lo}, {hi}] (recibido: {val})."
                )
        record[col] = int(round(val)) if (col in NOMINAL_COLS or col in BINARY_COLS) else val

    # Logical consistency checks
    if record["Curricular units 1st sem (approved)"] > (
        record["Curricular units 1st sem (enrolled)"] + record["Curricular units 1st sem (credited)"]
    ):
        raise ValueError(
            "Las materias aprobadas en 1.º semestre no pueden superar las materias inscritas más revalidadas."
        )
    if record["Curricular units 2nd sem (approved)"] > (
        record["Curricular units 2nd sem (enrolled)"] + record["Curricular units 2nd sem (credited)"]
    ):
        raise ValueError(
            "Las materias aprobadas en 2.º semestre no pueden superar las materias inscritas más revalidadas."
        )

    return pd.DataFrame([record], columns=ALL_FEATURES)
