# Diccionario de Datos — Deserción y Éxito Académico (UCI ID 697)

- **Archivo:** `data/data.csv` (delimitador `;`, UTF-8)
- **Registros:** 4,424 estudiantes (0 valores nulos, 0 duplicados)
- **Variables:** 36 variables predictoras + 1 variable objetivo (`Target`)
- **Licencia:** CC BY 4.0 (DOI: `10.24432/C5MC89`)
- **Nota de limpieza:** En el CSV original de UCI, la columna `Daytime/evening attendance\t` contiene un tabulador final y `Nacionality` conserva la grafía original del repositorio; el módulo `src/preprocessing.py` elimina espacios/tabuladores en encabezados al cargar los datos.

## 1. Variable Objetivo (`Target`)

| Valor | Significado | Frecuencia | Porcentaje |
|---|---|---:|---:|
| `Graduate` | Estudiante que completó exitosamente su plan de estudios | 2,209 | 49.93% |
| `Dropout` | Estudiante que abandonó el programa académico | 1,421 | 32.12% |
| `Enrolled` | Estudiante que continúa inscrito al cierre de la ventana de observación | 794 | 17.95% |

## 2. Variables Demográficas y Socioeconómicas

| # | Variable | Tipo | Rango / Valores observados | Descripción |
|---:|---|---|---|---|
| 1 | `Marital status` | Categórica (código entero) | 1–6 | Estado civil (1: soltero, 2: casado, 3: viudo, 4: divorciado, 5: unión libre, 6: separado legalmente) |
| 2 | `Nacionality` | Categórica (código entero) | 1–109 (21 categorías) | Nacionalidad codificada (1: portuguesa, resto: códigos de país UCI) |
| 3 | `Displaced` | Binaria | 0, 1 (media: 0.55) | 1 si el estudiante se mudó de localidad para estudiar, 0 en caso contrario |
| 4 | `Educational special needs` | Binaria | 0, 1 (media: 0.01) | 1 si cuenta con necesidades educativas especiales registradas |
| 5 | `Gender` | Binaria | 0, 1 (media: 0.35) | Género codificado (1: masculino, 0: femenino) |
| 6 | `Age at enrollment` | Numérica entera | 17–70 (media: 23.27) | Edad al momento de la inscripción en años |
| 7 | `International` | Binaria | 0, 1 (media: 0.02) | 1 si es estudiante internacional |
| 8 | `Mother's qualification` | Categórica (código entero) | 1–44 (29 categorías) | Nivel educativo alcanzado por la madre |
| 9 | `Father's qualification` | Categórica (código entero) | 1–44 (34 categorías) | Nivel educativo alcanzado por el padre |
| 10 | `Mother's occupation` | Categórica (código entero) | 0–194 (32 categorías) | Ocupación de la madre (clasificación oficial portuguesa) |
| 11 | `Father's occupation` | Categórica (código entero) | 0–195 (46 categorías) | Ocupación del padre (clasificación oficial portuguesa) |

## 3. Variables de Admisión y Contexto Financiero

| # | Variable | Tipo | Rango / Valores observados | Descripción |
|---:|---|---|---|---|
| 12 | `Application mode` | Categórica (código entero) | 1–57 (18 categorías) | Modalidad de ingreso a la institución |
| 13 | `Application order` | Numérica entera | 0–9 (media: 1.73) | Orden de preferencia del programa al postular (0 = primera opción) |
| 14 | `Course` | Categórica (código entero) | 33–9991 (17 programas) | Programa o carrera universitaria elegida |
| 15 | `Daytime/evening attendance` | Binaria | 0, 1 (media: 0.89) | 1: turno diurno, 0: turno vespertino/nocturno |
| 16 | `Previous qualification` | Categórica (código entero) | 1–43 (17 categorías) | Tipo de estudio previo al ingreso |
| 17 | `Previous qualification (grade)` | Numérica continua | 95.0–190.0 (media: 132.61) | Calificación de estudios previos (escala 0–200) |
| 18 | `Admission grade` | Numérica continua | 95.0–190.0 (media: 126.98) | Calificación de admisión universitaria (escala 0–200) |
| 19 | `Debtor` | Binaria | 0, 1 (media: 0.11) | 1 si tiene adeudos registrados con la institución |
| 20 | `Tuition fees up to date` | Binaria | 0, 1 (media: 0.88) | 1 si sus colegiaturas están al corriente |
| 21 | `Scholarship holder` | Binaria | 0, 1 (media: 0.25) | 1 si cuenta con beca |

## 4. Variables de Desempeño Académico (1.º y 2.º Semestre)

| # | Variable | Tipo | Rango / Valores observados | Descripción |
|---:|---|---|---|---|
| 22 | `Curricular units 1st sem (credited)` | Numérica entera | 0–20 (media: 0.71) | Materias revalidadas en 1.º semestre |
| 23 | `Curricular units 1st sem (enrolled)` | Numérica entera | 0–26 (media: 6.27) | Materias inscritas en 1.º semestre |
| 24 | `Curricular units 1st sem (evaluations)` | Numérica entera | 0–45 (media: 8.30) | Evaluaciones presentadas en 1.º semestre |
| 25 | `Curricular units 1st sem (approved)` | Numérica entera | 0–26 (media: 4.71) | Materias aprobadas en 1.º semestre |
| 26 | `Curricular units 1st sem (grade)` | Numérica continua | 0.0–18.88 (media: 10.64) | Promedio de calificación en 1.º semestre (escala 0–20) |
| 27 | `Curricular units 1st sem (without evaluations)` | Numérica entera | 0–12 (media: 0.14) | Materias sin evaluaciones presentadas en 1.º semestre |
| 28 | `Curricular units 2nd sem (credited)` | Numérica entera | 0–19 (media: 0.54) | Materias revalidadas en 2.º semestre |
| 29 | `Curricular units 2nd sem (enrolled)` | Numérica entera | 0–23 (media: 6.23) | Materias inscritas en 2.º semestre |
| 30 | `Curricular units 2nd sem (evaluations)` | Numérica entera | 0–33 (media: 8.06) | Evaluaciones presentadas en 2.º semestre |
| 31 | `Curricular units 2nd sem (approved)` | Numérica entera | 0–20 (media: 4.44) | Materias aprobadas en 2.º semestre |
| 32 | `Curricular units 2nd sem (grade)` | Numérica continua | 0.0–18.57 (media: 10.23) | Promedio de calificación en 2.º semestre (escala 0–20) |
| 33 | `Curricular units 2nd sem (without evaluations)` | Numérica entera | 0–12 (media: 0.15) | Materias sin evaluaciones presentadas en 2.º semestre |

## 5. Variables Macroeconómicas de Contexto

| # | Variable | Tipo | Rango / Valores observados | Descripción |
|---:|---|---|---|---|
| 34 | `Unemployment rate` | Numérica continua | 7.6–16.2 (media: 11.57) | Tasa de desempleo (%) en el periodo de ingreso |
| 35 | `Inflation rate` | Numérica continua | -0.8–3.7 (media: 1.23) | Tasa de inflación (%) |
| 36 | `GDP` | Numérica continua | -4.06–3.51 (media: 0.00) | Variación del PIB (%) |
