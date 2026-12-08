# Historial de Versiones (CHANGELOG)

## [1.0.0] - 2026-12-08
### Agregado
- Prototipo web interactivo (`app.py`) con API REST local, explicabilidad por factores y pestaña de métricas/gráficas.
- Informe técnico completo en PDF (`reports/Informe_Tecnico_IA.pdf`) generado automáticamente desde resultados verificados (`src/generate_report.py`).
- Notebook reproducible (`notebooks/experimentos_ia.ipynb`) y guion estructurado para video en inglés (`reports/Guion_Video_Ingles.md`).
- Suite de pruebas automatizadas (`tests/test_cases.py`, 7 pruebas aprobadas con `pytest`).

## [0.2.0] - 2026-12-08
### Agregado
- Módulo de entrenamiento reproducible (`src/train_evaluate.py`) con semilla `42`, partición estratificada 80/20 y validación cruzada de 5 pliegues.
- Comparación de 3 líneas base (`Dummy`, `Árbol de Decisión`, `Regresión Logística`) contra `Random Forest` e `HistGradientBoosting`.
- Auditoría de equidad por subgrupos (`Gender`, `Scholarship holder`), importancia por permutación y ablación temprana (solo 1.º semestre).
- Módulo de inferencia (`src/predict.py`) con explicabilidad local y 4 casos representativos y límite.

## [0.1.0] - 2026-12-08
### Agregado
- Descarga oficial del conjunto real UCI ID 697 (`data/data.csv`, 4,424 registros, licencia CC BY 4.0).
- Auditoría inicial (0 nulos, 0 duplicados), diccionario de datos (`data/data_dictionary.md`) y evidencia de licencia (`data/LICENSE_DATA.txt`).
- Módulo de preprocesamiento y validación estricta de entradas (`src/preprocessing.py`).
