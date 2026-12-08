"""Interactive local web prototype for SIAT-IA (zero extra web dependencies)."""

from __future__ import annotations

import json
import mimetypes
import sys
import threading
import webbrowser
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Dict

PROJECT_ROOT = Path(__file__).resolve().parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.predict import REPRESENTATIVE_CASES, load_bundle, predict_student

HOST = "127.0.0.1"
PORT = 8501
FIGURES_DIR = PROJECT_ROOT / "reports" / "figures"

HTML_PAGE = r"""<!DOCTYPE html>
<html lang="es">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Predicción de Riesgo Académico | Fundamentos de IA</title>
  <style>
    :root {
      --bg: #f4f6fa;
      --card: #ffffff;
      --ink: #1a2433;
      --muted: #5b677a;
      --primary: #1f4e78;
      --primary-light: #e8f0f8;
      --danger: #c93b3b;
      --danger-bg: #fdecec;
      --warn: #c77c14;
      --warn-bg: #fff5e5;
      --ok: #217a4b;
      --ok-bg: #eaf7ef;
      --border: #dce3ee;
    }
    * { box-sizing: border-box; }
    body {
      margin: 0;
      font-family: "Segoe UI", system-ui, -apple-system, sans-serif;
      background: var(--bg);
      color: var(--ink);
      line-height: 1.45;
    }
    header {
      background: linear-gradient(135deg, #163756 0%, #1f4e78 100%);
      color: #fff;
      padding: 18px 28px;
      box-shadow: 0 2px 10px rgba(0,0,0,0.12);
    }
    header h1 { margin: 0; font-size: 1.35rem; font-weight: 700; }
    header p { margin: 4px 0 0; font-size: 0.9rem; opacity: 0.9; }
    .tabs {
      display: flex;
      gap: 8px;
      background: #fff;
      padding: 10px 28px;
      border-bottom: 1px solid var(--border);
    }
    .tab-btn {
      border: 1px solid var(--border);
      background: #f8fafc;
      color: var(--ink);
      padding: 8px 16px;
      border-radius: 8px;
      cursor: pointer;
      font-weight: 600;
      font-size: 0.9rem;
    }
    .tab-btn.active {
      background: var(--primary);
      color: #fff;
      border-color: var(--primary);
    }
    .container { max-width: 1220px; margin: 20px auto; padding: 0 20px 40px; }
    .hidden { display: none !important; }
    .preset-bar {
      background: var(--card);
      border: 1px solid var(--border);
      border-radius: 12px;
      padding: 14px 18px;
      margin-bottom: 18px;
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      gap: 10px;
    }
    .preset-bar span { font-weight: 700; font-size: 0.9rem; color: var(--primary); margin-right: 4px; }
    .preset-btn {
      border: 1px solid #bfd0e6;
      background: var(--primary-light);
      color: var(--primary);
      padding: 7px 12px;
      border-radius: 8px;
      cursor: pointer;
      font-weight: 600;
      font-size: 0.84rem;
    }
    .preset-btn:hover { background: #d6e6f5; }
    .grid {
      display: grid;
      grid-template-columns: 1.2fr 1fr;
      gap: 20px;
      align-items: start;
    }
    @media (max-width: 920px) { .grid { grid-template-columns: 1fr; } }
    .card {
      background: var(--card);
      border: 1px solid var(--border);
      border-radius: 12px;
      padding: 20px;
      box-shadow: 0 1px 4px rgba(16, 24, 40, 0.04);
    }
    .card h2 { margin: 0 0 14px; font-size: 1.08rem; color: var(--primary); }
    .section-title {
      font-size: 0.84rem;
      text-transform: uppercase;
      letter-spacing: 0.04em;
      color: var(--muted);
      margin: 14px 0 8px;
      border-bottom: 1px solid var(--border);
      padding-bottom: 4px;
      font-weight: 700;
    }
    .form-grid {
      display: grid;
      grid-template-columns: repeat(2, minmax(0, 1fr));
      gap: 12px;
    }
    @media (max-width: 600px) { .form-grid { grid-template-columns: 1fr; } }
    label { display: block; font-size: 0.82rem; font-weight: 600; color: #334155; margin-bottom: 4px; }
    input, select {
      width: 100%;
      padding: 8px 10px;
      border: 1px solid #cbd5e1;
      border-radius: 8px;
      font-size: 0.9rem;
      background: #fff;
    }
    .submit-row { margin-top: 18px; display: flex; gap: 10px; }
    .btn-primary {
      flex: 1;
      background: var(--primary);
      color: #fff;
      border: none;
      padding: 11px 18px;
      border-radius: 8px;
      font-size: 0.95rem;
      font-weight: 700;
      cursor: pointer;
    }
    .btn-primary:hover { background: #163a5a; }
    .badge {
      display: inline-block;
      padding: 5px 12px;
      border-radius: 999px;
      font-size: 0.82rem;
      font-weight: 700;
    }
    .badge-ALTO { background: var(--danger-bg); color: var(--danger); }
    .badge-MODERADO { background: var(--warn-bg); color: var(--warn); }
    .badge-BAJO { background: var(--ok-bg); color: var(--ok); }
    .prob-row { margin: 10px 0; }
    .prob-head { display: flex; justify-content: space-between; font-size: 0.86rem; font-weight: 600; margin-bottom: 4px; }
    .bar-track { height: 11px; background: #e9eef5; border-radius: 999px; overflow: hidden; }
    .bar-fill { height: 100%; transition: width 0.35s ease; }
    .driver-item {
      border-left: 4px solid var(--primary);
      background: #f8fafc;
      padding: 8px 12px;
      border-radius: 6px;
      margin-bottom: 8px;
      font-size: 0.86rem;
    }
    .driver-Riesgo { border-left-color: var(--danger); background: #fff8f8; }
    .driver-Favorable { border-left-color: var(--ok); background: #f4fbf7; }
    .driver-Mixto { border-left-color: var(--warn); background: #fffaf2; }
    .action-box {
      margin-top: 14px;
      padding: 12px;
      border-radius: 8px;
      background: #f1f5f9;
      border: 1px solid #cbd5e1;
      font-size: 0.88rem;
    }
    .error-box {
      background: var(--danger-bg);
      color: var(--danger);
      border: 1px solid #f5bcbc;
      padding: 10px 14px;
      border-radius: 8px;
      margin-bottom: 12px;
      font-size: 0.88rem;
      font-weight: 600;
    }
    table { width: 100%; border-collapse: collapse; font-size: 0.88rem; margin-top: 10px; }
    th, td { border-bottom: 1px solid var(--border); padding: 8px 10px; text-align: left; }
    th { background: #f8fafc; color: var(--primary); font-weight: 700; }
    .charts-grid { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 16px; margin-top: 18px; }
    @media (max-width: 900px) { .charts-grid { grid-template-columns: 1fr; } }
    .chart-card img { width: 100%; height: auto; border-radius: 8px; border: 1px solid var(--border); }
    .kpi-grid { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 12px; margin-bottom: 16px; }
    @media (max-width: 800px) { .kpi-grid { grid-template-columns: repeat(2, 1fr); } }
    .kpi { background: var(--card); border: 1px solid var(--border); border-radius: 10px; padding: 14px; }
    .kpi .val { font-size: 1.35rem; font-weight: 800; color: var(--primary); }
    .kpi .lbl { font-size: 0.8rem; color: var(--muted); }
  </style>
</head>
<body>
  <header>
    <h1>Sistema de Predicción Temprana de Riesgo Académico</h1>
    <p>Universidad Tecnológica de Aguascalientes — Fundamentos de Inteligencia Artificial | Emiliano Hernandez Garcia</p>
  </header>

  <div class="tabs">
    <button class="tab-btn active" onclick="switchTab('simulador', this)">Evaluador de Estudiante (Flujo Entrada → Salida)</button>
    <button class="tab-btn" onclick="switchTab('evidencia', this)">Métricas, Comparación y Gráficas</button>
  </div>

  <div class="container">
    <section id="tab-simulador">
      <div class="preset-bar">
        <span>Casos de prueba rápidos:</span>
        <div id="preset-buttons" style="display:flex;flex-wrap:wrap;gap:8px;"></div>
      </div>

      <div id="case-note" style="font-size:0.86rem;color:#475569;margin-bottom:12px;"></div>

      <div class="grid">
        <div class="card">
          <h2>1. Datos de Entrada del Estudiante</h2>
          <form id="student-form" onsubmit="event.preventDefault(); runPrediction();">
            <div class="section-title">Primer Semestre</div>
            <div class="form-grid">
              <div><label>Materias inscritas (1.º sem)</label><input type="number" step="1" min="0" max="30" id="f_u1_enr" value="6"></div>
              <div><label>Evaluaciones presentadas (1.º sem)</label><input type="number" step="1" min="0" max="60" id="f_u1_eval" value="6"></div>
              <div><label>Materias aprobadas (1.º sem)</label><input type="number" step="1" min="0" max="30" id="f_u1_app" value="6"></div>
              <div><label>Promedio 1.º sem (0–20)</label><input type="number" step="0.1" min="0" max="20" id="f_u1_grd" value="14.5"></div>
            </div>

            <div class="section-title">Segundo Semestre</div>
            <div class="form-grid">
              <div><label>Materias inscritas (2.º sem)</label><input type="number" step="1" min="0" max="30" id="f_u2_enr" value="6"></div>
              <div><label>Evaluaciones presentadas (2.º sem)</label><input type="number" step="1" min="0" max="60" id="f_u2_eval" value="6"></div>
              <div><label>Materias aprobadas (2.º sem)</label><input type="number" step="1" min="0" max="30" id="f_u2_app" value="6"></div>
              <div><label>Promedio 2.º sem (0–20)</label><input type="number" step="0.1" min="0" max="20" id="f_u2_grd" value="14.8"></div>
            </div>

            <div class="section-title">Admisión y Situación Financiera</div>
            <div class="form-grid">
              <div><label>Calificación de admisión (0–200)</label><input type="number" step="0.5" min="0" max="200" id="f_adm" value="140"></div>
              <div><label>Promedio previo (0–200)</label><input type="number" step="0.5" min="0" max="200" id="f_prev" value="142"></div>
              <div><label>Edad al ingreso</label><input type="number" step="1" min="15" max="90" id="f_age" value="19"></div>
              <div>
                <label>Modalidad de asistencia</label>
                <select id="f_day">
                  <option value="1">Diurno (1)</option>
                  <option value="0">Vespertino / Nocturno (0)</option>
                </select>
              </div>
              <div>
                <label>Colegiatura al corriente</label>
                <select id="f_tuition">
                  <option value="1">Sí (1)</option>
                  <option value="0">No (0)</option>
                </select>
              </div>
              <div>
                <label>Adeudo financiero (Debtor)</label>
                <select id="f_debtor">
                  <option value="0">No (0)</option>
                  <option value="1">Sí (1)</option>
                </select>
              </div>
              <div>
                <label>Cuenta con beca</label>
                <select id="f_schol">
                  <option value="1">Sí (1)</option>
                  <option value="0">No (0)</option>
                </select>
              </div>
            </div>

            <div class="submit-row">
              <button type="submit" class="btn-primary">Analizar Riesgo Académico</button>
            </div>
          </form>
        </div>

        <div class="card">
          <h2>2. Resultado Inteligente y Explicabilidad</h2>
          <div id="error-box" class="error-box hidden"></div>
          <div id="result-panel">
            <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:12px;">
              <div>
                <div style="font-size:0.8rem;color:var(--muted);font-weight:600;">CLASE PREDICHA</div>
                <div id="res-class" style="font-size:1.55rem;font-weight:800;color:var(--primary);">—</div>
              </div>
              <span id="res-badge" class="badge badge-BAJO">RIESGO —</span>
            </div>

            <div class="section-title">Probabilidades Estimadas</div>
            <div class="prob-row">
              <div class="prob-head"><span>Dropout (Deserción)</span><span id="p-drop-txt">0%</span></div>
              <div class="bar-track"><div id="p-drop-bar" class="bar-fill" style="width:0%;background:#c93b3b;"></div></div>
            </div>
            <div class="prob-row">
              <div class="prob-head"><span>Enrolled (Inscrito / Seguimiento)</span><span id="p-enr-txt">0%</span></div>
              <div class="bar-track"><div id="p-enr-bar" class="bar-fill" style="width:0%;background:#d98a16;"></div></div>
            </div>
            <div class="prob-row">
              <div class="prob-head"><span>Graduate (Graduación)</span><span id="p-grad-txt">0%</span></div>
              <div class="bar-track"><div id="p-grad-bar" class="bar-fill" style="width:0%;background:#217a4b;"></div></div>
            </div>

            <div class="section-title">Factores Explicativos Principales</div>
            <div id="drivers-list"></div>

            <div class="action-box">
              <strong>Acción recomendada (Supervisión Humana):</strong>
              <div id="res-action" style="margin-top:4px;"></div>
            </div>
            <div id="res-model" style="margin-top:10px;font-size:0.78rem;color:var(--muted);"></div>
          </div>
        </div>
      </div>
    </section>

    <section id="tab-evidencia" class="hidden">
      <div class="kpi-grid" id="kpi-grid"></div>
      <div class="card">
        <h2>Comparación de Líneas Base vs. Modelos Avanzados (Seed = 42)</h2>
        <table>
          <thead>
            <tr>
              <th>Modelo</th>
              <th>CV 5-Fold Macro-F1 (Train)</th>
              <th>Exactitud (Test n=885)</th>
              <th>Macro-F1 (Test n=885)</th>
              <th>ROC-AUC Macro</th>
            </tr>
          </thead>
          <tbody id="comparison-tbody"></tbody>
        </table>
      </div>
      <div class="charts-grid">
        <div class="card chart-card"><h2>Distribución Real del Dataset</h2><img src="/figures/01_distribucion_clases.png" alt="Distribución de clases"></div>
        <div class="card chart-card"><h2>Comparación de Modelos</h2><img src="/figures/02_comparacion_modelos.png" alt="Comparación de modelos"></div>
        <div class="card chart-card"><h2>Matriz de Confusión (Test No Visto)</h2><img src="/figures/03_matriz_confusion.png" alt="Matriz de confusión"></div>
        <div class="card chart-card"><h2>Variables Más Influyentes</h2><img src="/figures/04_importancia_variables.png" alt="Importancia de variables"></div>
        <div class="card chart-card"><h2>Auditoría de Sesgo y Equidad</h2><img src="/figures/05_auditoria_equidad.png" alt="Auditoría de equidad"></div>
      </div>
    </section>
  </div>

  <script>
    let PRESETS = [];

    function switchTab(name, btn) {
      document.getElementById("tab-simulador").classList.toggle("hidden", name !== "simulador");
      document.getElementById("tab-evidencia").classList.toggle("hidden", name !== "evidencia");
      document.querySelectorAll(".tab-btn").forEach(b => b.classList.remove("active"));
      btn.classList.add("active");
    }

    function readFormPayload() {
      return {
        "Curricular units 1st sem (enrolled)": Number(document.getElementById("f_u1_enr").value),
        "Curricular units 1st sem (evaluations)": Number(document.getElementById("f_u1_eval").value),
        "Curricular units 1st sem (approved)": Number(document.getElementById("f_u1_app").value),
        "Curricular units 1st sem (grade)": Number(document.getElementById("f_u1_grd").value),
        "Curricular units 2nd sem (enrolled)": Number(document.getElementById("f_u2_enr").value),
        "Curricular units 2nd sem (evaluations)": Number(document.getElementById("f_u2_eval").value),
        "Curricular units 2nd sem (approved)": Number(document.getElementById("f_u2_app").value),
        "Curricular units 2nd sem (grade)": Number(document.getElementById("f_u2_grd").value),
        "Admission grade": Number(document.getElementById("f_adm").value),
        "Previous qualification (grade)": Number(document.getElementById("f_prev").value),
        "Age at enrollment": Number(document.getElementById("f_age").value),
        "Daytime/evening attendance": Number(document.getElementById("f_day").value),
        "Tuition fees up to date": Number(document.getElementById("f_tuition").value),
        "Debtor": Number(document.getElementById("f_debtor").value),
        "Scholarship holder": Number(document.getElementById("f_schol").value)
      };
    }

    function applyPreset(preset) {
      const d = preset.input;
      document.getElementById("f_u1_enr").value = d["Curricular units 1st sem (enrolled)"];
      document.getElementById("f_u1_eval").value = d["Curricular units 1st sem (evaluations)"];
      document.getElementById("f_u1_app").value = d["Curricular units 1st sem (approved)"];
      document.getElementById("f_u1_grd").value = d["Curricular units 1st sem (grade)"];
      document.getElementById("f_u2_enr").value = d["Curricular units 2nd sem (enrolled)"];
      document.getElementById("f_u2_eval").value = d["Curricular units 2nd sem (evaluations)"];
      document.getElementById("f_u2_app").value = d["Curricular units 2nd sem (approved)"];
      document.getElementById("f_u2_grd").value = d["Curricular units 2nd sem (grade)"];
      document.getElementById("f_adm").value = d["Admission grade"];
      document.getElementById("f_prev").value = d["Previous qualification (grade)"];
      document.getElementById("f_age").value = d["Age at enrollment"];
      document.getElementById("f_day").value = String(d["Daytime/evening attendance"]);
      document.getElementById("f_tuition").value = String(d["Tuition fees up to date"]);
      document.getElementById("f_debtor").value = String(d["Debtor"]);
      document.getElementById("f_schol").value = String(d["Scholarship holder"]);
      document.getElementById("case-note").textContent = `${preset.title} — ${preset.description}`;
      runPrediction();
    }

    async function runPrediction() {
      const errBox = document.getElementById("error-box");
      errBox.classList.add("hidden");
      try {
        const resp = await fetch("/api/predict", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(readFormPayload())
        });
        const data = await resp.json();
        if (!resp.ok) {
          errBox.textContent = data.error || "Error de validación";
          errBox.classList.remove("hidden");
          return;
        }
        const clsMap = {
          "Dropout": "Dropout (Deserción)",
          "Enrolled": "Enrolled (Inscrito)",
          "Graduate": "Graduate (Graduado)"
        };
        document.getElementById("res-class").textContent = clsMap[data.predicted_class] || data.predicted_class;
        const badge = document.getElementById("res-badge");
        badge.textContent = `RIESGO ${data.risk_level}`;
        badge.className = `badge badge-${data.risk_level}`;

        const pD = (data.probabilities.Dropout * 100).toFixed(1) + "%";
        const pE = (data.probabilities.Enrolled * 100).toFixed(1) + "%";
        const pG = (data.probabilities.Graduate * 100).toFixed(1) + "%";
        document.getElementById("p-drop-txt").textContent = pD;
        document.getElementById("p-drop-bar").style.width = pD;
        document.getElementById("p-enr-txt").textContent = pE;
        document.getElementById("p-enr-bar").style.width = pE;
        document.getElementById("p-grad-txt").textContent = pG;
        document.getElementById("p-grad-bar").style.width = pG;

        const dList = document.getElementById("drivers-list");
        dList.innerHTML = "";
        data.top_drivers.forEach(item => {
          const div = document.createElement("div");
          div.className = `driver-item driver-${item.impact}`;
          div.innerHTML = `<strong>${item.factor} (${item.impact}):</strong> ${item.detail}`;
          dList.appendChild(div);
        });

        document.getElementById("res-action").textContent = data.recommended_action;
        document.getElementById("res-model").textContent = `Modelo activo: ${data.model_used} | Los campos institucionales no mostrados usan la mediana/moda del conjunto de entrenamiento.`;
      } catch (e) {
        errBox.textContent = "No se pudo conectar con el servidor local.";
        errBox.classList.remove("hidden");
      }
    }

    async function init() {
      const [presetsResp, summaryResp] = await Promise.all([
        fetch("/api/presets"),
        fetch("/api/summary")
      ]);
      PRESETS = await presetsResp.json();
      const summary = await summaryResp.json();

      const pBar = document.getElementById("preset-buttons");
      PRESETS.forEach((p, idx) => {
        const b = document.createElement("button");
        b.type = "button";
        b.className = "preset-btn";
        b.textContent = p.title.split(":")[0];
        b.onclick = () => applyPreset(p);
        pBar.appendChild(b);
      });

      const bestRow = summary.model_comparison.find(r => r.model_name === summary.best_model_name);
      const kpi = document.getElementById("kpi-grid");
      kpi.innerHTML = `
        <div class="kpi"><div class="val">${summary.dataset.rows.toLocaleString()}</div><div class="lbl">Estudiantes reales (UCI 697)</div></div>
        <div class="kpi"><div class="val">${summary.best_model_name}</div><div class="lbl">Mejor modelo (CV 5-Fold)</div></div>
        <div class="kpi"><div class="val">${(bestRow.test_metrics.accuracy * 100).toFixed(2)}%</div><div class="lbl">Exactitud en Test (n=${summary.dataset.test_rows})</div></div>
        <div class="kpi"><div class="val">${(bestRow.test_metrics.roc_auc_ovr_macro * 100).toFixed(2)}%</div><div class="lbl">ROC-AUC Macro (Test)</div></div>
      `;

      const tbody = document.getElementById("comparison-tbody");
      summary.model_comparison.forEach(r => {
        const tr = document.createElement("tr");
        const isBest = r.model_name === summary.best_model_name;
        tr.innerHTML = `
          <td><strong>${r.model_name}${isBest ? " (Seleccionado)" : ""}</strong></td>
          <td>${(r.cv_macro_f1_mean * 100).toFixed(2)}% ± ${(r.cv_macro_f1_std * 100).toFixed(2)}%</td>
          <td>${(r.test_metrics.accuracy * 100).toFixed(2)}%</td>
          <td>${(r.test_metrics.macro_f1 * 100).toFixed(2)}%</td>
          <td>${(r.test_metrics.roc_auc_ovr_macro * 100).toFixed(2)}%</td>
        `;
        tbody.appendChild(tr);
      });

      if (PRESETS.length > 0) applyPreset(PRESETS[0]);
    }

    init();
  </script>
</body>
</html>
"""


def make_handler(bundle: Dict[str, Any]):
    """Create HTTP handler bound to loaded model bundle."""

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, format: str, *args: Any) -> None:
            return  # Keep console clean

        def _send_json(self, status: int, payload: Any) -> None:
            body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self) -> None:
            if self.path == "/" or self.path.startswith("/?"):
                body = HTML_PAGE.encode("utf-8")
                self.send_response(HTTPStatus.OK)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
                return

            if self.path == "/api/presets":
                self._send_json(HTTPStatus.OK, REPRESENTATIVE_CASES)
                return

            if self.path == "/api/summary":
                self._send_json(HTTPStatus.OK, bundle["summary"])
                return

            if self.path.startswith("/figures/"):
                filename = Path(self.path).name
                fig_path = FIGURES_DIR / filename
                if fig_path.exists() and fig_path.is_file():
                    mime, _ = mimetypes.guess_type(str(fig_path))
                    data = fig_path.read_bytes()
                    self.send_response(HTTPStatus.OK)
                    self.send_header("Content-Type", mime or "image/png")
                    self.send_header("Content-Length", str(len(data)))
                    self.end_headers()
                    self.wfile.write(data)
                    return

            self.send_error(HTTPStatus.NOT_FOUND, "Not Found")

        def do_POST(self) -> None:
            if self.path == "/api/predict":
                length = int(self.headers.get("Content-Length", "0"))
                raw = self.rfile.read(length)
                try:
                    payload = json.loads(raw.decode("utf-8"))
                    result = predict_student(payload, bundle)
                    self._send_json(HTTPStatus.OK, result)
                except ValueError as exc:
                    self._send_json(HTTPStatus.BAD_REQUEST, {"error": str(exc)})
                except Exception as exc:  # pragma: no cover
                    self._send_json(HTTPStatus.INTERNAL_SERVER_ERROR, {"error": f"Error interno: {exc}"})
                return

            self.send_error(HTTPStatus.NOT_FOUND, "Not Found")

    return Handler


def main(open_browser: bool = True) -> None:
    """Start local interactive prototype server."""
    bundle = load_bundle()
    server = ThreadingHTTPServer((HOST, PORT), make_handler(bundle))
    url = f"http://{HOST}:{PORT}"
    print(f"SIAT-IA Prototipo activo en: {url}")
    print("Presiona Ctrl+C para detener el servidor.")
    if open_browser:
        threading.Timer(0.8, lambda: webbrowser.open(url)).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nServidor detenido correctamente.")
        server.server_close()


if __name__ == "__main__":
    main(open_browser="--no-browser" not in sys.argv)
