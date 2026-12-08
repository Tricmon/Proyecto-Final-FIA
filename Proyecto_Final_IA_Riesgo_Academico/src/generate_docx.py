"""Genera el informe técnico en Word (reports/Informe_Tecnico_IA.docx) idéntico al PDF."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any, Dict, List

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Inches, Pt, RGBColor

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.predict import REPRESENTATIVE_CASES, load_bundle, predict_student

SUMMARY_PATH = PROJECT_ROOT / "models" / "metrics_summary.json"
FIGURES_DIR = PROJECT_ROOT / "reports" / "figures"
DOCX_OUT = PROJECT_ROOT / "reports" / "Informe_Tecnico_IA.docx"


def _set_cell_shading(cell: Any, fill_hex: str) -> None:
    shading = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{fill_hex}"/>')
    cell._tc.get_or_add_tcPr().append(shading)


def _set_cell_margins(cell: Any, top: int = 70, bottom: int = 70, left: int = 100, right: int = 100) -> None:
    tc_pr = cell._tc.get_or_add_tcPr()
    tc_mar = OxmlElement("w:tcMar")
    for side, val in [("top", top), ("bottom", bottom), ("left", left), ("right", right)]:
        node = OxmlElement(f"w:{side}")
        node.set(qn("w:w"), str(val))
        node.set(qn("w:type"), "dxa")
        tc_mar.append(node)
    tc_pr.append(tc_mar)


def _set_table_borders(table: Any, color_hex: str = "AFB9C6") -> None:
    tbl_pr = table._tbl.tblPr
    borders = parse_xml(
        f'<w:tblBorders {nsdecls("w")}>'
        f'<w:top w:val="single" w:sz="4" w:space="0" w:color="{color_hex}"/>'
        f'<w:bottom w:val="single" w:sz="4" w:space="0" w:color="{color_hex}"/>'
        f'<w:left w:val="single" w:sz="4" w:space="0" w:color="{color_hex}"/>'
        f'<w:right w:val="single" w:sz="4" w:space="0" w:color="{color_hex}"/>'
        f'<w:insideH w:val="single" w:sz="4" w:space="0" w:color="{color_hex}"/>'
        f'<w:insideV w:val="single" w:sz="4" w:space="0" w:color="{color_hex}"/>'
        f"</w:tblBorders>"
    )
    tbl_pr.append(borders)


def _add_bottom_border(paragraph: Any, color_hex: str = "A0AEC0") -> None:
    p_pr = paragraph._p.get_or_add_pPr()
    p_bdr = parse_xml(
        f'<w:pBdr {nsdecls("w")}>'
        f'<w:bottom w:val="single" w:sz="6" w:space="3" w:color="{color_hex}"/>'
        f"</w:pBdr>"
    )
    p_pr.append(p_bdr)


def _add_page_number_field(run: Any) -> None:
    fld_char1 = OxmlElement("w:fldChar")
    fld_char1.set(qn("w:fldCharType"), "begin")
    instr_text = OxmlElement("w:instrText")
    instr_text.set(qn("xml:space"), "preserve")
    instr_text.text = "PAGE"
    fld_char2 = OxmlElement("w:fldChar")
    fld_char2.set(qn("w:fldCharType"), "end")
    run._r.append(fld_char1)
    run._r.append(instr_text)
    run._r.append(fld_char2)


def _add_numpages_field(run: Any) -> None:
    fld_char1 = OxmlElement("w:fldChar")
    fld_char1.set(qn("w:fldCharType"), "begin")
    instr_text = OxmlElement("w:instrText")
    instr_text.set(qn("xml:space"), "preserve")
    instr_text.text = "NUMPAGES"
    fld_char2 = OxmlElement("w:fldChar")
    fld_char2.set(qn("w:fldCharType"), "end")
    run._r.append(fld_char1)
    run._r.append(instr_text)
    run._r.append(fld_char2)


class WordBuilder:
    """Helper to keep Word report styling uniform and clean."""

    def __init__(self) -> None:
        self.doc = Document()
        section = self.doc.sections[0]
        section.page_width = Inches(8.27)
        section.page_height = Inches(11.69)
        section.top_margin = Inches(0.8)
        section.bottom_margin = Inches(0.8)
        section.left_margin = Inches(0.85)
        section.right_margin = Inches(0.85)
        section.different_first_page_header_footer = True

        normal = self.doc.styles["Normal"]
        normal.font.name = "Arial"
        normal.font.size = Pt(10)
        normal.font.color.rgb = RGBColor(30, 34, 40)

        hdr = section.header.paragraphs[0]
        hdr.alignment = WD_ALIGN_PARAGRAPH.LEFT
        hrun = hdr.add_run("Universidad Tecnológica de Aguascalientes — Fundamentos de Inteligencia Artificial")
        hrun.font.name = "Arial"
        hrun.font.size = Pt(8.5)
        hrun.font.color.rgb = RGBColor(105, 112, 122)
        _add_bottom_border(hdr, "C3CAD4")

        ftr = section.footer.paragraphs[0]
        ftr.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r1 = ftr.add_run("Página ")
        r1.font.name = "Arial"
        r1.font.size = Pt(8.5)
        r1.font.color.rgb = RGBColor(105, 112, 122)
        r_pg = ftr.add_run()
        r_pg.font.name = "Arial"
        r_pg.font.size = Pt(8.5)
        r_pg.font.color.rgb = RGBColor(105, 112, 122)
        _add_page_number_field(r_pg)
        r2 = ftr.add_run(" de ")
        r2.font.name = "Arial"
        r2.font.size = Pt(8.5)
        r2.font.color.rgb = RGBColor(105, 112, 122)
        r_tot = ftr.add_run()
        r_tot.font.name = "Arial"
        r_tot.font.size = Pt(8.5)
        r_tot.font.color.rgb = RGBColor(105, 112, 122)
        _add_numpages_field(r_tot)

    def h1(self, title: str) -> None:
        p = self.doc.add_paragraph()
        p.paragraph_format.space_before = Pt(12)
        p.paragraph_format.space_after = Pt(5)
        p.paragraph_format.keep_with_next = True
        run = p.add_run(title)
        run.bold = True
        run.font.name = "Arial"
        run.font.size = Pt(12.5)
        run.font.color.rgb = RGBColor(28, 45, 74)
        _add_bottom_border(p, "A0AEC0")

    def h2(self, title: str) -> None:
        p = self.doc.add_paragraph()
        p.paragraph_format.space_before = Pt(8)
        p.paragraph_format.space_after = Pt(3)
        p.paragraph_format.keep_with_next = True
        run = p.add_run(title)
        run.bold = True
        run.font.name = "Arial"
        run.font.size = Pt(10.5)
        run.font.color.rgb = RGBColor(40, 52, 68)

    def para(self, text: str) -> None:
        p = self.doc.add_paragraph(text)
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(6)
        p.paragraph_format.line_spacing = 1.15

    def item(self, text: str, lead: str | None = None) -> None:
        p = self.doc.add_paragraph()
        p.paragraph_format.left_indent = Inches(0.2)
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(3.5)
        p.paragraph_format.line_spacing = 1.12
        content = f"- {lead}: {text}" if lead else f"- {text}"
        r = p.add_run(content)
        r.font.size = Pt(9.8)

    def code_block(self, text: str) -> None:
        tbl = self.doc.add_table(rows=1, cols=1)
        tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
        cell = tbl.cell(0, 0)
        cell.width = Inches(6.55)
        _set_cell_shading(cell, "F6F8FA")
        _set_cell_margins(cell, top=100, bottom=100, left=140, right=140)
        _set_table_borders(tbl, "D2D8E0")
        p = cell.paragraphs[0]
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(0)
        p.paragraph_format.line_spacing = 1.08
        r = p.add_run(text)
        r.font.name = "Courier New"
        r.font.size = Pt(8.5)
        sp = self.doc.add_paragraph()
        sp.paragraph_format.space_after = Pt(4)

    def add_table(
        self,
        headers: List[str],
        rows: List[List[str]],
        col_widths_in: List[float],
        caption: str | None = None,
    ) -> None:
        if caption:
            cp = self.doc.add_paragraph()
            cp.paragraph_format.space_before = Pt(4)
            cp.paragraph_format.space_after = Pt(3)
            cp.paragraph_format.keep_with_next = True
            cr = cp.add_run(caption)
            cr.bold = True
            cr.font.size = Pt(9.2)
            cr.font.color.rgb = RGBColor(45, 55, 70)

        tbl = self.doc.add_table(rows=len(rows) + 1, cols=len(headers))
        tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
        _set_table_borders(tbl)

        for j, (h, w) in enumerate(zip(headers, col_widths_in)):
            cell = tbl.cell(0, j)
            cell.width = Inches(w)
            _set_cell_shading(cell, "EAEFF6")
            _set_cell_margins(cell, top=70, bottom=70, left=80, right=80)
            p = cell.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(0)
            r = p.add_run(h)
            r.bold = True
            r.font.size = Pt(8.6)
            r.font.color.rgb = RGBColor(24, 34, 48)

        for i, row in enumerate(rows):
            for j, (val, w) in enumerate(zip(row, col_widths_in)):
                cell = tbl.cell(i + 1, j)
                cell.width = Inches(w)
                if i % 2 == 1:
                    _set_cell_shading(cell, "FAFBFD")
                _set_cell_margins(cell, top=60, bottom=60, left=80, right=80)
                p = cell.paragraphs[0]
                p.alignment = WD_ALIGN_PARAGRAPH.LEFT if j == 0 else WD_ALIGN_PARAGRAPH.CENTER
                p.paragraph_format.space_before = Pt(0)
                p.paragraph_format.space_after = Pt(0)
                r = p.add_run(val)
                r.font.size = Pt(8.5)

        sp = self.doc.add_paragraph()
        sp.paragraph_format.space_after = Pt(4)

    def add_figure(self, img_path: Path, caption: str, width_in: float = 5.65) -> None:
        if not img_path.exists():
            return
        p = self.doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_before = Pt(4)
        p.paragraph_format.space_after = Pt(2)
        p.paragraph_format.keep_with_next = True
        p.add_run().add_picture(str(img_path), width=Inches(width_in))

        cp = self.doc.add_paragraph()
        cp.alignment = WD_ALIGN_PARAGRAPH.CENTER
        cp.paragraph_format.space_before = Pt(0)
        cp.paragraph_format.space_after = Pt(8)
        cr = cp.add_run(caption)
        cr.italic = True
        cr.font.size = Pt(8.8)
        cr.font.color.rgb = RGBColor(75, 85, 98)


def generate_docx() -> Path:
    """Create Word document mirroring Informe_Tecnico_IA.pdf."""
    summary: Dict[str, Any] = json.loads(SUMMARY_PATH.read_text(encoding="utf-8"))
    bundle = load_bundle()
    ds = summary["dataset"]
    best_name = summary["best_model_name"]
    comp = summary["model_comparison"]
    best_row = next(r for r in comp if r["model_name"] == best_name)
    cls_rep = summary["best_classification_report"]
    ablation = summary["early_warning_1st_sem_ablation"]
    fairness = summary["fairness_audit"]
    cm = summary["confusion_matrix"]["matrix"]

    wb = WordBuilder()
    doc = wb.doc

    # =========================================================================
    # PORTADA FORMAL (Página 1)
    # =========================================================================
    logo_tbl = doc.add_table(rows=1, cols=1)
    logo_tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    logo_cell = logo_tbl.cell(0, 0)
    logo_cell.width = Inches(2.35)
    _set_cell_shading(logo_cell, "FAFBFC")
    _set_cell_margins(logo_cell, top=260, bottom=260, left=120, right=120)
    _set_table_borders(logo_tbl, "B9C0CA")
    lp = logo_cell.paragraphs[0]
    lp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    lr = lp.add_run("[Espacio para logo institucional]")
    lr.italic = True
    lr.font.size = Pt(9)
    lr.font.color.rgb = RGBColor(115, 122, 132)

    p_inst = doc.add_paragraph()
    p_inst.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_inst.paragraph_format.space_before = Pt(28)
    p_inst.paragraph_format.space_after = Pt(4)
    r_inst = p_inst.add_run("Universidad Tecnológica de Aguascalientes")
    r_inst.bold = True
    r_inst.font.size = Pt(15)
    r_inst.font.color.rgb = RGBColor(24, 38, 62)

    p_car = doc.add_paragraph()
    p_car.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_car.paragraph_format.space_after = Pt(36)
    r_car = p_car.add_run("TSU en Desarrollo de Software Multiplataforma")
    r_car.font.size = Pt(11.5)
    r_car.font.color.rgb = RGBColor(55, 65, 80)

    p_sep1 = doc.add_paragraph()
    p_sep1.paragraph_format.space_after = Pt(14)
    _add_bottom_border(p_sep1, "A0AEC0")

    p_title = doc.add_paragraph()
    p_title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_title.paragraph_format.space_after = Pt(14)
    p_title.paragraph_format.line_spacing = 1.2
    r_title = p_title.add_run(
        "Sistema de Predicción Temprana de Deserción y Éxito Académico:\n"
        "Evaluación de Líneas Base, Ensambles Supervisados y Auditoría de Sesgos"
    )
    r_title.bold = True
    r_title.font.size = Pt(15.5)
    r_title.font.color.rgb = RGBColor(20, 30, 46)

    p_sep2 = doc.add_paragraph()
    p_sep2.paragraph_format.space_after = Pt(30)
    _add_bottom_border(p_sep2, "A0AEC0")

    meta_tbl = doc.add_table(rows=6, cols=2)
    meta_tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    meta_rows = [
        ("Materia:", "Fundamentos de Inteligencia Artificial"),
        ("Tipo de entrega:", "Proyecto Final — Informe Técnico"),
        ("Estudiante:", "Emiliano Hernandez Garcia"),
        ("Conjunto de datos:", "UCI ML Repository ID 697 (CC BY 4.0, n = 4,424)"),
        ("Semilla de reproducibilidad:", "42"),
        ("Fecha:", "8 de diciembre de 2026"),
    ]
    for i, (k, v) in enumerate(meta_rows):
        c0, c1 = meta_tbl.cell(i, 0), meta_tbl.cell(i, 1)
        c0.width = Inches(2.2)
        c1.width = Inches(3.4)
        _set_cell_margins(c0, top=55, bottom=55, left=60, right=60)
        _set_cell_margins(c1, top=55, bottom=55, left=60, right=60)
        r0 = c0.paragraphs[0].add_run(k)
        r0.bold = True
        r0.font.size = Pt(10.5)
        r0.font.color.rgb = RGBColor(40, 50, 65)
        r1 = c1.paragraphs[0].add_run(v)
        r1.font.size = Pt(10.5)

    doc.add_page_break()

    # =========================================================================
    # 1. PORTADA Y RESUMEN EJECUTIVO
    # =========================================================================
    wb.h1("1. Portada y Resumen Ejecutivo")
    wb.h2("1.1 Resumen ejecutivo")
    wb.para(
        "Se desarrolla un sistema de apoyo a la decisión académica orientado a identificar de forma temprana a estudiantes "
        "universitarios con riesgo de deserción, de modo que el área de tutorías pueda intervenir antes de que el alumno "
        "abandone sus estudios. El sistema recibe variables de admisión, situación financiera y desempeño académico de "
        "primer y segundo semestre, procesa la información mediante un flujo reproducible en Python y entrega la clase "
        "predicha (Dropout, Enrolled o Graduate), las probabilidades por categoría, los factores que explican el resultado "
        "y una recomendación sujeta a revisión humana."
    )
    wb.para(
        "Se trabajó con el conjunto de datos público real 'Predict Students' Dropout and Academic Success' (UCI Machine "
        f"Learning Repository, ID 697, licencia CC BY 4.0), compuesto por {ds['rows']:,} registros anonimizados y "
        f"{ds['features']} variables de entrada. Con una partición estratificada libre de fuga de datos ({ds['train_rows']:,} "
        f"registros para entrenamiento y {ds['test_rows']:,} para prueba no vista) y semilla global 42, se compararon tres "
        "líneas base (clasificador Dummy mayoritario, Árbol de Decisión de profundidad 5 y Regresión Logística) frente a dos "
        "métodos de ensamble (Random Forest e HistGradientBoosting)."
    )
    wb.para(
        f"El modelo seleccionado por validación cruzada de 5 pliegues sobre entrenamiento fue {best_name} "
        f"(Macro-F1 = {best_row['cv_macro_f1_mean']*100:.2f}%). En el conjunto de prueba no visto alcanzó "
        f"{best_row['test_metrics']['accuracy']*100:.2f}% de exactitud, {best_row['test_metrics']['macro_f1']*100:.2f}% de "
        f"Macro-F1, {best_row['test_metrics']['roc_auc_ovr_macro']*100:.2f}% de ROC-AUC macro y "
        f"{cls_rep['Dropout']['recall']*100:.2f}% de Recall en deserción, frente a 22.21% de Macro-F1 del clasificador "
        "mayoritario. Asimismo, en una prueba de ablación usando únicamente datos hasta el primer semestre se obtuvo un "
        f"ROC-AUC de {ablation['roc_auc_ovr_macro']*100:.2f}%. Las 7 pruebas automatizadas en pytest pasan. Los resultados "
        "se limitan al conjunto de datos evaluado, a la partición estratificada usada y a los parámetros documentados."
    )

    # =========================================================================
    # 2. PLANTEAMIENTO DEL PROBLEMA Y SUPUESTOS
    # =========================================================================
    wb.h1("2. Planteamiento del Problema y Supuestos")
    wb.h2("2.1 Contexto, problema y usuario beneficiario")
    wb.para(
        "El abandono escolar en educación superior suele detectarse tarde, cuando el estudiante ya acumuló varias materias "
        "reprobadas o dejó de asistir. Una regla fija simple (por ejemplo, revisar únicamente si el promedio es menor a una "
        "calificación mínima) no distingue entre un rezago académico pasajero, un problema de adeudo en colegiaturas o una "
        "carga excesiva de materias sin evaluaciones presentadas."
    )
    wb.item("Coordinadores de tutorías y orientadores educativos, quienes priorizan qué alumnos requieren seguimiento oportuno.", "Usuario beneficiario")
    wb.item("Estudiantes en riesgo, quienes reciben asesoría académica o canalización financiera antes del cierre del periodo.", "Beneficiario indirecto")
    wb.item("Superar al clasificador base mayoritario en al menos +40 puntos porcentuales de Macro-F1, obtener ROC-AUC >= 0.85 y Recall en Dropout >= 70% sobre datos no vistos.", "Objetivo medible")

    wb.h2("2.2 Procedencia, variables, calidad, permisos y datos sensibles")
    wb.para(
        "Los datos provienen del conjunto real 'Predict Students' Dropout and Academic Success' (Realinho et al., 2021; "
        "Instituto Politécnico de Portalegre, Portugal), disponible en UCI Machine Learning Repository (ID 697, DOI: "
        "10.24432/C5MC89). El archivo data/data.csv contiene 4,424 filas y 37 columnas (36 predictoras + Target), sin "
        "valores nulos ni registros duplicados."
    )
    wb.item("En el CSV original la columna 'Daytime/evening attendance\\t' trae un tabulador al final y 'Nacionality' conserva esa grafía; src/preprocessing.py limpia los encabezados al cargar.", "Limpieza de formato")
    wb.item("Graduate: 2,209 (49.93%), Dropout: 1,421 (32.12%) y Enrolled: 794 (17.95%). El detalle de las 36 variables está en data/data_dictionary.md.", "Distribución de la variable objetivo")
    wb.item("Licencia Creative Commons Attribution 4.0 International (CC BY 4.0), que autoriza el uso académico y redistribución citando la fuente (respaldo en data/LICENSE_DATA.txt).", "Permisos y licencia")
    wb.item("Los registros fueron anonimizados de origen: no hay nombres, matrículas, correos ni domicilios. Variables sensibles codificadas como género, edad al ingreso, nacionalidad y beca se incluyen únicamente para análisis de equidad.", "Tratamiento de información sensible")

    wb.h2("2.3 Supuestos del modelo y validación de entradas")
    wb.item("La variable objetivo refleja el estado real observado al cierre del seguimiento institucional del conjunto UCI.", "Etiqueta histórica")
    wb.item("El sistema funciona como herramienta de apoyo; ninguna predicción sustituye la entrevista o criterio del tutor.", "Supervisión humana")
    wb.item("El módulo src/preprocessing.py rechaza campos fuera de rango (por ejemplo, promedios fuera de 0–20), banderas no binarias y errores lógicos (materias aprobadas mayores que inscritas más revalidadas).", "Validación de entradas")
    wb.item("Semilla global de reproducibilidad: 42.", "Reproducibilidad")

    # =========================================================================
    # 3. ARQUITECTURA E INTEGRACIÓN
    # =========================================================================
    wb.h1("3. Arquitectura e Integración")
    wb.h2("3.1 Estructura del repositorio")
    wb.code_block(
        "Proyecto_Final_IA_Riesgo_Academico/\n"
        "    README.md                    (guía de instalación y ejecución)\n"
        "    CHANGELOG.md                 (historial de versiones v0.1.0 -> v1.0.0)\n"
        "    requirements.txt             (dependencias del proyecto)\n"
        "    app.py                       (prototipo web local en http://127.0.0.1:8501)\n"
        "    data/\n"
        "        data.csv                 (conjunto real UCI ID 697, n = 4,424)\n"
        "        data_dictionary.md       (diccionario de 36 variables + Target)\n"
        "        LICENSE_DATA.txt         (fuente y licencia CC BY 4.0)\n"
        "    src/\n"
        "        preprocessing.py         (carga, limpieza, ColumnTransformer, validación)\n"
        "        train_evaluate.py        (entrenamiento, CV, test, sesgo y gráficas)\n"
        "        predict.py               (inferencia, explicabilidad y 4 casos de prueba)\n"
        "        generate_report.py       (generación de informes PDF y Word)\n"
        "    models/\n"
        "        model_bundle.joblib      (pipeline entrenado y medianas de referencia)\n"
        "        metrics_summary.json     (métricas exactas de CV, test y equidad)\n"
        "    notebooks/experimentos_ia.ipynb\n"
        "    reports/figures/             (5 gráficas PNG generadas)\n"
        "    tests/test_cases.py          (7 pruebas automatizadas con pytest)"
    )

    wb.h2("3.2 Representación compartida y flujo de ejecución")
    wb.para(
        "Todos los scripts leen exactamente el mismo archivo data/data.csv y utilizan las listas de columnas y reglas de "
        "validación definidas en src/preprocessing.py. El flujo completo sigue cinco pasos: (1) carga y partición "
        "estratificada 80/20 antes de ajustar transformadores; (2) validación cruzada estratificada de 5 pliegues sobre "
        "entrenamiento para elegir modelo; (3) evaluación única sobre el 20% de prueba no visto, auditoría de subgrupos e "
        "importancia por permutación; (4) persistencia del pipeline en models/model_bundle.joblib; y (5) consumo del modelo "
        "desde la interfaz web app.py o desde consola con src/predict.py."
    )

    wb.add_table(
        ["Módulo", "Entrada", "Salida"],
        [
            ["preprocessing.py", "data/data.csv o JSON de usuario", "DataFrame limpio y validado / ValueError"],
            ["train_evaluate.py", "data/data.csv, seed=42", "model_bundle.joblib, metrics_summary.json, 5 PNG"],
            ["predict.py", "Perfil de estudiante + model_bundle", "Clase, probabilidades, factores y acción"],
            ["app.py", "Formulario web / casos predefinidos", "Interfaz interactiva y API JSON local"],
            ["test_cases.py", "Dataset, métricas y 4 casos", "Reporte de 7 pruebas en pytest"],
        ],
        [1.45, 2.35, 2.75],
        caption="Tabla 1. Entradas y salidas por módulo del proyecto.",
    )

    # =========================================================================
    # 4. FUNDAMENTO Y DISEÑO DE CADA MÉTODO
    # =========================================================================
    wb.h1("4. Fundamento y Diseño de Cada Método")
    wb.h2("4.1 Justificación del paradigma de Aprendizaje Supervisado")
    wb.para(
        "Se eligió Aprendizaje Supervisado (clasificación tabular multiclase) porque se cuenta con datos históricos "
        "etiquetados (desenlace real del alumno) y las entradas son variables estructuradas numéricas, binarias y códigos "
        "categóricos. No se utilizó aprendizaje profundo ni redes convolucionales (CNN), ya que el problema no involucra "
        "imágenes ni secuencias no estructuradas, y en tablas medianas los modelos lineales y de ensamble ofrecen mejor "
        "trazabilidad y menor costo computacional."
    )

    wb.h2("4.2 Preprocesamiento sin fuga de datos")
    wb.para(
        "Las 36 variables se separaron en 9 códigos nominales (como carrera, modalidad de ingreso y escolaridad/ocupación "
        "de padres), 8 indicadores binarios y 19 variables numéricas. Para evitar que el escalado o la codificación "
        "conozcan estadísticas del conjunto de prueba, todo el preprocesamiento vive dentro de un ColumnTransformer en el "
        "Pipeline de scikit-learn: los códigos nominales usan OneHotEncoder(handle_unknown='ignore', min_frequency=15) "
        "para agrupar categorías muy poco frecuentes, los binarios pasan directo y las variables numéricas se estandarizan "
        "con StandardScaler en modelos lineales."
    )

    wb.h2("4.3 Líneas base: Dummy, Árbol de Decisión y Regresión Logística")
    wb.item("Baseline Dummy (most_frequent): predice siempre la clase mayoritaria (Graduate). Sirve como cota mínima para comprobar que los modelos realmente aprenden patrones.", "DummyClassifier")
    wb.item("Baseline Árbol de Decisión (max_depth=5): genera reglas jerárquicas interpretables, pero su capacidad de frontera es limitada frente a combinaciones de múltiples variables.", "DecisionTreeClassifier")
    wb.item("Baseline Regresión Logística (max_iter=1500, con StandardScaler): modelo lineal multinomial que estima probabilidades suaves; permite contrastar si la relación entre variables y deserción es mayormente lineal.", "LogisticRegression")

    wb.h2("4.4 Ensambles: Random Forest e HistGradientBoosting")
    wb.item("Random Forest (200 árboles, min_samples_leaf=2): combina árboles entrenados sobre submuestras aleatorias (bagging), reduciendo la varianza frente a un solo árbol.", "RandomForestClassifier")
    wb.item("HistGradientBoosting (max_iter=250, learning_rate=0.06, max_leaf_nodes=31, min_samples_leaf=20): construye árboles secuenciales mediante boosting por histogramas que corrigen errores residuales de iteraciones previas.", "HistGradientBoostingClassifier")

    wb.h2("4.5 Explicabilidad local y casos de prueba")
    wb.para(
        "Cada predicción en src/predict.py calcula las probabilidades de las tres clases y compara el avance del estudiante "
        "(materias aprobadas/inscritas en 1.º y 2.º semestre, promedio, colegiatura al corriente, adeudos, beca y edad) "
        "contra las medianas observadas de Graduate y Dropout en entrenamiento, mostrando al tutor los factores que "
        "empujan la predicción y una recomendación de seguimiento."
    )

    # =========================================================================
    # 5. DISEÑO EXPERIMENTAL Y PARÁMETROS
    # =========================================================================
    wb.h1("5. Diseño Experimental y Parámetros")
    wb.h2("5.1 Configuración general")
    wb.item("42 (aplicada en partición train/test, StratifiedKFold, clasificadores y permutación).", "Semilla global")
    wb.item("80% entrenamiento (3,539 registros) y 20% prueba no vista (885 registros), estratificada por Target.", "División de datos")
    wb.item("StratifiedKFold con 5 pliegues sobre entrenamiento, usando Macro-F1 para dar peso equitativo a las tres clases.", "Validación cruzada")
    wb.item("Windows, Python 3.13.14, scikit-learn 1.9.1, pandas 3.1.2, matplotlib 3.11.2, pytest 9.2.0.", "Equipo y librerías")

    wb.add_table(
        ["Componente", "Parámetros principales"],
        [
            ["Preprocesamiento", "9 nominales (OneHot min_freq=15), 8 binarias, 19 numéricas (StandardScaler en lineal)"],
            ["Dummy / Árbol", "strategy='most_frequent' | DecisionTree max_depth=5, random_state=42"],
            ["Regresión Logística", "max_iter=1500, random_state=42, con StandardScaler"],
            ["Random Forest", "n_estimators=200, min_samples_leaf=2, random_state=42"],
            ["HistGradientBoosting", "max_iter=250, learning_rate=0.06, max_leaf_nodes=31, min_samples_leaf=20, seed=42"],
            ["Ablación 1.º semestre", "30 variables (excluye las 6 variables del 2.º semestre), max_iter=200"],
            ["Importancia / Equidad", "permutation_importance (n_repeats=5, f1_macro) | subgrupos Gender y Scholarship"],
        ],
        [1.75, 4.8],
        caption="Tabla 2. Parámetros configurados por módulo.",
    )

    # =========================================================================
    # 6. RESULTADOS CUANTITATIVOS Y VISUALIZACIONES
    # =========================================================================
    wb.h1("6. Resultados Cuantitativos y Visualizaciones")
    wb.h2("6.1 Distribución del conjunto de datos")
    wb.para(
        "El conjunto real presenta un desbalance moderado: Graduate concentra casi la mitad de los registros (49.93%), "
        "Dropout representa casi un tercio (32.12%) y Enrolled es la clase minoritaria (17.95%). Por esta razón no basta "
        "reportar exactitud (accuracy) y se incluye Macro-F1, Recall por clase y matriz de confusión."
    )
    wb.add_figure(
        FIGURES_DIR / "01_distribucion_clases.png",
        "Figura 1. Distribución de las clases objetivo en data/data.csv (n = 4,424).",
    )

    wb.h2("6.2 Comparación de líneas base y modelos")
    rows_comp = []
    for r in comp:
        tm = r["test_metrics"]
        sel = " (Sel.)" if r["model_name"] == best_name else ""
        rows_comp.append([
            r["model_name"] + sel,
            f"{r['cv_macro_f1_mean']*100:.2f}% ± {r['cv_macro_f1_std']*100:.2f}%",
            f"{tm['accuracy']*100:.2f}%",
            f"{tm['macro_f1']*100:.2f}%",
            f"{tm['roc_auc_ovr_macro']*100:.2f}%",
        ])
    wb.add_table(
        ["Modelo", "CV Macro-F1 (Train)", "Acc. (Test)", "Macro-F1 (Test)", "ROC-AUC"],
        rows_comp,
        [2.4, 1.35, 0.9, 1.0, 0.9],
        caption="Tabla 3. Comparación en validación cruzada (n = 3,539) y prueba no vista (n = 885).",
    )
    wb.add_figure(
        FIGURES_DIR / "02_comparacion_modelos.png",
        "Figura 2. Comparación de Macro-F1 en CV, Macro-F1 en prueba no vista y exactitud.",
    )

    wb.h2("6.3 Desempeño por clase y matriz de confusión")
    rows_cls = []
    for cls in ["Dropout", "Enrolled", "Graduate"]:
        c = cls_rep[cls]
        rows_cls.append([
            cls,
            f"{c['precision']*100:.2f}%",
            f"{c['recall']*100:.2f}%",
            f"{c['f1-score']*100:.2f}%",
            f"{int(c['support'])}",
        ])
    wb.add_table(
        ["Clase", "Precision", "Recall", "F1-Score", "Soporte (Test)"],
        rows_cls,
        [1.75, 1.2, 1.2, 1.2, 1.2],
        caption=f"Tabla 4. Reporte por clase para {best_name} en prueba no vista (n = 885).",
    )
    wb.para(
        f"En la matriz de confusión (Figura 3), de los 284 alumnos que desertaron realmente, el modelo identificó "
        f"correctamente a {cm[0][0]} ({cm[0][0]/284*100:.1f}%), confundió {cm[0][1]} con Enrolled y {cm[0][2]} con "
        f"Graduate. En Graduate acertó {cm[2][2]} de 442 ({cm[2][2]/442*100:.1f}%), mientras que en Enrolled acertó "
        f"{cm[1][1]} de 159 ({cm[1][1]/159*100:.1f}%)."
    )
    wb.add_figure(
        FIGURES_DIR / "03_matriz_confusion.png",
        "Figura 3. Matriz de confusión en el conjunto de prueba no visto (n = 885).",
    )

    wb.h2("6.4 Importancia de variables y ablación de primer semestre")
    wb.add_figure(
        FIGURES_DIR / "04_importancia_variables.png",
        "Figura 4. Top 12 variables por caída promedio en Macro-F1 al permutar sobre prueba no vista.",
    )
    wb.para(
        "Las tres variables más influyentes fueron las materias aprobadas en 2.º semestre (caída de 0.1798 en Macro-F1 al "
        "permutar), mantener la colegiatura al corriente (0.0405) y las materias aprobadas en 1.º semestre (0.0317). "
        f"Al entrenar una variante de alerta temprana excluyendo las 6 variables del 2.º semestre ({ablation['num_features']} "
        f"variables restantes), el modelo alcanzó {ablation['accuracy']*100:.2f}% de exactitud, "
        f"{ablation['macro_f1']*100:.2f}% de Macro-F1, {ablation['roc_auc_ovr_macro']*100:.2f}% de ROC-AUC y "
        f"{ablation['dropout_recall']*100:.2f}% de Recall en deserción."
    )

    wb.h2("6.5 Casos representativos y casos límite")
    rows_cases = []
    for case in REPRESENTATIVE_CASES:
        pred = predict_student(case["input"], bundle)
        probs = pred["probabilities"]
        rows_cases.append([
            case["title"].split(":")[0],
            case["expected_class"],
            f"{pred['predicted_class']} ({pred['risk_level']})",
            f"D:{probs['Dropout']*100:.1f}% | E:{probs['Enrolled']*100:.1f}% | G:{probs['Graduate']*100:.1f}%",
        ])
    wb.add_table(
        ["Caso", "Esperado", "Predicho (Riesgo)", "Probabilidades"],
        rows_cases,
        [1.75, 0.95, 1.65, 2.2],
        caption="Tabla 5. Validación de los 4 casos representativos y límite en src/predict.py.",
    )

    # =========================================================================
    # 7. ANÁLISIS COMPARATIVO Y DISCUSIÓN
    # =========================================================================
    wb.h1("7. Análisis Comparativo y Discusión")
    wb.h2("7.1 HistGradientBoosting frente a Regresión Logística")
    wb.para(
        f"Aunque {best_name} obtuvo el mayor Macro-F1 promedio en validación cruzada (71.10% ± 1.40% frente a 70.01% ± "
        "1.56% de Regresión Logística), en la partición de prueba no vista Regresión Logística obtuvo métricas superiores "
        "(77.63% de exactitud y 70.36% de Macro-F1 frente a 75.37% y 68.76%). Esta diferencia muestra que las relaciones "
        "entre número de materias aprobadas, pago de colegiaturas y permanencia siguen tendencias casi monotónicas que un "
        "modelo lineal regularizado captura con menor varianza muestral. No se reentrenó ni se cambió la selección final "
        "después de ver la prueba para respetar la regla de no ajustar con datos de evaluación."
    )

    wb.h2("7.2 Dificultad de la clase intermedia Enrolled")
    wb.para(
        "La clase Enrolled presentó el F1 más bajo (46.46%) porque agrupa estudiantes que seguían inscritos al corte de "
        "recolección de datos, pero cuya trayectoria futura puede inclinarse hacia deserción (40 confundidos con Dropout) "
        "o hacia graduación (50 confundidos con Graduate). En términos prácticos, una alerta temprana debe vigilar sobre "
        "todo las probabilidades combinadas de Dropout y Enrolled cuando hay materias reprobadas."
    )

    wb.h2("7.3 Alcance con información únicamente del primer semestre")
    wb.para(
        "La ablación sin variables de segundo semestre solo perdió 2.04 puntos de exactitud (75.37% a 73.33%) y 1.41 puntos "
        "de Recall en deserción (72.54% a 71.13%). Esto confirma que desde el término del primer semestre existen señales "
        "suficientes para activar tutorías preventivas sin esperar un año escolar completo."
    )

    # =========================================================================
    # 8. PRUEBAS, ÉTICA, LIMITACIONES Y AMENAZAS A LA VALIDEZ
    # =========================================================================
    wb.h1("8. Pruebas, Ética, Limitaciones y Amenazas a la Validez")
    wb.h2("8.1 Pruebas automatizadas")
    wb.para("Se ejecutaron 7 pruebas con pytest (Python 3.13.14, pytest 9.2.0) y todas pasaron.")
    wb.add_table(
        ["Prueba", "Qué verifica"],
        [
            ["test_dataset_integrity", "Dimensiones (4424, 37), 0 nulos, 0 duplicados y 3 clases válidas"],
            ["test_metrics_summary_exists_and_beats_baseline", "Superación amplia del baseline Dummy y exactitud > 70%"],
            ["test_representative_and_edge_cases[caso_1_exito]", "Estudiante regular predicho como Graduate (riesgo BAJO)"],
            ["test_representative_and_edge_cases[caso_2_alto_riesgo]", "Adeudo y 0 aprobadas predichos como Dropout (riesgo ALTO)"],
            ["test_representative_and_edge_cases[caso_3_intermedio]", "Avance parcial predicho como Enrolled (riesgo MODERADO)"],
            ["test_representative_and_edge_cases[caso_4_limite]", "Caso extremo (0 inscritas, edad 55) manejado sin fallos"],
            ["test_invalid_inputs_raise_value_error", "Rechazo con ValueError de rangos inválidos e inconsistencias"],
        ],
        [3.35, 3.2],
        caption="Tabla 6. Pruebas automatizadas ejecutadas en tests/test_cases.py.",
    )

    wb.h2("8.2 Auditoría de sesgos, errores e implicaciones éticas")
    fair_rows = [
        [
            r["subgroup"],
            str(r["n_test"]),
            f"{r['accuracy']*100:.2f}%",
            f"{r['macro_f1']*100:.2f}%",
            f"{r['dropout_recall']*100:.2f}%",
        ]
        for r in fairness
    ]
    wb.add_table(
        ["Subgrupo (Test n = 885)", "n", "Accuracy", "Macro-F1", "Recall Dropout"],
        fair_rows,
        [2.05, 0.7, 1.25, 1.25, 1.3],
        caption="Tabla 7. Auditoría de desempeño por subgrupos de género y beca.",
    )
    wb.add_figure(
        FIGURES_DIR / "05_auditoria_equidad.png",
        "Figura 5. Comparación de métricas por género y condición de beca en prueba no vista.",
    )
    wb.item("Un Falso Negativo (78 alumnos en Dropout no alertados en prueba) implica perder la oportunidad de ayudar a tiempo; un Falso Positivo (21 graduados y 40 inscritos marcados como Dropout) tiene menor costo si la respuesta institucional es ofrecer tutoría voluntaria y nunca sancionar.", "Falsos Positivos vs. Negativos")
    wb.item("Aunque por género el Recall en Dropout es casi idéntico (72.66% femenino vs. 72.41% masculino), en estudiantes con beca baja a 57.89% frente a 73.58% sin beca. Esto ocurre porque el grupo becado tiene menor proporción histórica de abandono y el modelo tiende a subestimar su riesgo.", "Sesgo detectado por beca")
    wb.item("Supervisión humana obligatoria, explicación visible de factores, revisión adicional para becarios con reprobación parcial y uso exclusivo para apoyo académico para evitar estigmatización.", "Medidas de mitigación")
    wb.item("Se emplearon herramientas de IA generativa como apoyo en la estructuración del código modular, el diseño de la interfaz web y la revisión de redacción; todos los datos provienen del repositorio UCI y todas las métricas, gráficas y pruebas fueron ejecutadas y verificadas directamente en Python y pytest.", "Uso de herramientas generativas")

    wb.h2("8.3 Limitaciones y amenazas a la validez")
    wb.item("Los datos provienen de una sola institución portuguesa e incluyen indicadores macroeconómicos de ese periodo (desempleo, inflación, PIB), por lo que no deben aplicarse en otra universidad sin reentrenar.", "Validez externa")
    wb.item("El experimento reportado usa una única partición estratificada con semilla 42; particiones distintas pueden mover ligeramente la diferencia entre Regresión Logística e HistGradientBoosting.", "Sensibilidad a la partición")
    wb.item("La clase Enrolled abarca situaciones heterogéneas y limita el Macro-F1 general.", "Ambigüedad de clase")

    # =========================================================================
    # 9. CONCLUSIONES Y TRABAJO FUTURO
    # =========================================================================
    wb.h1("9. Conclusiones y Trabajo Futuro")
    wb.h2("9.1 Conclusiones")
    wb.item("Se implementó un prototipo completo y reproducible de aprendizaje supervisado sobre 4,424 registros reales bajo licencia CC BY 4.0.", "Sistema integrado")
    wb.item(f"HistGradientBoosting obtuvo 71.10% de Macro-F1 en CV y 68.76% en prueba no vista (75.37% exactitud, 87.89% ROC-AUC), superando ampliamente al baseline mayoritario (22.21% Macro-F1).", "Desempeño frente a línea base")
    wb.item("La comparación experimental mostró que Regresión Logística generalizó con 70.36% de Macro-F1 en prueba, confirmando el valor de contrastar modelos simples frente a ensambles.", "Análisis comparativo")
    wb.item("Las variables de aprobación de materias y cumplimiento de colegiaturas explican la mayor parte del riesgo, y la ablación de primer semestre mantuvo 85.48% de ROC-AUC.", "Alerta temprana")
    wb.item("La auditoría ética detectó menor sensibilidad de deserción en estudiantes con beca (57.89%), justificando controles humanos y revisión focalizada.", "Equidad")

    wb.h2("9.2 Trabajo futuro")
    wb.item("Calibrar umbrales específicos por subgrupo (en particular para estudiantes con beca) para mejorar el Recall sin disparar falsas alarmas.", "Calibración de equidad")
    wb.item("Evaluar validación cruzada repetida con múltiples semillas y comparar Regresión Logística con calibración de probabilidades.", "Estabilidad estadística")
    wb.item("Adaptar el esquema de variables a registros académicos locales de la universidad para validación en campo.", "Validación institucional")

    # =========================================================================
    # 10. REFERENCIAS Y ANEXOS TÉCNICOS
    # =========================================================================
    wb.h1("10. Referencias y Anexos Técnicos")
    wb.h2("10.1 Referencias")
    wb.para(
        "- Realinho, V., Machado, J., Baptista, L., & Martins, M. V. (2022). Predicting Student Dropout and Academic Success. "
        "Data, 7(11), 146. https://doi.org/10.3390/data7110146\n"
        "- UCI Machine Learning Repository (Dataset ID 697, CC BY 4.0): "
        "https://archive.ics.uci.edu/dataset/697/predict+students+dropout+and+academic+success\n"
        "- Pedregosa, F. et al. (2011). Scikit-learn: Machine Learning in Python. Journal of Machine Learning Research, 12, 2825–2830.\n"
        "- Apuntes y material de la materia Fundamentos de Inteligencia Artificial (Ing. Froylan Alanís)."
    )

    wb.h2("Anexo A. Comandos para reproducir los resultados")
    wb.code_block(
        "pip install -r requirements.txt\n"
        "python src/train_evaluate.py\n"
        "python src/predict.py\n"
        "python -m pytest -v tests/test_cases.py\n"
        "python src/generate_report.py\n"
        "python app.py"
    )

    wb.h2("Anexo B. Archivos y artefactos generados")
    wb.add_table(
        ["Archivo", "Descripción"],
        [
            ["models/model_bundle.joblib", "Pipeline entrenado y estadísticas de referencia"],
            ["models/metrics_summary.json", "Resultados de CV, test no visto, equidad y ablación"],
            ["reports/figures/01_distribucion_clases.png", "Distribución real de las 3 clases (n = 4,424)"],
            ["reports/figures/02_comparacion_modelos.png", "Comparación de modelos en CV y prueba"],
            ["reports/figures/03_matriz_confusion.png", "Matriz de confusión sobre prueba no vista (n = 885)"],
            ["reports/figures/04_importancia_variables.png", "Top 12 variables por importancia por permutación"],
            ["reports/figures/05_auditoria_equidad.png", "Auditoría de subgrupos por género y beca"],
        ],
        [3.1, 3.45],
    )

    DOCX_OUT.parent.mkdir(parents=True, exist_ok=True)
    doc.save(str(DOCX_OUT))
    return DOCX_OUT


if __name__ == "__main__":
    out = generate_docx()
    print(f"DOCX generated successfully at: {out}")
