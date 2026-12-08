# Sistema de Predicción Temprana de Deserción y Éxito Académico

Proyecto final de la materia **Fundamentos de Inteligencia Artificial** — Universidad Tecnológica de Aguascalientes (TSU en Desarrollo de Software Multiplataforma).  
**Estudiante:** Emiliano Hernandez Garcia | **Dominio:** Educación | **Paradigma:** Aprendizaje Supervisado.

## 1. Descripción General
El sistema recibe variables de admisión, situación financiera y desempeño académico de primer y segundo semestre para estimar el riesgo de deserción universitaria mediante un flujo reproducible en Python (`HistGradientBoosting` comparado contra 3 líneas base y `Random Forest`), entregando:
- Predicción de trayectoria (`Dropout`, `Enrolled`, `Graduate`) y probabilidades por clase.
- Nivel de riesgo (`ALTO`, `MODERADO`, `BAJO`).
- Explicación local de los factores principales que impulsan la predicción.
- Recomendación operativa sujeta a **supervisión humana**.

## 2. Estructura del Proyecto
```text
Proyecto_Final_IA_Riesgo_Academico/
├── app.py                      # Prototipo web interactivo (http://127.0.0.1:8501)
├── requirements.txt            # Dependencias del proyecto
├── CHANGELOG.md                # Historial de versiones (v0.1.0 -> v1.0.0)
├── README.md                   # Guía de instalación, uso y reproducibilidad
├── data/
│   ├── data.csv                # Dataset real UCI ID 697 (4,424 registros, 0 nulos)
│   ├── data_dictionary.md      # Diccionario completo de las 36 variables + Target
│   └── LICENSE_DATA.txt        # Evidencia de fuente y licencia CC BY 4.0
├── src/
│   ├── preprocessing.py        # Limpieza, ColumnTransformer y validación de entradas
│   ├── train_evaluate.py       # Entrenamiento reproducible (seed=42), CV, test y gráficas
│   ├── predict.py              # Inferencia, explicabilidad local y 4 casos representativos
│   └── generate_report.py      # Generador automático del Informe Técnico en PDF
├── models/
│   ├── model_bundle.joblib     # Pipeline entrenado y metadatos de inferencia
│   └── metrics_summary.json    # Métricas reproducibles (CV, Test no visto, equidad)
├── notebooks/
│   └── experimentos_ia.ipynb   # Notebook reproducible con análisis paso a paso
├── reports/
│   ├── figures/                # Gráficas generadas (clases, comparación, confusión, etc.)
│   ├── Informe_Tecnico_IA.pdf  # Informe técnico completo en PDF
│   └── Guion_Video_Ingles.md   # Guion estructurado (4-6 min) para el video en inglés
└── tests/
    └── test_cases.py           # Pruebas automatizadas con pytest (7 casos)
```

## 3. Requisitos e Instalación
Probado en Python 3.13+:
```powershell
pip install -r requirements.txt
```

## 4. Cómo Ejecutar el Proyecto
1. **Lanzar el prototipo web interactivo (recomendado para la demostración):**
   ```powershell
   python app.py
   ```
   Se abrirá automáticamente `http://127.0.0.1:8501` con los 4 casos representativos y límite en un clic, simulación interactiva y la pestaña de métricas/gráficas.

2. **Reproducir todo el entrenamiento, evaluación y gráficas (`seed = 42`):**
   ```powershell
   python src/train_evaluate.py
   ```

3. **Ejecutar demostración en consola de los 4 casos representativos:**
   ```powershell
   python src/predict.py
   ```

4. **Ejecutar pruebas automatizadas (integridad, métricas y validación de casos límite/inválidos):**
   ```powershell
   python -m pytest -v tests/test_cases.py
   ```

5. **Regenerar el Informe Técnico en PDF:**
   ```powershell
   python src/generate_report.py
   ```

## 5. Fuente de Datos y Licencia
- **Dataset:** *Predict Students' Dropout and Academic Success* (Realinho et al., 2021, Instituto Politécnico de Portalegre).
- **Repositorio:** UCI Machine Learning Repository (ID 697, DOI: `10.24432/C5MC89`).
- **Licencia:** Creative Commons Attribution 4.0 International (**CC BY 4.0**). Datos totalmente anonimizados sin PII.

## 6. Declaración de Uso de Herramientas Generativas
Se emplearon herramientas de IA generativa como apoyo para estructurar el código modular, el diseño de la interfaz web y la redacción técnica. Todos los experimentos, métricas, gráficas, casos de prueba y el PDF final fueron ejecutados y verificados directamente sobre el conjunto de datos real mediante `src/train_evaluate.py` y `pytest`.
