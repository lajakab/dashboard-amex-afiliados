import calendar
from datetime import date, datetime, timedelta
import math
import re
import holidays
import numpy as np
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import streamlit as st

st.set_page_config(page_title="Informe Gerencial & Operativo Amex", layout="wide")

# CSS para Tarjetas Gerenciales, Contenedores, Centrado Absoluto y Panel Gerencial
st.markdown(
    """
<style>
    .kpi-card {
        background-color: #ffffff;
        border: 1px solid #e2e8f0;
        border-radius: 8px;
        padding: 12px 14px;
        box-shadow: 0 1px 3px rgba(0,0,0,0.04);
        margin-bottom: 6px;
    }
    .kpi-title {
        font-size: 11px;
        color: #64748b;
        font-weight: 700;
        text-transform: uppercase;
        letter-spacing: 0.5px;
        margin-bottom: 2px;
    }
    .kpi-value {
        font-size: 24px;
        font-weight: 800;
        color: #0f172a;
        line-height: 1.1;
    }
    .kpi-subtext {
        font-size: 11px;
        color: #475569;
        margin-top: 3px;
    }
    .kpi-badge-success { color: #22c55e; font-weight: 700; }
    .kpi-badge-warning { color: #f59e0b; font-weight: 700; }
    .kpi-badge-danger { color: #ef4444; font-weight: 700; }

    .table-card {
        background-color: #f8fafc;
        border: 1px solid #cbd5e1;
        border-radius: 8px;
        padding: 10px 12px;
        height: 100%;
    }
    .table-card-row {
        display: flex;
        justify-content: space-between;
        padding: 4px 0;
        border-bottom: 1px solid #e2e8f0;
        font-size: 12px;
    }
    .table-card-row:last-child { border-bottom: none; }
    
    /* Forzar centrado absoluto de celdas y encabezados en la tabla */
    [data-testid="stDataFrame"] td, 
    [data-testid="stDataFrame"] th,
    div[data-testid="stDataFrame"] div[role="gridcell"],
    div[data-testid="stDataFrame"] div[role="columnheader"] {
        text-align: center !important;
        justify-content: center !important;
    }

    /* Estilos Especiales para la Ficha Gerencial de Diagnóstico de Desviación */
    .diag-box {
        background-color: #ffffff;
        border: 1.5px solid #cbd5e1;
        border-radius: 10px;
        padding: 16px 20px;
        box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.05);
        margin-top: 10px;
    }
    .diag-header {
        font-size: 15px;
        font-weight: 800;
        color: #1e293b;
        border-bottom: 2px solid #e2e8f0;
        padding-bottom: 8px;
        margin-bottom: 12px;
    }

    /* Ficha Gerencial Diferenciada para Funnel */
    .diag-box-funnel {
        background-color: #f8fafc;
        border: 1.5px solid #6366f1;
        border-radius: 10px;
        padding: 16px 20px;
        box-shadow: 0 4px 8px -1px rgba(99, 102, 241, 0.1);
        margin-top: 15px;
    }
    .diag-header-funnel {
        font-size: 15px;
        font-weight: 800;
        color: #312e81;
        border-bottom: 2px solid #c7d2fe;
        padding-bottom: 8px;
        margin-bottom: 12px;
    }

    .arrow-badge-up {
        background-color: #dcfce7;
        color: #15803d;
        font-weight: 800;
        padding: 4px 10px;
        border-radius: 6px;
        font-size: 14px;
        display: inline-block;
    }
    .arrow-badge-down {
        background-color: #fee2e2;
        color: #b91c1c;
        font-weight: 800;
        padding: 4px 10px;
        border-radius: 6px;
        font-size: 14px;
        display: inline-block;
    }
    .causal-item {
        font-size: 13px;
        color: #334155;
        margin-bottom: 6px;
        line-height: 1.4;
    }
</style>
""",
    unsafe_allow_html=True,
)

# Interpolación en 2 puntos
def interpolate_color_2pt(val, vmin, vmax, rgb_low, rgb_high):
  if pd.isna(val) or vmin == vmax:
    return ""
  norm = (val - vmin) / (vmax - vmin)
  norm = max(0.0, min(1.0, norm))
  r = int(rgb_low[0] + norm * (rgb_high[0] - rgb_low[0]))
  g = int(rgb_low[1] + norm * (rgb_high[1] - rgb_low[1]))
  b = int(rgb_low[2] + norm * (rgb_high[2] - rgb_low[2]))
  return f"background-color: rgb({r}, {g}, {b}); color: #0f172a;"

# Interpolación en 3 puntos con Naranja Intermedio
def interpolate_color_3pt(val, vmin, vmax, rgb_low, rgb_mid, rgb_high):
  if pd.isna(val) or vmin == vmax:
    return ""
  norm = (val - vmin) / (vmax - vmin)
  norm = max(0.0, min(1.0, norm))
  if norm <= 0.5:
    t = norm / 0.5
    r = int(rgb_low[0] + t * (rgb_mid[0] - rgb_low[0]))
    g = int(rgb_low[1] + t * (rgb_mid[1] - rgb_low[1]))
    b = int(rgb_low[2] + t * (rgb_mid[2] - rgb_low[2]))
  else:
    t = (norm - 0.5) / 0.5
    r = int(rgb_mid[0] + t * (rgb_high[0] - rgb_mid[0]))
    g = int(rgb_mid[1] + t * (rgb_high[1] - rgb_mid[1]))
    b = int(rgb_mid[2] + t * (rgb_high[2] - rgb_mid[2]))
  return f"background-color: rgb({r}, {g}, {b}); color: #0f172a;"

# Termómetros visuales
def render_pila_bar(pct):
  c1 = "#ef4444" if pct > 0 else "#e2e8f0"
  c2 = "#f59e0b" if pct >= 0.25 else "#e2e8f0"
  c3 = "#84cc16" if pct >= 0.50 else "#e2e8f0"
  c4 = "#22c55e" if pct >= 0.75 else "#e2e8f0"
  return f"""<div style="display:flex; gap:3px; height:7px; width:100%; margin-top:8px;">
        <div style="flex:1; background:{c1}; border-radius:3px 0 0 3px;"></div>
        <div style="flex:1; background:{c2};"></div>
        <div style="flex:1; background:{c3};"></div>
        <div style="flex:1; background:{c4}; border-radius:0 3px 3px 0;"></div>
    </div>"""

def render_gauge_svg(pct):
  p = min(max(pct, 0.0), 1.0)
  rad = p * math.pi
  nx = 50 - 28 * math.cos(rad)
  ny = 42 - 28 * math.sin(rad)
  return f"""<div style="text-align:center; margin-top:4px;">
        <svg width="85" height="46" viewBox="0 0 100 50">
            <path d="M 12 42 A 38 38 0 0 1 36.8 11.2" fill="none" stroke="#ef4444" stroke-width="7" stroke-linecap="round"/>
            <path d="M 36.8 11.2 A 38 38 0 0 1 63.2 11.2" fill="none" stroke="#f59e0b" stroke-width="7"/>
            <path d="M 63.2 11.2 A 38 38 0 0 1 88 42" fill="none" stroke="#22c55e" stroke-width="7" stroke-linecap="round"/>
            <circle cx="50" cy="42" r="3.5" fill="#0f172a"/>
            <line x1="50" y1="42" x2="{nx:.1f}" y2="{ny:.1f}" stroke="#0f172a" stroke-width="2.5" stroke-linecap="round"/>
        </svg>
    </div>"""

@st.cache_data
def cargar_pestanas():
  def load_pq(name):
    try:
      return pd.read_parquet(name)
    except Exception:
      return pd.DataFrame()

  df_c = load_pq("calls.parquet")
  if df_c.empty:
    df_c = load_pq("llamadas.parquet")

  return (
      load_pq("ventas.parquet"),
      load_pq("planta.parquet"),
      load_pq("seg_ppto.parquet"),
      load_pq("malla_día.parquet"),
      df_c,
  )

@st.cache_data
def cargar_distribucion():
  nombres_posibles = [
      "DISTRIBUCION AMEX.xlsx",
      "DISTRIBUCIÓN AMEX.xlsx",
      "distribucion_amex.xlsx",
      "distribucion.xlsx",
      "distribucion.parquet",
  ]
  for nombre in nombres_posibles:
    try:
      if nombre.endswith(".parquet"):
        df = pd.read_parquet(nombre)
      else:
        df = pd.read_excel(nombre)
      if not df.empty:
        return df
    except Exception:
      continue
  return pd.DataFrame()

df_ventas, df_planta, df_ppto, df_malla, df_calls = cargar_pestanas()
df_distribucion = cargar_distribucion()

# =========================================================================
# ⚙️ PREPROCESAMIENTO GLOBAL DE DF_VENTAS Y LLAMADAS
# =========================================================================
col_id_dist = None
col_sup_dist = None
col_agt_dist = None

if not df_distribucion.empty:
  col_id_dist = next((c for c in df_distribucion.columns if str(c).strip().lower() in ["id_per", "id_user", "id"]), None)
  col_sup_dist = next((c for c in df_distribucion.columns if str(c).strip().lower() in ["supervisor", "supervisores"]), None)
  col_agt_dist = next((c for c in df_distribucion.columns if str(c).strip().lower() in ["agente", "asesor", "nombre"]), None)

  if col_id_dist:
    df_distribucion["id_per_clean"] = pd.to_numeric(df_distribucion[col_id_dist], errors="coerce")
    if col_sup_dist: df_distribucion["Supervisor"] = df_distribucion[col_sup_dist]
    if col_agt_dist: df_distribucion["agente"] = df_distribucion[col_agt_dist]

if not df_calls.empty:
  col_c_id = next((c for c in df_calls.columns if str(c).strip().lower() in ["id_user", "id_per", "id", "c"]), df_calls.columns[2] if len(df_calls.columns) > 2 else None)
  col_c_val = next((c for c in df_calls.columns if str(c).strip().lower() in ["calls", "llamadas_totales", "llamadas", "val", "e"]), df_calls.columns[4] if len(df_calls.columns) > 4 else None)
  col_c_f = next((c for c in df_calls.columns if str(c).strip().lower() in ["fecha", "f_call", "fecha_llamada", "d"]), df_calls.columns[3] if len(df_calls.columns) > 3 else None)

  df_calls["id_per_clean"] = pd.to_numeric(df_calls[col_c_id], errors="coerce") if col_c_id else np.nan
  df_calls["F_CALL"] = pd.to_datetime(df_calls[col_c_f], errors="coerce").dt.date if col_c_f else pd.NaT
  df_calls["Calls_Val"] = pd.to_numeric(df_calls[col_c_val], errors="coerce").fillna(0) if col_c_val else 0

if not df_ventas.empty and len(df_ventas.columns) > 40:
  # AJUSTE: E (índice 4) -> F (índice 5) para fecha_vta
  col_fvta = next((i for i, c in enumerate(df_ventas.columns) if str(c).strip().upper() in ["FECHA_VTA", "FECHA VENTA", "F_VTA", "FECHA_VENTA", "FECHA VTA"]), 5 if len(df_ventas.columns) > 5 else 4)
  # AJUSTE: C (índice 2) -> D (índice 3) para ESTADO / LEAD EFECTIVO
  col_d_has_le = (len(df_ventas.columns) > 3 and (df_ventas.iloc[:, 3].astype(str).str.strip().str.upper() == "LEAD EFECTIVO").any())
  col_estado = (3 if col_d_has_le else next((i for i, c in enumerate(df_ventas.columns) if str(c).strip().upper() in ["ESTATUS_VAL", "ESTADO", "ESTADO LEAD", "ESTADO_LEAD", "STATUS"]), 3 if len(df_ventas.columns) > 3 else 7))
  col_dec = next((i for i, c in enumerate(df_ventas.columns) if str(c).strip().upper() in ["DECISION", "DECISIÓN", "AT", "DECISION FINAL", "ESTADO DECISION", "DECISION_FINAL"]), 45)
  col_bx = 75 if len(df_ventas.columns) > 75 else -1

  df_ventas["F_VTA"] = pd.to_datetime(df_ventas.iloc[:, col_fvta], errors="coerce").dt.date
  df_ventas["ESTADO"] = df_ventas.iloc[:, col_estado].astype(str).str.strip().str.upper()
  df_ventas["DECISION"] = df_ventas.iloc[:, col_dec].astype(str).str.strip().str.upper()

  if col_bx != -1:
    bx_str = df_ventas.iloc[:, col_bx].astype(str).str.strip()
    df_ventas["BX_EMPTY"] = (df_ventas.iloc[:, col_bx].isna() | (bx_str == "") | (bx_str.str.upper() == "NAN") | (bx_str == "None"))
  else:
    dec_str = df_ventas.iloc[:, col_dec].astype(str).str.strip()
    df_ventas["BX_EMPTY"] = (df_ventas.iloc[:, col_dec].isna() | (dec_str == "") | (dec_str == "-") | (dec_str.str.upper() == "NAN"))

  col_fdec = next((i for i, c in enumerate(df_ventas.columns) if str(c).strip().upper() in ["FECHA DECISION", "FECHA DECISIÓN", "F_DEC", "FECHA_DECISION", "FECHA DEC"]), 49 if len(df_ventas.columns) > 49 else -1)

  if col_fdec != -1 and len(df_ventas.columns) > col_fdec:
    df_ventas["F_DEC"] = pd.to_datetime(df_ventas.iloc[:, col_fdec], errors="coerce").dt.date
  else:
    df_ventas["F_DEC"] = pd.NaT

  df_ventas["F_DEC_EFF"] = df_ventas["F_DEC"].fillna(df_ventas["F_VTA"])

  col_id_vta = next((c for c in df_ventas.columns if str(c).strip().lower() in ["id_per", "id_user", "id"]), None)
  if col_id_vta:
    df_ventas["id_per_clean"] = pd.to_numeric(df_ventas[col_id_vta], errors="coerce")

# NAVEGACIÓN PRINCIPAL EN EL SIDEBAR
st.sidebar.image(
    "https://upload.wikimedia.org/wikipedia/commons/thumb/f/fa/American_Express_logo_%282018%29.svg/1200px-American_Express_logo_%282018%29.svg.png",
    width=150,
)
st.sidebar.title("📌 Navegación")
opcion_hoja = st.sidebar.radio(
    "Seleccione la Vista:",
    [
        "📊 Informe Gerencial por Día",
        "👥 Operación - Asesores & Supervisores",
        "🗓️ Módulo 3: Productividad Diaria",
        "🧑‍💼 Módulo 4: Análisis Supervisor",
        "5. Promedio General del Asesor",
        "6. ⏱️ Real Time Productividad",  # <-- AGREGAR ESTA LÍNEA
    ],
)
# =========================================================================
# 📊 MÓDULO 1: INFORME GERENCIAL POR DÍA
# =========================================================================
if opcion_hoja == "📊 Informe Gerencial por Día":
  if not df_ventas.empty and len(df_ventas.columns) > 40:
    st.sidebar.header("🔍 Filtros General")

    fechas_validas = pd.Series(df_ventas["F_VTA"]).dropna()
    años_disp = (sorted(pd.to_datetime(fechas_validas).dt.year.unique()) if not fechas_validas.empty else [date.today().year])
    año_sel = st.sidebar.selectbox("Año", años_disp, index=len(años_disp) - 1)

    meses_disp = (sorted(pd.to_datetime(fechas_validas[pd.to_datetime(fechas_validas).dt.year == año_sel]).dt.month.unique()) if not fechas_validas.empty else [date.today().month])
    nombres_meses = {1: "Enero", 2: "Febrero", 3: "Marzo", 4: "Abril", 5: "Mayo", 6: "Junio", 7: "Julio", 8: "Agosto", 9: "Septiembre", 10: "Octubre", 11: "Noviembre", 12: "Diciembre"}
    mes_formateado = [nombres_meses[m] for m in meses_disp if m in nombres_meses]
    mes_sel_nombre = (st.sidebar.selectbox("Mes", mes_formateado, index=len(mes_formateado) - 1) if mes_formateado else "Noviembre")
    mes_sel = list(nombres_meses.keys())[list(nombres_meses.values()).index(mes_sel_nombre)]

    agentes_contratados_ref = 63 if mes_sel == 11 else (74 if mes_sel == 10 else 63)
    agentes_contratados_input = st.sidebar.number_input("Agentes Contratados (Base)", min_value=1, max_value=200, value=agentes_contratados_ref)
    ausentismo_teorico_input = (st.sidebar.number_input("% Ausentismo Esperado (Contratados)", min_value=0.0, max_value=30.0, value=4.0, step=0.5) / 100.0)

    if "asesor" in [str(c).lower() for c in df_ventas.columns]:
      col_as = next(c for c in df_ventas.columns if "asesor" in str(c).lower())
      asesores = ["Todos"] + sorted(df_ventas[col_as].dropna().astype(str).unique().tolist())
      asesor_sel = st.sidebar.selectbox("Asesor", asesores)
      if asesor_sel != "Todos":
        df_ventas = df_ventas[df_ventas[col_as] == asesor_sel]

    def parse_fecha_sucia(serie, año):
      def extract_date(val):
        if pd.isna(val) or val == "" or val == "nan": return pd.NaT
        val_str = str(val).strip().lower()
        if re.match(r"^\d{4}-\d{2}-\d{2}", val_str):
          try: return pd.to_datetime(val_str[:10]).date()
          except: pass
        m = re.search(r"(\d{1,2})-([a-z]{3})", val_str)
        if m:
          d, mes_str = int(m.group(1)), m.group(2)
          m_num = {"ene": 1, "feb": 2, "mar": 3, "abr": 4, "may": 5, "jun": 6, "jul": 7, "ago": 8, "sep": 9, "oct": 10, "nov": 11, "dic": 12}.get(mes_str, 1)
          try: return date(año, m_num, d)
          except: pass
        try: return pd.to_datetime(val, errors="coerce").date()
        except: return pd.NaT
      return serie.apply(extract_date)

    festivos_mx = holidays.Mexico(years=año_sel)
    num_dias = calendar.monthrange(año_sel, mes_sel)[1]
    df_cal = pd.DataFrame({"Fecha": [date(año_sel, mes_sel, d) for d in range(1, num_dias + 1)]})
    df_cal["Día_Semana"] = pd.to_datetime(df_cal["Fecha"]).dt.dayofweek
    df_cal["Es_Festivo"] = pd.to_datetime(df_cal["Fecha"]).apply(lambda x: x in festivos_mx)
    df_cal = df_cal[~((df_cal["Día_Semana"] == 6) | (df_cal["Es_Festivo"]))].copy()

    dias_nombres_map = {0: "Lunes", 1: "Martes", 2: "Miércoles", 3: "Jueves", 4: "Viernes", 5: "Sábado"}
    df_cal["Nombre_Día"] = df_cal["Día_Semana"].map(dias_nombres_map)
    df_cal["Día_Hábil"] = [f"DH {i}" for i in range(1, len(df_cal) + 1)]

    dias_semana_sel = st.sidebar.multiselect("Día de la Semana", options=list(dias_nombres_map.values()), default=[])
    if dias_semana_sel:
      df_cal = df_cal[df_cal["Nombre_Día"].isin(dias_semana_sel)]

    fechas_mes_disp = sorted(df_cal["Fecha"].unique())
    fechas_sel = st.sidebar.multiselect("Fechas Específicas", options=fechas_mes_disp, format_func=lambda x: x.strftime("%d-%b-%Y"))
    if fechas_sel:
      df_cal = df_cal[df_cal["Fecha"].isin(fechas_sel)]

    if not df_cal.empty:
      min_f, max_f = df_cal["Fecha"].min(), df_cal["Fecha"].max()
      rango_f = st.sidebar.date_input("Rango de Fechas", value=(min_f, max_f), min_value=min_f, max_value=max_f)
      if isinstance(rango_f, tuple) and len(rango_f) == 2:
        df_cal = df_cal[(df_cal["Fecha"] >= rango_f[0]) & (df_cal["Fecha"] <= rango_f[1])]

    if not df_planta.empty and len(df_planta.columns) > 2:
      df_planta["Fecha"] = pd.to_datetime(df_planta.iloc[:, 0], errors="coerce").dt.date
      df_planta["Agentes Plantilla"] = pd.to_numeric(df_planta.iloc[:, 1], errors="coerce").fillna(0)
      df_planta["Agentes Log"] = pd.to_numeric(df_planta.iloc[:, 2], errors="coerce").fillna(0)
      df_cal = pd.merge(df_cal, df_planta.groupby("Fecha").agg({"Agentes Plantilla": "max", "Agentes Log": "max"}).reset_index(), on="Fecha", how="left")

    if not df_ppto.empty:
      # Búsqueda dinámica de columnas por nombre para evitar descalce por índice en diciembre
      col_f = next((c for c in df_ppto.columns if str(c).strip().lower() in ["día", "dia", "fecha"]), None)
      col_m_dia = next((c for c in df_ppto.columns if "meta" in str(c).strip().lower() and ("día" in str(c).strip().lower() or "dia" in str(c).strip().lower())), None)
      col_m_as = next((c for c in df_ppto.columns if "asesor" in str(c).strip().lower()), None)
      col_m_ap_m = next((c for c in df_ppto.columns if "meta ap" in str(c).strip().lower() and "mes" in str(c).strip().lower()), None)
      col_m_ap_c = next((c for c in df_ppto.columns if "meta ap" in str(c).strip().lower() and "cosecha" in str(c).strip().lower()), None)

      # Respaldo por posición si los nombres sufren variaciones menores
      if not col_f and len(df_ppto.columns) > 36:
        col_f = df_ppto.columns[36] if "día" in str(df_ppto.columns[36]).lower() else df_ppto.columns[35]
      if not col_m_dia and len(df_ppto.columns) > 37:
        col_m_dia = df_ppto.columns[37]
      if not col_m_as and len(df_ppto.columns) > 38:
        col_m_as = df_ppto.columns[38]
      if not col_m_ap_m and len(df_ppto.columns) > 39:
        col_m_ap_m = df_ppto.columns[39]
      if not col_m_ap_c and len(df_ppto.columns) > 40:
        col_m_ap_c = df_ppto.columns[40]

      if col_f:
        df_ppto["Fecha"] = parse_fecha_sucia(df_ppto[col_f], año_sel)
        df_ppto["Meta Día Lead Efectivo"] = pd.to_numeric(df_ppto[col_m_dia], errors="coerce").fillna(0) if col_m_dia else 0
        df_ppto["Meta Asesor"] = pd.to_numeric(df_ppto[col_m_as], errors="coerce").fillna(0) if col_m_as else 0
        df_ppto["Meta AP Mes"] = pd.to_numeric(df_ppto[col_m_ap_m], errors="coerce").fillna(0) if col_m_ap_m else 0
        df_ppto["Meta AP Cosecha"] = pd.to_numeric(df_ppto[col_m_ap_c], errors="coerce").fillna(0) if col_m_ap_c else 0

        df_cal = pd.merge(
            df_cal,
            df_ppto.groupby("Fecha").agg({
                "Meta Día Lead Efectivo": "max",
                "Meta Asesor": "max",
                "Meta AP Mes": "max",
                "Meta AP Cosecha": "max"
            }).reset_index(),
            on="Fecha",
            how="left"
        )
    if not df_malla.empty and len(df_malla.columns) > 13:
      df_malla["Fecha"] = parse_fecha_sucia(df_malla.iloc[:, 13], año_sel)
      col_tr_idx = (65 if len(df_malla.columns) > 65 else next((i for i, c in enumerate(df_malla.columns) if "tiempo" in str(c).lower()), -1))
      if col_tr_idx != -1 and len(df_malla.columns) > col_tr_idx:
        df_malla["Tiempo Real"] = pd.to_numeric(df_malla.iloc[:, col_tr_idx], errors="coerce").fillna(0)
        df_cal = pd.merge(df_cal, df_malla.groupby("Fecha").agg({"Tiempo Real": "sum"}).reset_index(), on="Fecha", how="left")

    for col in ["Agentes Plantilla", "Agentes Log", "Meta Día Lead Efectivo", "Meta Asesor", "Meta AP Mes", "Meta AP Cosecha", "Tiempo Real"]:
      if col not in df_cal.columns: df_cal[col] = 0
    df_cal = df_cal.fillna(0)

    df_ventas_vta = df_ventas[(pd.to_datetime(df_ventas["F_VTA"]).dt.year == año_sel) & (pd.to_datetime(df_ventas["F_VTA"]).dt.month == mes_sel)]

    def agrupar_ventas_dia(x):
      is_le = x["ESTADO"] == "LEAD EFECTIVO"
      dec = x["DECISION"].astype(str).str.strip().str.upper()
      is_eval = is_le & dec.isin(["A", "D", "P", "C"])
      is_no_gest = is_le & x["BX_EMPTY"]
      return pd.Series({
          "Tramites": len(x),
          "Lead Efectivo": is_le.sum(),
          "Lead No Capturado": (x["ESTADO"] == "LEAD NO CAPTURADO").sum(),
          "Lead No Condiciones": (x["ESTADO"] == "LEAD NO CONDICIONES").sum(),
          "Otros": (~x["ESTADO"].isin(["LEAD EFECTIVO", "LEAD NO CAPTURADO", "LEAD NO CONDICIONES", "", "NAN"])).sum(),
          "EVALUADO": is_eval.sum(),
          "NO GESTIONADO": is_no_gest.sum(),
          "Declinado": (is_le & (dec == "D")).sum(),
          "Cancelado": (is_le & (dec == "C")).sum(),
          "Pendiente": (is_le & (dec == "P")).sum(),
      })

    agrup_vta = df_ventas_vta.groupby("F_VTA").apply(agrupar_ventas_dia).reset_index().rename(columns={"F_VTA": "Fecha"})

    df_ap_mes = df_ventas[(pd.to_datetime(df_ventas["F_VTA"]).dt.year == año_sel) & (pd.to_datetime(df_ventas["F_VTA"]).dt.month == mes_sel) & (pd.to_datetime(df_ventas["F_DEC_EFF"]).dt.year == año_sel) & (pd.to_datetime(df_ventas["F_DEC_EFF"]).dt.month == mes_sel) & (df_ventas["DECISION"] == "A")]
    agrup_ap_mes = df_ap_mes.groupby("F_VTA").size().reset_index(name="AP MES").rename(columns={"F_VTA": "Fecha"})

    inicio_mes_sel = date(año_sel, mes_sel, 1)
    df_ap_cos = df_ventas[(pd.to_datetime(df_ventas["F_DEC_EFF"]).dt.year == año_sel) & (pd.to_datetime(df_ventas["F_DEC_EFF"]).dt.month == mes_sel) & (pd.to_datetime(df_ventas["F_VTA"]) < pd.Timestamp(inicio_mes_sel)) & (df_ventas["DECISION"] == "A")]
    agrup_ap_cos = df_ap_cos.groupby("F_DEC_EFF").size().reset_index(name="AP COSECHA").rename(columns={"F_DEC_EFF": "Fecha"})

    df_final = pd.merge(df_cal, agrup_vta, on="Fecha", how="left").fillna(0)
    df_final = pd.merge(df_final, agrup_ap_mes, on="Fecha", how="left").fillna(0)
    df_final = pd.merge(df_final, agrup_ap_cos, on="Fecha", how="left").fillna(0)

    dias_esp = {0: "lun", 1: "mar", 2: "mié", 3: "jue", 4: "vie", 5: "sáb"}
    df_final["Día"] = df_final.apply(lambda row: (f"{dias_esp[pd.to_datetime(row['Fecha']).dayofweek]}-{pd.to_datetime(row['Fecha']).strftime('%d-%b')}".lower()), axis=1)

    df_final["Meta Lead Efectivos Programados"] = df_final["Meta Asesor"] * df_final["Agentes Plantilla"]
    df_final["Meta Lead Efectivos Log"] = df_final["Meta Asesor"] * df_final["Agentes Log"]
    df_final["Diferencia LE"] = df_final["Meta Lead Efectivos Programados"] - df_final["Meta Lead Efectivos Log"]
    
    df_final["GAP LE"] = 0.0
    mask_pasado = df_final["Fecha"] < date.today()
    df_final.loc[mask_pasado, "GAP LE"] = (df_final.loc[mask_pasado, "Lead Efectivo"].cumsum() - df_final.loc[mask_pasado, "Meta Día Lead Efectivo"].cumsum())

    df_final["% LE"] = np.where(df_final["Tramites"] > 0, df_final["Lead Efectivo"] / df_final["Tramites"], 0)
    df_final["% REM/RECH"] = np.where(df_final["Tramites"] > 0, df_final["Otros"] / df_final["Tramites"], 0)
    df_final["Prom"] = np.where(df_final["Agentes Log"] > 0, df_final["Lead Efectivo"] / df_final["Agentes Log"], 0)
    df_final["% Ausentismo"] = np.where(df_final["Agentes Plantilla"] > 0, (df_final["Agentes Plantilla"] - df_final["Agentes Log"]) / df_final["Agentes Plantilla"], 0)
    df_final["SPH"] = np.where(df_final["Agentes Log"] > 0, df_final["Lead Efectivo"] / df_final["Agentes Log"], 0)
    df_final["AP Totales"] = df_final["AP MES"] + df_final["AP COSECHA"]
    df_final["% AP dia"] = np.where(df_final["Lead Efectivo"] > 0, df_final["AP MES"] / df_final["Lead Efectivo"], 0)
    df_final["% Aprob Acum Mes"] = np.where(df_final["Lead Efectivo"].cumsum() > 0, df_final["AP MES"].cumsum() / df_final["Lead Efectivo"].cumsum(), 0)
    df_final["% AP Acum"] = np.where(df_final["Lead Efectivo"].cumsum() > 0, df_final["AP Totales"].cumsum() / df_final["Lead Efectivo"].cumsum(), 0)
    df_final["% EVALUADO"] = np.where(df_final["Lead Efectivo"] > 0, df_final["EVALUADO"] / df_final["Lead Efectivo"], 0)
    df_final["% Declinado"] = np.where(df_final["Lead Efectivo"] > 0, df_final["Declinado"] / df_final["Lead Efectivo"], 0)
    df_final["% Cancelado"] = np.where(df_final["Lead Efectivo"] > 0, df_final["Cancelado"] / df_final["Lead Efectivo"], 0)
    df_final["% Pendiente"] = np.where(df_final["Lead Efectivo"] > 0, df_final["Pendiente"] / df_final["Lead Efectivo"], 0)

    columnas_vista = [
        "Día", "Tramites", "Lead Efectivo", "Meta Día Lead Efectivo", "Meta Lead Efectivos Programados",
        "Meta Lead Efectivos Log", "Diferencia LE", "GAP LE", "Lead No Capturado", "Lead No Condiciones",
        "Otros", "% LE", "% REM/RECH", "Prom", "Agentes Log", "Agentes Plantilla", "% Ausentismo",
        "SPH", "AP MES", "AP COSECHA", "AP Totales", "% AP dia", "% Aprob Acum Mes", "% AP Acum",
        "EVALUADO", "% EVALUADO", "NO GESTIONADO", "Declinado", "% Declinado", "Cancelado", "% Cancelado",
        "Pendiente", "% Pendiente",
    ]
    df_vista = df_final[[c for c in columnas_vista if c in df_final.columns]].copy()

    rename_dict = {
        "Lead Efectivo": "LE",
        "Meta Día Lead Efectivo": "Meta LE",
        "Meta Lead Efectivos Programados": "Meta LE Prog",
        "Meta Lead Efectivos Log": "Meta LE Log",
        "Diferencia LE": "Dif LE",
        "GAP LE": "GAP LE",
        "Lead No Capturado": "No Cap",
        "Lead No Condiciones": "No Cond",
        "Agentes Plantilla": "Agt Plan",
        "Agentes Log": "Agt Log",
        "% Ausentismo": "% Aus",
        "AP MES": "AP Mes",
        "AP COSECHA": "AP Cos",
        "AP Totales": "AP Tot",
        "% AP dia": "% AP Día",
        "% Aprob Acum Mes": "% AP Acum M",
        "% AP Acum": "% AP Tot",
        "EVALUADO": "Eval",
        "% EVALUADO": "% Eval",
        "NO GESTIONADO": "No Gest",
        "Declinado": "Decl",
        "% Declinado": "% Decl",
        "Cancelado": "Canc",
        "% Cancelado": "% Canc",
        "Pendiente": "Pend",
        "% Pendiente": "% Pend"
    }
    df_vista = df_vista.rename(columns=rename_dict)

    totales = df_final.sum(numeric_only=True).to_dict()
    totales["Día"] = "TOTAL"
    totales["% LE"] = (totales["Lead Efectivo"] / totales["Tramites"] if totales.get("Tramites", 0) > 0 else 0)
    totales["% REM/RECH"] = (totales["Otros"] / totales["Tramites"] if totales.get("Tramites", 0) > 0 else 0)
    totales["Prom"] = (totales["Lead Efectivo"] / totales["Agentes Log"] if totales.get("Agentes Log", 0) > 0 else 0)
    totales["% Ausentismo"] = ((totales["Agentes Plantilla"] - totales["Agentes Log"]) / totales["Agentes Plantilla"] if totales.get("Agentes Plantilla", 0) > 0 else 0)
    totales["SPH"] = (totales["Lead Efectivo"] / totales["Agentes Log"] if totales.get("Agentes Log", 0) > 0 else 0)
    totales["% AP dia"] = (totales["AP MES"] / totales["Lead Efectivo"] if totales.get("Lead Efectivo", 0) > 0 else 0)
    totales["% Aprob Acum Mes"] = (totales["AP MES"] / totales["Lead Efectivo"] if totales.get("Lead Efectivo", 0) > 0 else 0)
    totales["% AP Acum"] = (totales["AP Totales"] / totales["Lead Efectivo"] if totales.get("Lead Efectivo", 0) > 0 else 0)

    df_gap_valido = df_final[df_final["GAP LE"] != 0]
    totales["GAP LE"] = (df_gap_valido["GAP LE"].iloc[-1] if not df_gap_valido.empty else 0)

    totales_rename = {rename_dict.get(k, k): v for k, v in totales.items()}
    df_totales = pd.DataFrame([totales_rename])[df_vista.columns]
    df_vista = pd.concat([df_vista, df_totales], ignore_index=True)

    st.title(f"📊 Informe Gerencial - {mes_sel_nombre} {año_sel}")

    df_aprob_mes = df_final[df_final["AP MES"] > 0]
    if not df_aprob_mes.empty:
      fecha_corte = df_aprob_mes["Fecha"].max()
      ultimo_dia_ap = pd.to_datetime(fecha_corte).strftime("%d-%b").lower()
      pct_ap_acum_mes_ultimo = df_final[df_final["Fecha"] == fecha_corte].iloc[0]["% Aprob Acum Mes"]
    else:
      fecha_corte = date.today()
      ultimo_dia_ap = "N/A"
      pct_ap_acum_mes_ultimo = 0

    meta_ap_objetivo = 0.045
    desv_ap = pct_ap_acum_mes_ultimo - meta_ap_objetivo

    df_pasado = df_final[df_final["Fecha"] < date.today()]
    if df_pasado.empty: df_pasado = df_final[df_final["Fecha"] <= date.today()]
    if df_pasado.empty: df_pasado = df_final

    meta_le_acum_fecha = df_pasado["Meta Día Lead Efectivo"].sum()
    meta_le_total_mes = df_final["Meta Día Lead Efectivo"].sum()
    leads_acum_fecha = df_pasado["Lead Efectivo"].sum()

    pct_cumpl_le_total = ((totales["Lead Efectivo"] / meta_le_total_mes) if meta_le_total_mes > 0 else 0)
    pct_cumpl_le_fecha = ((totales["Lead Efectivo"] / meta_le_acum_fecha) if meta_le_acum_fecha > 0 else 0)
    pct_gap_cumpl = ((leads_acum_fecha / meta_le_acum_fecha) if meta_le_acum_fecha > 0 else 0)

    df_hasta_ap = df_final[df_final["Fecha"] <= fecha_corte]
    meta_ap_mes_fecha = df_hasta_ap["Meta AP Mes"].sum()
    meta_ap_cos_fecha = df_hasta_ap["Meta AP Cosecha"].sum()
    meta_ap_tot_fecha = meta_ap_mes_fecha + meta_ap_cos_fecha

    meta_ap_mes_total = df_final["Meta AP Mes"].sum()
    meta_ap_cos_total = df_final["Meta AP Cosecha"].sum()
    meta_ap_tot_total = meta_ap_mes_total + meta_ap_cos_total

    col_kpi1, col_kpi2, col_kpi3, col_kpi4 = st.columns(4)

    with col_kpi1:
      badg = ("kpi-badge-danger" if pct_cumpl_le_fecha < 0.80 else ("kpi-badge-warning" if pct_cumpl_le_fecha < 1.0 else "kpi-badge-success"))
      st.markdown(
          f"""<div class="kpi-card">
              <div class="kpi-title">Leads Efectivos</div>
              <div class="kpi-value">{int(totales['Lead Efectivo']):,}</div>
              <div class="kpi-subtext">Meta Mes: <b>{int(meta_le_total_mes):,}</b> ({pct_cumpl_le_total:.1%})</div>
              <div class="kpi-subtext">Cumpl. a la Fecha: <span class="{badg}">{pct_cumpl_le_fecha:.1%}</span></div>
              {render_pila_bar(pct_cumpl_le_fecha)}
          </div>""", unsafe_allow_html=True,
      )

    with col_kpi2:
      badg = "kpi-badge-danger" if totales["GAP LE"] < 0 else "kpi-badge-success"
      badg_cumpl = ("kpi-badge-danger" if pct_gap_cumpl < 0.80 else ("kpi-badge-warning" if pct_gap_cumpl < 1.0 else "kpi-badge-success"))
      st.markdown(
          f"""<div class="kpi-card">
              <div class="kpi-title">GAP LE Acumulado</div>
              <div class="kpi-value"><span class="{badg}">{int(totales['GAP LE']):,}</span></div>
              <div class="kpi-subtext">Esperado a la Fecha: <b>{int(meta_le_acum_fecha):,}</b></div>
              <div class="kpi-subtext">Cumpl. a la Fecha: <span class="{badg_cumpl}">{pct_gap_cumpl:.1%}</span></div>
              {render_pila_bar(pct_gap_cumpl)}
          </div>""", unsafe_allow_html=True,
      )

    with col_kpi3:
      badg = "kpi-badge-danger" if desv_ap < 0 else "kpi-badge-success"
      st.markdown(
          f"""<div class="kpi-card">
              <div class="kpi-title">Últ. Aprobación ({ultimo_dia_ap})</div>
              <div class="kpi-value">{pct_ap_acum_mes_ultimo:.1%}</div>
              <div class="kpi-subtext">Objetivo: <b>4.5%</b></div>
              <div class="kpi-subtext">Desviación: <span class="{badg}">{desv_ap:+.1%}</span></div>
          </div>""", unsafe_allow_html=True,
      )

    with col_kpi4:
      prom_plantilla = (df_final[df_final["Agentes Plantilla"] > 0]["Agentes Plantilla"].mean() if not df_final.empty else 0)
      prom_log = (df_final[df_final["Agentes Log"] > 0]["Agentes Log"].mean() if not df_final.empty else 0)
      pct_aus = ((prom_plantilla - prom_log) / prom_plantilla if prom_plantilla > 0 else 0)
      st.markdown(
          f"""<div class="table-card">
              <div class="table-card-row"><span>Prom. Agentes Plantilla:</span> <b>{prom_plantilla:.0f}</b></div>
              <div class="table-card-row"><span>Prom. Agentes Log:</span> <b>{prom_log:.0f}</b></div>
              <div class="table-card-row"><span>% Ausentismo Prom.:</span> <b style="color:#d97706">{pct_aus:.1%}</b></div>
          </div>""", unsafe_allow_html=True,
      )

    col_ap1, col_ap2, col_ap3 = st.columns(3)
    with col_ap1:
      cumpl_ap_mes_fecha = (totales["AP MES"] / meta_ap_mes_fecha if meta_ap_mes_fecha > 0 else 0)
      cumpl_ap_mes_tot = (totales["AP MES"] / meta_ap_mes_total if meta_ap_mes_total > 0 else 0)
      badg = ("kpi-badge-danger" if cumpl_ap_mes_fecha < 0.80 else ("kpi-badge-warning" if cumpl_ap_mes_fecha < 1.0 else "kpi-badge-success"))
      st.markdown(
          f"""<div class="kpi-card">
              <div class="kpi-title">AP MES (Total)</div>
              <div class="kpi-value">{int(totales['AP MES'])}</div>
              <div class="kpi-subtext">Meta a la Fecha: <b>{int(meta_ap_mes_fecha)}</b> (<span class="{badg}">{cumpl_ap_mes_fecha:.1%}</span>)</div>
              <div class="kpi-subtext">Meta Total Mes: <b>{int(meta_ap_mes_total)}</b> ({cumpl_ap_mes_tot:.1%})</div>
              {render_gauge_svg(cumpl_ap_mes_fecha)}
          </div>""", unsafe_allow_html=True,
      )

    with col_ap2:
      cumpl_ap_cos_fecha = (totales["AP COSECHA"] / meta_ap_cos_fecha if meta_ap_cos_fecha > 0 else 0)
      cumpl_ap_cos_tot = (totales["AP COSECHA"] / meta_ap_cos_total if meta_ap_cos_total > 0 else 0)
      badg = ("kpi-badge-danger" if cumpl_ap_cos_fecha < 0.80 else ("kpi-badge-warning" if cumpl_ap_cos_fecha < 1.0 else "kpi-badge-success"))
      st.markdown(
          f"""<div class="kpi-card">
              <div class="kpi-title">AP Cosecha (Total)</div>
              <div class="kpi-value">{int(totales['AP COSECHA'])}</div>
              <div class="kpi-subtext">Meta a la Fecha: <b>{int(meta_ap_cos_fecha)}</b> (<span class="{badg}">{cumpl_ap_cos_fecha:.1%}</span>)</div>
              <div class="kpi-subtext">Meta Total Mes: <b>{int(meta_ap_cos_total)}</b> ({cumpl_ap_cos_tot:.1%})</div>
              {render_gauge_svg(cumpl_ap_cos_fecha)}
          </div>""", unsafe_allow_html=True,
      )

    with col_ap3:
      cumpl_ap_tot_fecha = (totales["AP Totales"] / meta_ap_tot_fecha if meta_ap_tot_fecha > 0 else 0)
      cumpl_ap_tot_tot = (totales["AP Totales"] / meta_ap_tot_total if meta_ap_tot_total > 0 else 0)
      badg = ("kpi-badge-danger" if cumpl_ap_tot_fecha < 0.80 else ("kpi-badge-warning" if cumpl_ap_tot_fecha < 1.0 else "kpi-badge-success"))
      st.markdown(
          f"""<div class="kpi-card">
              <div class="kpi-title">AP Totales</div>
              <div class="kpi-value">{int(totales['AP Totales'])}</div>
              <div class="kpi-subtext">Meta a la Fecha: <b>{int(meta_ap_tot_fecha)}</b> (<span class="{badg}">{cumpl_ap_tot_fecha:.1%}</span>)</div>
              <div class="kpi-subtext">Meta Total Mes: <b>{int(meta_ap_tot_total)}</b> ({cumpl_ap_tot_tot:.1%})</div>
              {render_gauge_svg(cumpl_ap_tot_fecha)}
          </div>""", unsafe_allow_html=True,
      )

    st.divider()

    format_dict = {}
    for c in df_vista.columns:
      if c == "Día": continue
      if "%" in c or c in ["% AP Acum M", "% AP Tot", "% AP Día", "% Eval", "% Decl", "% Canc", "% Pend", "% Aus"]: format_dict[c] = "{:.1%}"
      elif c in ["Prom", "SPH"]: format_dict[c] = "{:.1f}"
      else: format_dict[c] = "{:.0f}"

    rgb_green = (162, 217, 163)
    rgb_orange = (254, 210, 120)
    rgb_red = (248, 140, 140)
    rgb_white = (255, 255, 255)

    mask_hasta_corte = df_final["Fecha"] <= fecha_corte
    df_vista_pasado = df_vista.iloc[:len(df_final)][mask_hasta_corte]

    min_max_dict = {}
    for col in df_vista.columns:
      if col == "Día": continue
      if col == "LE":
        df_no_sab = df_vista_pasado[~df_vista_pasado["Día"].astype(str).str.contains("sáb", case=False)]
        vmin = df_no_sab["LE"].min() if not df_no_sab.empty else 0
        vmax = df_no_sab["LE"].max() if not df_no_sab.empty else 1
      elif not df_vista_pasado.empty and col in df_vista_pasado.columns:
        s = pd.to_numeric(df_vista_pasado[col], errors="coerce")
        vmin = s.min()
        vmax = s.max()
      else:
        vmin, vmax = 0, 1
      min_max_dict[col] = (vmin, vmax)

    def aplicar_formatos_condicionales(df_input):
      styles = pd.DataFrame("", index=df_input.index, columns=df_input.columns)
      for idx, row in df_input.iterrows():
        dia_str = str(row["Día"])
        base_align = "text-align: center !important;"
        if dia_str == "TOTAL":
          styles.loc[idx, :] = "font-weight: bold; background-color: #f0f2f6; text-align: center !important;"
          continue
        es_ultimo_ap = (ultimo_dia_ap != "N/A" and ultimo_dia_ap in dia_str.lower())
        row_base_style = ("background-color: #dbeafe; font-weight: bold; border-left: 3px solid #2563eb; " if es_ultimo_ap else "")
        
        corresponde_hasta_corte = False
        if idx < len(df_final):
          corresponde_hasta_corte = (df_final.iloc[idx]["Fecha"] <= fecha_corte)

        for col in df_input.columns:
          cell_style = base_align + row_base_style
          if corresponde_hasta_corte:
            val = row[col]
            if isinstance(val, (int, float, np.number)):
              if col == "LE":
                es_sabado = "sáb" in dia_str.lower()
                if not es_sabado:
                  vmin, vmax = min_max_dict["LE"]
                  bg = interpolate_color_2pt(val, vmin, vmax, rgb_white, rgb_green)
                  if bg: cell_style += " " + bg
              elif col in ["% LE", "Prom"]:
                vmin, vmax = min_max_dict[col]
                bg = interpolate_color_3pt(val, vmin, vmax, rgb_red, rgb_orange, rgb_green)
                if bg: cell_style += " " + bg
              elif col in ["% AP Día", "% Eval"]:
                vmin, vmax = min_max_dict[col]
                bg = interpolate_color_3pt(val, vmin, vmax, rgb_red, rgb_orange, rgb_green)
                if bg: cell_style += " " + bg
              elif col in ["% AP Acum M", "% AP Tot"]:
                vmin, vmax = min_max_dict[col]
                bg = interpolate_color_2pt(val, vmin, vmax, rgb_white, rgb_green)
                if bg: cell_style += " " + bg
              elif col in ["% Decl", "% Declinado"]:
                vmin, vmax = min_max_dict[col]
                bg = interpolate_color_2pt(val, vmin, vmax, rgb_white, rgb_red)
                if bg: cell_style += " " + bg
              elif col == "% REM/RECH":
                vmin, vmax = min_max_dict[col]
                bg = interpolate_color_3pt(val, vmin, vmax, rgb_green, rgb_orange, rgb_red)
                if bg: cell_style += " " + bg
              elif col in ["SPH", "No Gest"]:
                vmin, vmax = min_max_dict[col]
                bg = interpolate_color_2pt(val, vmin, vmax, rgb_white, rgb_green)
                if bg: cell_style += " " + bg
          styles.loc[idx, col] = cell_style
      return styles

    styler = (
        df_vista.style.format(format_dict)
        .set_properties(**{"text-align": "center !important", "font-size": "11.5px", "padding": "4px 2px"})
        .apply(aplicar_formatos_condicionales, axis=None)
    )

    st.dataframe(styler, use_container_width=True, height=750, hide_index=True)

    # ANÁLISIS DE CAPACIDAD Y DESVIACIÓN
    st.divider()
    st.subheader("🎯 Análisis Comparativo de Capacidad y Desviación de Leads")
    st.caption(f"Evaluación diaria de Meta LE basada en Agentes Contratados ({agentes_contratados_input} menos {ausentismo_teorico_input:.1%} ausentismo teórico = {agentes_contratados_input * (1 - ausentismo_teorico_input):.2f} netos). La Meta Asesor de Sábados se calcula a la mitad (4.1 / 2).")

    df_cap = df_final.copy()
    df_cap["Agentes Contratados"] = agentes_contratados_input
    df_cap["Agentes Programados"] = df_cap["Agentes Plantilla"]
    df_cap["Agentes Log"] = df_cap["Agentes Log"]
    df_cap["Ausencias Día"] = df_cap["Agentes Programados"] - df_cap["Agentes Log"]
    agentes_netos_contratados = agentes_contratados_input * (1.0 - ausentismo_teorico_input)

    def obtener_meta_asesor_dia(row):
      es_sabado = "sáb" in str(row["Día"]).lower()
      base = (row["Meta Asesor"] if ("Meta Asesor" in row and row["Meta Asesor"] > 0) else 4.1)
      return (base / 2.0) if es_sabado else base

    df_cap["Meta_Asesor_Dia"] = df_cap.apply(obtener_meta_asesor_dia, axis=1)
    df_cap["Meta LE Contratados"] = (agentes_netos_contratados * df_cap["Meta_Asesor_Dia"])
    df_cap["Meta LE Programados"] = (df_cap["Agentes Programados"] * df_cap["Meta_Asesor_Dia"])
    df_cap["Meta LE Logueados"] = (df_cap["Agentes Log"] * df_cap["Meta_Asesor_Dia"])
    df_cap["Leads Realizados"] = df_cap["Lead Efectivo"]
    df_cap["Desv vs Contratados"] = (df_cap["Leads Realizados"] - df_cap["Meta LE Contratados"])
    df_cap["Desv vs Logueados"] = (df_cap["Leads Realizados"] - df_cap["Meta LE Logueados"])
    df_cap["Impacto Ausentismo"] = (-1 * df_cap["Ausencias Día"] * df_cap["Meta_Asesor_Dia"])
    df_cap["Impacto Productividad SPH"] = (df_cap["Leads Realizados"] - df_cap["Meta LE Logueados"])

    cols_cap_vista = ["Día", "Agentes Contratados", "Agentes Programados", "Ausencias Día", "Agentes Log", "Meta LE Contratados", "Meta LE Programados", "Meta LE Logueados", "Leads Realizados", "SPH", "Desv vs Contratados", "Desv vs Logueados"]
    df_cap_vista = df_cap[cols_cap_vista].copy()

    tot_cap = df_cap.sum(numeric_only=True).to_dict()
    tot_cap["Día"] = "TOTAL"
    tot_cap["Agentes Contratados"] = agentes_contratados_input
    tot_cap["Agentes Programados"] = df_cap[df_cap["Agentes Programados"] > 0]["Agentes Programados"].mean()
    tot_cap["Agentes Log"] = df_cap[df_cap["Agentes Log"] > 0]["Agentes Log"].mean()
    tot_cap["Ausencias Día"] = (tot_cap["Agentes Programados"] - tot_cap["Agentes Log"])
    tot_cap["SPH"] = (tot_cap["Leads Realizados"] / tot_cap["Agentes Log"] if tot_cap["Agentes Log"] > 0 else 0)
    tot_cap["Meta LE Contratados"] = df_cap["Meta LE Contratados"].sum()
    tot_cap["Meta LE Programados"] = df_cap["Meta LE Programados"].sum()
    tot_cap["Meta LE Logueados"] = df_cap["Meta LE Logueados"].sum()
    tot_cap["Leads Realizados"] = df_cap["Leads Realizados"].sum()
    tot_cap["Desv vs Contratados"] = (tot_cap["Leads Realizados"] - tot_cap["Meta LE Contratados"])
    tot_cap["Desv vs Logueados"] = (tot_cap["Leads Realizados"] - tot_cap["Meta LE Logueados"])

    df_tot_cap = pd.DataFrame([tot_cap])[cols_cap_vista]
    df_cap_vista = pd.concat([df_cap_vista, df_tot_cap], ignore_index=True)

    format_cap = {"Agentes Contratados": "{:.0f}", "Agentes Programados": "{:.0f}", "Ausencias Día": "{:.0f}", "Agentes Log": "{:.0f}", "Meta LE Contratados": "{:.0f}", "Meta LE Programados": "{:.0f}", "Meta LE Logueados": "{:.0f}", "Leads Realizados": "{:.0f}", "SPH": "{:.1f}", "Desv vs Contratados": "{:+,.0f}", "Desv vs Logueados": "{:+,.0f}"}

    def estilo_desviaciones(val):
      if not isinstance(val, (int, float, np.number)): return ""
      if val > 0: return "background-color: #dcfce7; color: #15803d; font-weight: bold;"
      if val < 0: return "background-color: #fee2e2; color: #b91c1c; font-weight: bold;"
      return ""

    styler_cap = (
        df_cap_vista.style.format(format_cap)
        .set_properties(**{"text-align": "center !important", "font-size": "13px"})
        .map(estilo_desviaciones, subset=["Desv vs Contratados", "Desv vs Logueados"])
    )

    col_t1, col_t2 = st.columns([2.2, 1])

    with col_t1:
      st.markdown("##### 📋 Matriz de Descomposición de Leads vs Capacidad")
      st.dataframe(styler_cap, use_container_width=True, height=450, hide_index=True)

    with col_t2:
      st.markdown("##### 🔍 Diagnóstico Gerencial de Causa Raíz")
      
      dias_disponibles = df_cap["Día"].tolist()
      dia_sel_diag = st.selectbox("Seleccione el Día a Evaluar:", dias_disponibles, index=0)
      
      idx_curr = df_cap[df_cap["Día"] == dia_sel_diag].index[0]
      row_d = df_cap.iloc[idx_curr]
      
      desv_cont = row_d["Desv vs Contratados"]
      desv_log = row_d["Desv vs Logueados"]
      imp_aus = row_d["Impacto Ausentismo"]
      imp_sph = row_d["Impacto Productividad SPH"]
      sph_real = row_d["SPH"]
      meta_as = row_d["Meta_Asesor_Dia"]
      log_real = row_d["Agentes Log"]
      
      badge_cont = (f'<span class="arrow-badge-up">⬆️ Superávit (+{int(desv_cont):,} LE)</span>' if desv_cont >= 0 else f'<span class="arrow-badge-down">⬇️ Déficit ({int(desv_cont):,} LE)</span>')
      badge_log = (f'<span class="arrow-badge-up">⬆️ Superávit (+{int(desv_log):,} LE)</span>' if desv_log >= 0 else f'<span class="arrow-badge-down">⬇️ Déficit ({int(desv_log):,} LE)</span>')
      
      if idx_curr > 0:
        row_prev = df_cap.iloc[idx_curr - 1]
        dia_prev_nombre = row_prev["Día"]
        diff_sph_ayer = sph_real - row_prev["SPH"]
        diff_log_ayer = log_real - row_prev["Agentes Log"]
        diff_le_ayer = row_d["Leads Realizados"] - row_prev["Leads Realizados"]
        txt_sph_ayer = (f"mejora de <b style='color:#15803d;'>+{diff_sph_ayer:.1f} SPH</b>" if diff_sph_ayer >= 0 else f"caída de <b style='color:#b91c1c;'>{diff_sph_ayer:.1f} SPH</b>")
        txt_log_ayer = (f"<b>+{int(diff_log_ayer)} asesores logueados</b>" if diff_log_ayer >= 0 else f"<b>{int(diff_log_ayer)} asesores logueados</b>")
        txt_le_ayer = (f"<b>+{int(diff_le_ayer):,} LE</b>" if diff_le_ayer >= 0 else f"<b>{int(diff_le_ayer):,} LE</b>")
        comp_ayer_html = (f"• <b>vs Día Anterior ({dia_prev_nombre}):</b> Se registra una variación de {txt_le_ayer} en volumen, respaldada por {txt_log_ayer} y una {txt_sph_ayer} en la tasa de conversión por hora.")
      else:
        comp_ayer_html = ("• <b>vs Día Anterior:</b> Primer día registrado del periodo en evaluación.")
      
      dow_curr = (row_d["Día_Semana"] if "Día_Semana" in row_d else pd.to_datetime(row_d["Fecha"]).dayofweek)
      nombre_dow = (row_d["Nombre_Día"] if "Nombre_Día" in row_d else dias_nombres_map.get(dow_curr, "Día"))
      
      df_mismo_dow = df_cap.iloc[:idx_curr]
      if "Día_Semana" in df_mismo_dow.columns: df_mismo_dow = df_mismo_dow[df_mismo_dow["Día_Semana"] == dow_curr]
      else: df_mismo_dow = df_mismo_dow[df_mismo_dow["Fecha"].apply(lambda f: pd.to_datetime(f).dayofweek) == dow_curr]
      
      if not df_mismo_dow.empty:
        prom_sph_dow = df_mismo_dow["SPH"].mean()
        prom_log_dow = df_mismo_dow["Agentes Log"].mean()
        diff_sph_dow = sph_real - prom_sph_dow
        diff_log_dow = log_real - prom_log_dow
        txt_sph_dow = (f"<b style='color:#15803d;'>+{diff_sph_dow:.1f} SPH</b> por encima" if diff_sph_dow >= 0 else f"<b style='color:#b91c1c;'>{diff_sph_dow:.1f} SPH</b> por debajo")
        txt_log_dow = (f"<b>+{diff_log_dow:+.1f} agentes</b>" if diff_log_dow >= 0 else f"<b>{diff_log_dow:+.1f} agentes</b>")
        comp_dow_html = (f"• <b>vs Promedio de {nombre_dow}s Anteriores:</b> SPH se ubica {txt_sph_dow} del promedio del día ({prom_sph_dow:.1f} SPH), con una asistencia de {txt_log_dow} frente a su media ({prom_log_dow:.1f} agentes).")
      else:
        comp_dow_html = (f"• <b>vs Promedio de {nombre_dow}s Anteriores:</b> Corresponde al primer {nombre_dow} del mes.")
      
      if imp_sph > abs(imp_aus) and desv_cont >= 0: concl_base = "El superávit fue impulsado principalmente por una alta productividad individual (SPH) que compensó holgadamente el ausentismo."
      elif abs(imp_aus) > abs(imp_sph) and desv_cont < 0: concl_base = "El déficit responde primordialmente al faltante de personal logueado en piso de ventas."
      else: concl_base = "El resultado refleja directamente el nivel de conversión y eficiencia horaria de los asesores activos."
      
      st.markdown(
          f"""
          <div class="diag-box">
              <div class="diag-header">📌 Informe de Causalidad — {dia_sel_diag.upper()}</div>
              <div style="margin-bottom:12px;">
                  <div style="font-size:12px; color:#64748b; font-weight:700;">VS CONTRATADOS ({agentes_contratados_input} Base / {agentes_netos_contratados:.1f} Netos):</div>
                  <div style="margin-top:2px;">{badge_cont}</div>
              </div>
              <div style="margin-bottom:14px;">
                  <div style="font-size:12px; color:#64748b; font-weight:700;">VS LOGUEADOS ({int(row_d['Agentes Log'])}):</div>
                  <div style="margin-top:2px;">{badge_log}</div>
              </div>
              <div style="border-top: 1px dashed #cbd5e1; padding-top:10px;">
                  <div style="font-size:13px; font-weight:800; color:#0f172a; margin-bottom:6px;">Explicación de la Desviación:</div>
                  <div class="causal-item">
- <b>Ausentismo Operativo:</b> {int(row_d['Ausencias Día'])} ausencias en piso equivalen a 
                      <b style="color:{'#b91c1c' if imp_aus < 0 else '#15803d'}">{int(imp_aus):+,.0f} LE</b> de impacto directo.
                  </div>
                  <div class="causal-item">
- <b>Eficiencia Productiva (SPH):</b> Desempeño real de <b>{sph_real:.1f} LE/Agente</b> vs Meta del día de <b>{meta_as:.1f} LE/Agente</b>, aportando 
                      <b style="color:{'#15803d' if imp_sph >= 0 else '#b91c1c'}">{int(imp_sph):+,.0f} LE</b> de desviación por productividad.
                  </div>
                  <div style="background-color:#f8fafc; padding:10px 12px; border-radius:6px; margin-top:10px; font-size:12px; color:#334155; border-left:4px solid #0284c7;">
                      <div style="font-weight:800; color:#0f172a; margin-bottom:4px;">📌 Conclusión & Análisis de Tendencia:</div>
                      <div style="margin-bottom:6px;">{concl_base}</div>
                      <div style="border-top:1px solid #e2e8f0; padding-top:6px; font-size:11.5px; line-height:1.4;">
                          <div style="margin-bottom:4px;">{comp_ayer_html}</div>
                          <div>{comp_dow_html}</div>
                      </div>
                  </div>
              </div>
          </div>
          """,
          unsafe_allow_html=True,
      )

    # GRÁFICOS EJECUTIVOS LE REAL VS PTO & GAP
    st.divider()
    st.subheader("📈 Seguimiento Visual LE Real vs. Pto Diario y GAP Acumulado")
    
    df_chart = df_cap.copy()
    df_chart["Diferencia Neta Acumulada"] = (df_chart["Leads Realizados"] - df_chart["Meta LE Contratados"]).cumsum()

    tab_combo, tab_barras3 = st.tabs(["📊 Gráfico Combinado Ejecutivo (Barras + Línea)", "📊 Gráfico de 3 Barras (Estilo Excel)"])

    with tab_combo:
      fig_combo = make_subplots(specs=[[{"secondary_y": True}]])
      fig_combo.add_trace(go.Bar(x=df_chart["Día"], y=df_chart["Meta LE Contratados"], name="LEADS EFECTIVOS PTTO", marker_color="#ea580c"), secondary_y=False)
      fig_combo.add_trace(go.Bar(x=df_chart["Día"], y=df_chart["Leads Realizados"], name="LEADS EFECTIVOS REAL", marker_color="#0284c7"), secondary_y=False)
      fig_combo.add_trace(go.Scatter(x=df_chart["Día"], y=df_chart["Diferencia Neta Acumulada"], name="DIFERENCIA NETA ACUMULADA", mode="lines+markers+text", text=[f"<b>{v:+,.0f}</b>" for v in df_chart["Diferencia Neta Acumulada"]], textposition="top center", line=dict(color="#15803d", width=3)), secondary_y=True)
      fig_combo.update_layout(title="Seguimiento LE Real Vs Pto Diario", barmode="group", height=480)
      st.plotly_chart(fig_combo, use_container_width=True)

    with tab_barras3:
      fig_barras3 = go.Figure()
      fig_barras3.add_trace(go.Bar(x=df_chart["Día"], y=df_chart["Meta LE Contratados"], name="LEADS PTTO", marker_color="#ea580c"))
      fig_barras3.add_trace(go.Bar(x=df_chart["Día"], y=df_chart["Leads Realizados"], name="LEADS REAL", marker_color="#0284c7"))
      fig_barras3.add_trace(go.Bar(x=df_chart["Día"], y=df_chart["Diferencia Neta Acumulada"], name="GAP ACUMULADO", marker_color="#15803d"))
      fig_barras3.update_layout(title="Seguimiento (Formato Barras)", barmode="group", height=500)
      st.plotly_chart(fig_barras3, use_container_width=True)

    # GRÁFICO DE TENDENCIA DE APROBACIÓN
    st.divider()
    st.subheader("📉 Tendencia AP (% Aprobación Acumulada — ÚLTIMOS 4 MESES)")

    meses_tendencia = []
    for i in range(3, -1, -1):
      m = mes_sel - i
      y = año_sel
      if m <= 0:
        m += 12
        y -= 1
      meses_tendencia.append((y, m))

    def calcular_tendencia_mes(y, m, df_v):
      num_dias_m = calendar.monthrange(y, m)[1]
      inicio_m = date(y, m, 1)

      df_v_mes = df_v[(pd.to_datetime(df_v["F_VTA"]).dt.year == y) & (pd.to_datetime(df_v["F_VTA"]).dt.month == m)]
      f_dec_eff = df_v["F_DEC_EFF"]
      dec_m_mask = (pd.to_datetime(f_dec_eff).dt.year == y) & (pd.to_datetime(f_dec_eff).dt.month == m)
      es_mes_actual_flag = (y == año_sel) and (m == mes_sel)

      if es_mes_actual_flag:
        df_ap_curr = df_v_mes[(pd.to_datetime(df_v_mes["F_DEC_EFF"]).dt.year == y) & (pd.to_datetime(df_v_mes["F_DEC_EFF"]).dt.month == m) & (df_v_mes["DECISION"] == "A")]
        if not df_ap_curr.empty:
          max_d = int(pd.to_datetime(df_ap_curr["F_VTA"]).dt.day.max())
        else: max_d = num_dias_m
      else: max_d = num_dias_m

      dias, pct_acum_list = [], []
      for d in range(1, max_d + 1):
        f_corte = date(y, m, d)
        leads_acum = (df_v_mes["ESTADO"] == "LEAD EFECTIVO") & (df_v_mes["F_VTA"] <= f_corte)
        total_leads = leads_acum.sum()

        ap_mes_mask = ((pd.to_datetime(df_v["F_VTA"]).dt.year == y) & (pd.to_datetime(df_v["F_VTA"]).dt.month == m) & (pd.to_datetime(f_dec_eff).dt.year == y) & (pd.to_datetime(f_dec_eff).dt.month == m) & (df_v["DECISION"] == "A") & (df_v["F_VTA"] <= f_corte))
        ap_mes_acum = ap_mes_mask.sum()
        ap_cos_mask = (dec_m_mask & (df_v["DECISION"] == "A") & (pd.to_datetime(df_v["F_VTA"]) < pd.Timestamp(inicio_m)) & (pd.to_datetime(f_dec_eff).dt.date <= f_corte))
        ap_cos_acum = ap_cos_mask.sum()
        ap_total_acum = ap_mes_acum if es_mes_actual_flag else (ap_mes_acum + ap_cos_acum)

        pct = (ap_total_acum / total_leads * 100.0) if total_leads > 0 else 0.0
        dias.append(d)
        pct_acum_list.append(round(pct, 2))

      return dias, pct_acum_list

    fig_tend = go.Figure()
    colores_meses = ["#ea580c", "#15803d", "#0284c7", "#a855f7"]

    for idx, (y_m, m_m) in enumerate(meses_tendencia):
      dias_m, pcts_m = calcular_tendencia_mes(y_m, m_m, df_ventas)
      nombre_m = nombres_meses.get(m_m, str(m_m)).lower()
      color_m = colores_meses[idx % len(colores_meses)]

      text_labels = [""] * len(pcts_m)
      if pcts_m: text_labels[-1] = f"<b>{pcts_m[-1]:.1f}%</b>".replace(".", ",")

      fig_tend.add_trace(go.Scatter(x=dias_m, y=pcts_m, name=nombre_m, mode="lines+markers+text", line=dict(color=color_m, width=3), marker=dict(size=5, color=color_m), text=text_labels, textposition="top right", textfont=dict(size=13, color=color_m)))

    fig_tend.update_layout(title="<b>Tendencia AP</b>", xaxis=dict(title="Día del Mes"), yaxis=dict(title="% Aprobación Acumulada", ticksuffix="%"), plot_bgcolor="#ffffff", height=520, hovermode="x unified")
    st.plotly_chart(fig_tend, use_container_width=True)

    # DÍA HÁBIL Y FUNNEL
    st.divider()
    st.markdown("### 🗓️ Módulo de Análisis por Día Hábil y Funnel (ÚLTIMOS MESES)")

    def generar_serie_dia_habil(y, m, df_v):
      num_dias_m = calendar.monthrange(y, m)[1]
      festivos = holidays.Mexico(years=y)
      fechas = [date(y, m, d) for d in range(1, num_dias_m + 1)]
      dias_habiles = [f for f in fechas if f.weekday() != 6 and f not in festivos]

      df_v_mes = df_v[(pd.to_datetime(df_v["F_VTA"]).dt.year == y) & (pd.to_datetime(df_v["F_VTA"]).dt.month == m)]
      es_mes_actual_flag = (y == año_sel) and (m == mes_sel)

      if es_mes_actual_flag:
        df_ap_curr = df_v_mes[(pd.to_datetime(df_v_mes["F_DEC_EFF"]).dt.year == y) & (pd.to_datetime(df_v_mes["F_DEC_EFF"]).dt.month == m) & (df_v_mes["DECISION"] == "A")]
        if not df_ap_curr.empty: max_f_ap = pd.to_datetime(df_ap_curr["F_VTA"]).dt.date.max()
        else: max_f_ap = date.today()
      else: max_f_ap = date(y, m, num_dias_m)

      records = []
      le_acum, ap_acum = 0, 0
      for dh_idx, f in enumerate(dias_habiles, start=1):
        if es_mes_actual_flag and f > max_f_ap: break

        sub_f = df_v_mes[df_v_mes["F_VTA"] == f]
        le_dia = (sub_f["ESTADO"] == "LEAD EFECTIVO").sum()
        ap_dia = ((sub_f["ESTADO"] == "LEAD EFECTIVO") & (pd.to_datetime(sub_f["F_DEC_EFF"]).dt.year == y) & (pd.to_datetime(sub_f["F_DEC_EFF"]).dt.month == m) & (sub_f["DECISION"] == "A")).sum()

        le_acum += le_dia
        ap_acum += ap_dia
        pct_acum = (ap_acum / le_acum * 100.0) if le_acum > 0 else 0.0

        records.append({"Año": y, "Mes": m, "Fecha": f, "Día_Hábil": dh_idx, "Label_DH": f"DH {dh_idx}", "LE_Día": le_dia, "LE_Acum": le_acum, "AP_MES_Día": ap_dia, "AP_MES_Acum": ap_acum, "%_AP_MES_Acum": round(pct_acum, 2)})
      return pd.DataFrame(records)

    df_dh_todos = pd.DataFrame()
    for y_m, m_m in meses_tendencia:
      df_m_dh = generar_serie_dia_habil(y_m, m_m, df_ventas)
      if not df_m_dh.empty: df_dh_todos = pd.concat([df_dh_todos, df_m_dh], ignore_index=True)

    def generar_funnel_dia_habil(y, m, df_v):
      num_dias_m = calendar.monthrange(y, m)[1]
      festivos = holidays.Mexico(years=y)
      fechas = [date(y, m, d) for d in range(1, num_dias_m + 1)]
      dias_habiles = [f for f in fechas if f.weekday() != 6 and f not in festivos]

      df_v_mes = df_v[(pd.to_datetime(df_v["F_VTA"]).dt.year == y) & (pd.to_datetime(df_v["F_VTA"]).dt.month == m)]
      es_mes_actual_flag = (y == año_sel) and (m == mes_sel)

      if es_mes_actual_flag:
        df_ap_curr = df_v_mes[(pd.to_datetime(df_v_mes["F_DEC_EFF"]).dt.year == y) & (pd.to_datetime(df_v_mes["F_DEC_EFF"]).dt.month == m) & (df_v_mes["DECISION"] == "A")]
        if not df_ap_curr.empty: max_f_ap = pd.to_datetime(df_ap_curr["F_VTA"]).dt.date.max()
        else: max_f_ap = date.today()
      else: max_f_ap = date(y, m, num_dias_m)

      records = []
      le_acum, eval_acum, decl_acum, nogest_acum, canc_acum = 0, 0, 0, 0, 0
      for dh_idx, f in enumerate(dias_habiles, start=1):
        if es_mes_actual_flag and f > max_f_ap: break

        sub_f = df_v_mes[df_v_mes["F_VTA"] == f]
        is_le = sub_f["ESTADO"] == "LEAD EFECTIVO"
        dec = sub_f["DECISION"].astype(str).str.strip().str.upper()

        le_dia = is_le.sum()
        eval_dia = (is_le & dec.isin(["A", "D", "P", "C"])).sum()
        decl_dia = (is_le & (dec == "D")).sum()
        nogest_dia = (is_le & sub_f["BX_EMPTY"]).sum()
        canc_dia = (is_le & (dec == "C")).sum()

        le_acum += le_dia
        eval_acum += eval_dia
        decl_acum += decl_dia
        nogest_acum += nogest_dia
        canc_acum += canc_dia

        pct_eval = (eval_acum / le_acum * 100.0) if le_acum > 0 else 0.0
        pct_decl = (decl_acum / le_acum * 100.0) if le_acum > 0 else 0.0
        pct_nogest = (nogest_acum / le_acum * 100.0) if le_acum > 0 else 0.0
        pct_canc = (canc_acum / le_acum * 100.0) if le_acum > 0 else 0.0

        records.append({
            "Año": y, "Mes": m, "Fecha": f, "Día_Hábil": dh_idx, "Label_DH": f"DH {dh_idx}",
            "LE_Acum": le_acum,
            "Eval_Acum": eval_acum,
            "%_Eval_Acum": round(pct_eval, 2),
            "Decl_Acum": decl_acum,
            "%_Decl_Acum": round(pct_decl, 2),
            "NoGest_Acum": nogest_acum,
            "%_NoGest_Acum": round(pct_nogest, 2),
            "Canc_Acum": canc_acum,
            "%_Canc_Acum": round(pct_canc, 2)
        })
      return pd.DataFrame(records)

    df_dh_funnel = pd.DataFrame()
    for y_m, m_m in meses_tendencia:
      df_m_fun = generar_funnel_dia_habil(y_m, m_m, df_ventas)
      if not df_m_fun.empty: df_dh_funnel = pd.concat([df_dh_funnel, df_m_fun], ignore_index=True)

    df_dh_curr_nov = df_dh_todos[(df_dh_todos["Año"] == año_sel) & (df_dh_todos["Mes"] == mes_sel)]
    max_dh_evaluado_num = int(df_dh_curr_nov["Día_Hábil"].max()) if not df_dh_curr_nov.empty else 7

    opciones_meses_dict = {f"{nombres_meses.get(m, str(m)).title()} ({y})": (y, m) for y, m in meses_tendencia}
    default_meses_nombres = [k for k in opciones_meses_dict.keys() if "Agosto" not in k]

    dh_lista_todas = sorted(df_dh_todos["Label_DH"].drop_duplicates().tolist(), key=lambda x: int(re.search(r'\d+', str(x)).group()) if re.search(r'\d+', str(x)) else 0) if not df_dh_todos.empty else []
    default_dh_evaluados = [dh for dh in dh_lista_todas if int(re.search(r'\d+', str(dh)).group()) <= max_dh_evaluado_num]

    st.markdown("##### 🎛️ Panel de Filtros Unificados (Aplica a Tablas y Gráficos de Día Hábil y Funnel)")
    col_fil_unif1, col_fil_unif2 = st.columns(2)

    with col_fil_unif1:
      meses_dh_nombres_sel = st.multiselect(
          "Meses a Comparar:",
          options=list(opciones_meses_dict.keys()),
          default=default_meses_nombres,
          key="shared_meses_select"
      )
      meses_tendencia_filtrados = [opciones_meses_dict[k] for k in meses_dh_nombres_sel if k in opciones_meses_dict]

    with col_fil_unif2:
      dh_filtro_compartido = st.multiselect(
          "Filtrar Días Hábiles (DH):",
          options=dh_lista_todas,
          default=default_dh_evaluados,
          key="shared_dh_select"
      )

    st.subheader("🗓️ Análisis por Día Hábil & Proyección de Maduración AP Mes")

    col_ctrl1, col_ctrl2 = st.columns([2.5, 1.0])
    with col_ctrl1:
      metricas_dh_sel = st.multiselect(
          "Filtro de Indicadores AP Mes:",
          options=["% Conversión AP Mes Acumulada", "Aprobadas (AP MES) Acumuladas", "Leads Efectivos Acumulados"],
          default=["% Conversión AP Mes Acumulada", "Aprobadas (AP MES) Acumuladas", "Leads Efectivos Acumulados"],
          key="m1_metricas_select"
      )
    with col_ctrl2:
      st.markdown("<div style='height: 28px;'></div>", unsafe_allow_html=True)
      vista_tabla_dh = st.checkbox("Mostrar Matriz Comparativa AP Mes", value=True, key="m1_vista_tabla")

    df_dh_todos_plot = df_dh_todos.copy()
    if dh_filtro_compartido:
      df_dh_todos_plot = df_dh_todos_plot[df_dh_todos_plot["Label_DH"].isin(dh_filtro_compartido)]

    if not df_dh_todos_plot.empty and meses_tendencia_filtrados:
      fig_dh = make_subplots(specs=[[{"secondary_y": True}]])
      colores_dh = ["#ea580c", "#15803d", "#0284c7", "#a855f7"]

      for idx, (y_m, m_m) in enumerate(meses_tendencia_filtrados):
        sub_dh = df_dh_todos_plot[(df_dh_todos_plot["Año"] == y_m) & (df_dh_todos_plot["Mes"] == m_m)]
        if sub_dh.empty: continue
        nombre_m_str = nombres_meses.get(m_m, str(m_m)).title()
        c_base = colores_dh[idx % len(colores_dh)]

        if "% Conversión AP Mes Acumulada" in metricas_dh_sel:
          labels_pct = [f"<b>{v:.1f}%</b>" for v in sub_dh["%_AP_MES_Acum"]]
          fig_dh.add_trace(go.Scatter(x=sub_dh["Label_DH"], y=sub_dh["%_AP_MES_Acum"], name=f"% AP Mes ({nombre_m_str})", mode="lines+markers+text", line=dict(color=c_base, width=3), text=labels_pct, textposition="top center", textfont=dict(size=11, color=c_base)), secondary_y=False)

        if "Aprobadas (AP MES) Acumuladas" in metricas_dh_sel:
          fig_dh.add_trace(go.Bar(x=sub_dh["Label_DH"], y=sub_dh["AP_MES_Acum"], name=f"AP Acum ({nombre_m_str})", opacity=0.35, marker_color=c_base, text=[f"<b>{int(v)}</b>" for v in sub_dh["AP_MES_Acum"]], textposition="auto"), secondary_y=True)

        if "Leads Efectivos Acumulados" in metricas_dh_sel:
          fig_dh.add_trace(go.Scatter(x=sub_dh["Label_DH"], y=sub_dh["LE_Acum"], name=f"LE Acum ({nombre_m_str})", mode="lines+markers", line=dict(color=c_base, width=2, dash="dot")), secondary_y=True)

      fig_dh.update_layout(title="<b>Tendencia AP Mes Acumulado & Volúmenes por Día Hábil</b>", barmode='group', height=550, hovermode="x unified", legend=dict(orientation="h", yanchor="bottom", y=-0.25, xanchor="center", x=0.5))
      fig_dh.update_yaxes(title_text="% Conversión AP Mes", ticksuffix="%", secondary_y=False)
      fig_dh.update_yaxes(title_text="Volumen (APs / Leads)", showgrid=False, secondary_y=True)
      st.plotly_chart(fig_dh, use_container_width=True)

      if vista_tabla_dh:
        dh_labels_m1 = sorted(df_dh_todos_plot["Label_DH"].dropna().unique().tolist(), key=lambda x: int(re.search(r'\d+', str(x)).group()) if re.search(r'\d+', str(x)) else 0)
        df_matrix = pd.DataFrame({"Label_DH": dh_labels_m1})

        for y_m, m_m in meses_tendencia_filtrados:
            m_name = nombres_meses.get(m_m, str(m_m)).title()
            sub_df = df_dh_todos_plot[(df_dh_todos_plot["Año"] == y_m) & (df_dh_todos_plot["Mes"] == m_m)]
            mapping_ap_pct = dict(zip(sub_df["Label_DH"], sub_df["%_AP_MES_Acum"]))
            mapping_ap_vol = dict(zip(sub_df["Label_DH"], sub_df["AP_MES_Acum"]))
            mapping_le_vol = dict(zip(sub_df["Label_DH"], sub_df["LE_Acum"]))
            
            if "% Conversión AP Mes Acumulada" in metricas_dh_sel: df_matrix[f"% AP ({m_name})"] = df_matrix["Label_DH"].map(mapping_ap_pct)
            if "Aprobadas (AP MES) Acumuladas" in metricas_dh_sel: df_matrix[f"APs ({m_name})"] = df_matrix["Label_DH"].map(mapping_ap_vol)
            if "Leads Efectivos Acumulados" in metricas_dh_sel: df_matrix[f"LEs ({m_name})"] = df_matrix["Label_DH"].map(mapping_le_vol)

        df_matrix_html = df_matrix.astype(object)
        curr_m_name = nombres_meses.get(mes_sel).title()
        curr_col_pct = f"% AP ({curr_m_name})"
        curr_col_ap = f"APs ({curr_m_name})"
        curr_col_le = f"LEs ({curr_m_name})"

        idx_curr_m = [i for i, (y, m) in enumerate(meses_tendencia) if y == año_sel and m == mes_sel]
        if idx_curr_m and idx_curr_m[0] > 0:
            prev_m_tuple = meses_tendencia[idx_curr_m[0] - 1]
            prev_m_name = nombres_meses.get(prev_m_tuple[1]).title()
            prev_m_pct_col = f"% AP ({prev_m_name})"
            prev_m_ap_col = f"APs ({prev_m_name})"
            prev_m_le_col = f"LEs ({prev_m_name})"
        else:
            prev_m_pct_col = prev_m_ap_col = prev_m_le_col = None

        prev_cols_pct = [f"% AP ({nombres_meses.get(m).title()})" for y, m in meses_tendencia if not (y == año_sel and m == mes_sel)]
        prev_cols_ap = [f"APs ({nombres_meses.get(m).title()})" for y, m in meses_tendencia if not (y == año_sel and m == mes_sel)]
        prev_cols_le = [f"LEs ({nombres_meses.get(m).title()})" for y, m in meses_tendencia if not (y == año_sel and m == mes_sel)]

        for col in df_matrix.columns:
            if col == "Label_DH": continue
            for idx in df_matrix.index:
                val = df_matrix.at[idx, col]
                if pd.isna(val):
                    df_matrix_html.at[idx, col] = "-"
                else:
                    if "% AP" in col:
                        if col == curr_col_pct:
                            prev_vals = [df_matrix.at[idx, pc] for pc in prev_cols_pct if pc in df_matrix.columns and pd.notna(df_matrix.at[idx, pc])]
                            prom_html = ""
                            if prev_vals:
                                avg_prev = sum(prev_vals) / len(prev_vals)
                                arrow_p = "⬆️" if val >= avg_prev else "⬇️"
                                color_p = "#15803d" if val >= avg_prev else "#b91c1c"
                                prom_html = f'<span style="font-size:10px; color:{color_p}; font-weight:bold;">{arrow_p} Prom: {avg_prev:.2f}%</span>'
                            
                            ant_html = ""
                            if prev_m_pct_col and prev_m_pct_col in df_matrix.columns and pd.notna(df_matrix.at[idx, prev_m_pct_col]):
                                val_ant = df_matrix.at[idx, prev_m_pct_col]
                                arrow_a = "⬆️" if val >= val_ant else "⬇️"
                                color_a = "#15803d" if val >= val_ant else "#b91c1c"
                                ant_html = f'<span style="font-size:10px; color:{color_a}; font-weight:bold;">{arrow_a} vs Ant: {val_ant:.2f}%</span>'
                            
                            sub_info = "<br>".join([h for h in [prom_html, ant_html] if h])
                            if sub_info:
                                df_matrix_html.at[idx, col] = f'<div style="text-align:center; line-height:1.2;"><b>{val:.2f}%</b><br>{sub_info}</div>'
                            else:
                                df_matrix_html.at[idx, col] = f'<div style="text-align:center;"><b>{val:.2f}%</b></div>'
                        else:
                            df_matrix_html.at[idx, col] = f'<div style="text-align:center;">{val:.2f}%</div>'

                    elif "APs (" in col:
                        if col == curr_col_ap:
                            prev_vals = [df_matrix.at[idx, pc] for pc in prev_cols_ap if pc in df_matrix.columns and pd.notna(df_matrix.at[idx, pc])]
                            prom_html = ""
                            if prev_vals:
                                avg_prev = sum(prev_vals) / len(prev_vals)
                                arrow_p = "⬆️" if val >= avg_prev else "⬇️"
                                color_p = "#15803d" if val >= avg_prev else "#b91c1c"
                                prom_html = f'<span style="font-size:10px; color:{color_p}; font-weight:bold;">{arrow_p} Prom: {int(round(avg_prev))}</span>'
                            
                            ant_html = ""
                            if prev_m_ap_col and prev_m_ap_col in df_matrix.columns and pd.notna(df_matrix.at[idx, prev_m_ap_col]):
                                val_ant = df_matrix.at[idx, prev_m_ap_col]
                                arrow_a = "⬆️" if val >= val_ant else "⬇️"
                                color_a = "#15803d" if val >= val_ant else "#b91c1c"
                                ant_html = f'<span style="font-size:10px; color:{color_a}; font-weight:bold;">{arrow_a} vs Ant: {int(val_ant)}</span>'
                            
                            sub_info = "<br>".join([h for h in [prom_html, ant_html] if h])
                            if sub_info:
                                df_matrix_html.at[idx, col] = f'<div style="text-align:center; line-height:1.2;"><b>{int(val):,}</b><br>{sub_info}</div>'
                            else:
                                df_matrix_html.at[idx, col] = f'<div style="text-align:center;"><b>{int(val):,}</b></div>'
                        else:
                            df_matrix_html.at[idx, col] = f'<div style="text-align:center;">{int(val):,}</div>'

                    elif "LEs (" in col:
                        if col == curr_col_le:
                            prev_vals = [df_matrix.at[idx, pc] for pc in prev_cols_le if pc in df_matrix.columns and pd.notna(df_matrix.at[idx, pc])]
                            prom_html = ""
                            if prev_vals:
                                avg_prev = sum(prev_vals) / len(prev_vals)
                                arrow_p = "⬆️" if val >= avg_prev else "⬇️"
                                color_p = "#15803d" if val >= avg_prev else "#b91c1c"
                                prom_html = f'<span style="font-size:10px; color:{color_p}; font-weight:bold;">{arrow_p} Prom: {int(round(avg_prev)):,}</span>'
                            
                            ant_html = ""
                            if prev_m_le_col and prev_m_le_col in df_matrix.columns and pd.notna(df_matrix.at[idx, prev_m_le_col]):
                                val_ant = df_matrix.at[idx, prev_m_le_col]
                                arrow_a = "⬆️" if val >= val_ant else "⬇️"
                                color_a = "#15803d" if val >= val_ant else "#b91c1c"
                                ant_html = f'<span style="font-size:10px; color:{color_a}; font-weight:bold;">{arrow_a} vs Ant: {int(val_ant):,}</span>'
                            
                            sub_info = "<br>".join([h for h in [prom_html, ant_html] if h])
                            if sub_info:
                                df_matrix_html.at[idx, col] = f'<div style="text-align:center; line-height:1.2;"><b>{int(val):,}</b><br>{sub_info}</div>'
                            else:
                                df_matrix_html.at[idx, col] = f'<div style="text-align:center;"><b>{int(val):,}</b></div>'
                        else:
                            df_matrix_html.at[idx, col] = f'<div style="text-align:center;">{int(val):,}</div>'

        html_table = df_matrix_html.to_html(escape=False, index=False)
        html_table = html_table.replace('<table border="1" class="dataframe">', '<table style="width: 100%; border-collapse: collapse; font-size: 12.5px; font-family: sans-serif; background-color: #ffffff; border: 1px solid #cbd5e1; margin-bottom: 20px;">')
        html_table = html_table.replace('<th>', '<th style="background-color: #f8fafc; border-bottom: 2px solid #94a3b8; padding: 10px 8px; text-align: center; color: #1e293b; font-weight: 700;">')
        html_table = html_table.replace('<td>', '<td style="border-bottom: 1px solid #e2e8f0; padding: 10px 8px; text-align: center; color: #0f172a; vertical-align: middle;">')

        st.markdown("##### 📋 Matriz Comparativa Detallada por Día Hábil (AP Mes)")
        st.markdown(f'<div style="overflow-x: auto; border-radius: 8px; box-shadow: 0 1px 3px rgba(0,0,0,0.1);">{html_table}</div>', unsafe_allow_html=True)

    df_dh_curr = (df_dh_todos[(df_dh_todos["Año"] == año_sel) & (df_dh_todos["Mes"] == mes_sel)] if "Mes" in df_dh_todos.columns and not df_dh_todos.empty else pd.DataFrame())

    if not df_dh_curr.empty:
      ult_row_dh = df_dh_curr.iloc[-1]
      dh_act_num = int(ult_row_dh["Día_Hábil"])
      fecha_ult_ap_dt = ult_row_dh["Fecha"]
      pct_act_dh = ult_row_dh["%_AP_MES_Acum"]
      ap_act_dh = int(ult_row_dh["AP_MES_Acum"])
      le_act_dh = int(ult_row_dh["LE_Acum"])

      df_dh_prevs = df_dh_todos[(df_dh_todos["Día_Hábil"] == dh_act_num) & ((df_dh_todos["Año"] != año_sel) | (df_dh_todos["Mes"] != mes_sel))]
      prom_pct_prev_dh = (df_dh_prevs["%_AP_MES_Acum"].mean() if not df_dh_prevs.empty else 4.0)
      diff_vs_hist_dh = pct_act_dh - prom_pct_prev_dh
      
      if len(meses_tendencia) > 1:
          y_prev, m_prev = meses_tendencia[-2]
          nombre_mes_anterior = nombres_meses.get(m_prev).title()
          df_dh_mes_anterior = df_dh_todos[(df_dh_todos["Año"] == y_prev) & (df_dh_todos["Mes"] == m_prev) & (df_dh_todos["Día_Hábil"] == dh_act_num)]
          if not df_dh_mes_anterior.empty:
              pct_mes_anterior = df_dh_mes_anterior.iloc[0]["%_AP_MES_Acum"]
              ap_mes_anterior = int(df_dh_mes_anterior.iloc[0]["AP_MES_Acum"])
              diff_ap_vs_prev = ap_act_dh - ap_mes_anterior
              diff_pct_prev = pct_act_dh - pct_mes_anterior
              txt_comp_anterior = f"A la misma fecha del mes de <b>{nombre_mes_anterior} (DH {dh_act_num})</b>, se registraron <b>{ap_mes_anterior} APs ({pct_mes_anterior:.2f}%)</b>. Actualmente registramos <b>{ap_act_dh} APs ({pct_act_dh:.2f}%)</b>, lo que representa una variación de <b style='color:{'#15803d' if diff_ap_vs_prev >= 0 else '#b91c1c'};'>{diff_ap_vs_prev:+d} APs</b> y <b style='color:{'#15803d' if diff_pct_prev >= 0 else '#b91c1c'};'>{diff_pct_prev:+.2f}%</b>."
          else: txt_comp_anterior = "No hay datos consolidados del mes anterior en este mismo día hábil."
      else: txt_comp_anterior = "Histórico mensual insuficiente para comparar."

      dias_lag = 4
      fecha_inicio_maduracion = fecha_ult_ap_dt - timedelta(days=dias_lag)
      df_ventas_curr_m = df_ventas[(pd.to_datetime(df_ventas["F_VTA"]).dt.year == año_sel) & (pd.to_datetime(df_ventas["F_VTA"]).dt.month == mes_sel)]
      
      leads_en_ventana = df_ventas_curr_m[(df_ventas_curr_m["ESTADO"] == "LEAD EFECTIVO") & (df_ventas_curr_m["F_VTA"] >= fecha_inicio_maduracion) & (df_ventas_curr_m["F_VTA"] <= fecha_ult_ap_dt)]
      volumen_leads_ventana = leads_en_ventana.shape[0]
      leads_pendientes_ventana = leads_en_ventana[leads_en_ventana["BX_EMPTY"] | (leads_en_ventana["DECISION"] == "P")].shape[0]

      leads_cerrados = df_ventas_curr_m[(df_ventas_curr_m["ESTADO"] == "LEAD EFECTIVO") & (df_ventas_curr_m["F_VTA"] < fecha_inicio_maduracion)]
      ap_cerradas = leads_cerrados[(pd.to_datetime(leads_cerrados["F_DEC_EFF"]).dt.year == año_sel) & (pd.to_datetime(leads_cerrados["F_DEC_EFF"]).dt.month == mes_sel) & (leads_cerrados["DECISION"] == "A")].shape[0]
      
      tasa_cierre_real_mes_curso = (ap_cerradas / leads_cerrados.shape[0]) if leads_cerrados.shape[0] > 0 else (pct_act_dh / 100.0)
      
      ap_adicionales_estimadas = int(volumen_leads_ventana * tasa_cierre_real_mes_curso) 
      aps_ya_caidas_ventana = leads_en_ventana[(pd.to_datetime(leads_en_ventana["F_DEC_EFF"]).dt.year == año_sel) & (pd.to_datetime(leads_en_ventana["F_DEC_EFF"]).dt.month == mes_sel) & (leads_en_ventana["DECISION"] == "A")].shape[0]
      ap_remanentes = max(0, ap_adicionales_estimadas - aps_ya_caidas_ventana)
      
      ap_proyectadas_total_mes = ap_act_dh + ap_remanentes
      pct_proyectado_cierre = (ap_proyectadas_total_mes / le_act_dh * 100.0) if le_act_dh > 0 else pct_act_dh

      badge_maduracion = (f'<span class="arrow-badge-up">⬆️ Proyección al Cierre: {pct_proyectado_cierre:.1f}% AP</span>' if pct_proyectado_cierre >= prom_pct_prev_dh else f'<span class="arrow-badge-down">⬇️ Proyección Ajustada: {pct_proyectado_cierre:.1f}% AP</span>')

      st.markdown(
          f"""
          <div class="diag-box">
              <div class="diag-header">📌 Diagnóstico Gerencial de Maduración AP Mes — AL DÍA HÁBIL {dh_act_num} ({fecha_ult_ap_dt.strftime('%d-%b')})</div>
              <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:12px;">
                  <div>
                      <span style="font-size:13px; color:#64748b; font-weight:700;">CONVERSIÓN ACTUAL AL DH {dh_act_num}:</span>
                      <b style="font-size:18px; color:#0f172a; margin-left:8px;">{pct_act_dh:.2f}%</b>
                      <span style="font-size:12px; color:#475569;">({ap_act_dh} AP / {le_act_dh:,} LE)</span>
                  </div>
                  <div>{badge_maduracion}</div>
              </div>
              <div style="border-top: 1px dashed #cbd5e1; padding-top:10px;">
                  <div style="font-size:13px; font-weight:800; color:#0f172a; margin-bottom:6px;">Análisis de Maduración y Cartera Reciente:</div>
                  <div class="causal-item">
- <b>Comparativa Histórica en el mismo Día Hábil (DH {dh_act_num}):</b> El desempeño actual registra una variación de <b style="color:{'#15803d' if diff_vs_hist_dh >= 0 else '#b91c1c'}">{diff_vs_hist_dh:+.2f}%</b> frente al promedio de meses anteriores ({prom_pct_prev_dh:.2f}%).
                  </div>
                  <div class="causal-item">
- <b>vs Mes Anterior:</b> {txt_comp_anterior}
                  </div>
                  <div class="causal-item">
- <b>Leads en Proceso de Maduración (Lag Operativo):</b> Existen <b>{leads_pendientes_ventana} Leads Efectivos</b> generados recientemente con estado no evaluado o pendiente.
                  </div>
                  <div class="causal-item">
- <b>Proyección Incremental Estimada:</b> Con base en la tasa de conversión media acumulada de los días ya cerrados del mes en curso (<b>{(tasa_cierre_real_mes_curso*100):.2f}%</b>), se estiman <b>+{ap_remanentes} aprobaciones adicionales</b> sobre la venta reciente en proceso de maduración, elevando las ventas a <b>{ap_proyectadas_total_mes} AP MES</b> ({pct_proyectado_cierre:.2f}% AP Mes).
                  </div>
                  <div style="background-color:#f8fafc; padding:10px 12px; border-radius:6px; margin-top:10px; font-size:12px; color:#334155; border-left:4px solid #15803d;">
                      <div style="font-weight:800; color:#0f172a; margin-bottom:4px;">📌 Conclusión & Oportunidad de Mejora:</div>
                      <div>La actual conversión del <b>{pct_act_dh:.2f}%</b> a corte del DH {dh_act_num} está fuertemente influenciada por el volumen sin dictaminar de la última semana. Con la regularización esperada de los <b>{leads_pendientes_ventana} trámites recientes</b>, proyectamos sumar <b>+{ap_remanentes} APs</b>, alcanzando <b>{ap_proyectadas_total_mes} AP MES</b> en total y elevando la tasa al <b>{pct_proyectado_cierre:.1f}% AP Mes</b>. Se debe trabajar en optimizar la calidad inicial del perfilamiento en piso para garantizar dictámenes de rápida validación.</div>
                  </div>
              </div>
          </div>
          """,
          unsafe_allow_html=True,
      )

    st.divider()
    st.subheader("🔄 Análisis de Funnel & Estado de Leads por Día Hábil (ACUMULADO)")

    metricas_funnel_map = {
        "Leads Efectivos": ("LE_Acum", "vol"),
        "Evaluados": ("Eval_Acum", "vol"),
        "% Evaluado": ("%_Eval_Acum", "pct"),
        "Declinados": ("Decl_Acum", "vol"),
        "% Declinado": ("%_Decl_Acum", "pct"),
        "No Gestionados": ("NoGest_Acum", "vol"),
        "% No Gestionado": ("%_NoGest_Acum", "pct"),
        "Cancelados": ("Canc_Acum", "vol"),
        "% Cancelado": ("%_Canc_Acum", "pct"),
    }

    col_f1, col_f2 = st.columns([2.5, 1.0])
    with col_f1:
      met_funnel_sel = st.multiselect(
          "Filtro de Métricas de Funnel:",
          options=list(metricas_funnel_map.keys()),
          default=["Leads Efectivos", "Evaluados", "% Evaluado", "% Declinado", "% Cancelado", "% No Gestionado"],
          key="funnel_metricas_select"
      )
    with col_f2:
      st.markdown("<div style='height: 28px;'></div>", unsafe_allow_html=True)
      vista_matriz_funnel = st.checkbox("Mostrar Matriz Comparativa Funnel", value=True, key="funnel_vista_tabla")

    df_dh_funnel_plot = df_dh_funnel.copy()
    if dh_filtro_compartido:
      df_dh_funnel_plot = df_dh_funnel_plot[df_dh_funnel_plot["Label_DH"].isin(dh_filtro_compartido)]

    if not df_dh_funnel_plot.empty and meses_tendencia_filtrados:
      fig_fun = make_subplots(specs=[[{"secondary_y": True}]])
      colores_fun = ["#ea580c", "#15803d", "#0284c7", "#a855f7"]

      for idx, (y_m, m_m) in enumerate(meses_tendencia_filtrados):
        sub_fun = df_dh_funnel_plot[(df_dh_funnel_plot["Año"] == y_m) & (df_dh_funnel_plot["Mes"] == m_m)]
        if sub_fun.empty: continue
        nombre_m_str = nombres_meses.get(m_m, str(m_m)).title()
        c_base = colores_fun[idx % len(colores_fun)]

        for met_label in met_funnel_sel:
          col_key, kind = metricas_funnel_map[met_label]
          is_pct = kind == "pct"
          dash_style = "solid" if "Eval" in met_label else ("dash" if "Decl" in met_label else "dot")
          
          if is_pct: text_labels = [f"<b>{v:.1f}%</b>" for v in sub_fun[col_key]]
          else: text_labels = [f"<b>{int(v):,}</b>" for v in sub_fun[col_key]]

          fig_fun.add_trace(
              go.Scatter(
                  x=sub_fun["Label_DH"],
                  y=sub_fun[col_key],
                  name=f"{met_label} ({nombre_m_str})",
                  mode="lines+markers+text",
                  text=text_labels,
                  textposition="top center",
                  textfont=dict(size=10),
                  line=dict(color=c_base, width=2.5, dash=dash_style),
              ),
              secondary_y=not is_pct
          )

      fig_fun.update_layout(title="<b>Comportamiento Acumulado de Funnel por Día Hábil</b>", barmode='group', height=560, hovermode="x unified", legend=dict(orientation="h", yanchor="bottom", y=-0.3, xanchor="center", x=0.5))
      fig_fun.update_yaxes(title_text="Porcentaje Acumulado (%)", ticksuffix="%", secondary_y=False)
      fig_fun.update_yaxes(title_text="Volumen Acumulado (Cantidad)", showgrid=False, secondary_y=True)
      st.plotly_chart(fig_fun, use_container_width=True)

      if vista_matriz_funnel:
        dh_labels_m2 = sorted(df_dh_funnel_plot["Label_DH"].dropna().unique().tolist(), key=lambda x: int(re.search(r'\d+', str(x)).group()) if re.search(r'\d+', str(x)) else 0)
        df_matrix_f = pd.DataFrame({"Label_DH": dh_labels_m2})

        for y_m, m_m in meses_tendencia_filtrados:
          m_name = nombres_meses.get(m_m, str(m_m)).title()
          sub_df = df_dh_funnel_plot[(df_dh_funnel_plot["Año"] == y_m) & (df_dh_funnel_plot["Mes"] == m_m)]
          for met_label in met_funnel_sel:
            col_key, kind = metricas_funnel_map[met_label]
            mapping = dict(zip(sub_df["Label_DH"], sub_df[col_key]))
            df_matrix_f[f"{met_label} ({m_name})"] = df_matrix_f["Label_DH"].map(mapping)

        df_matrix_f_html = df_matrix_f.astype(object)
        curr_m_name = nombres_meses.get(mes_sel).title()

        idx_curr_m = [i for i, (y, m) in enumerate(meses_tendencia) if y == año_sel and m == mes_sel]
        prev_m_name = nombres_meses.get(meses_tendencia[idx_curr_m[0] - 1][1]).title() if (idx_curr_m and idx_curr_m[0] > 0) else None
        prev_months_names = [nombres_meses.get(m).title() for y, m in meses_tendencia if not (y == año_sel and m == mes_sel)]

        for col in df_matrix_f.columns:
          if col == "Label_DH": continue
          is_curr_month_col = f"({curr_m_name})" in col
          base_met = col.rsplit(" (", 1)[0]
          kind = metricas_funnel_map[base_met][1] if base_met in metricas_funnel_map else "pct"

          for idx in df_matrix_f.index:
            val = df_matrix_f.at[idx, col]
            if pd.isna(val):
              df_matrix_f_html.at[idx, col] = "-"
            else:
              if is_curr_month_col:
                prev_cols_met = [f"{base_met} ({pm})" for pm in prev_months_names]
                prev_vals = [df_matrix_f.at[idx, pc] for pc in prev_cols_met if pc in df_matrix_f.columns and pd.notna(df_matrix_f.at[idx, pc])]

                prom_html = ""
                if prev_vals:
                  avg_prev = sum(prev_vals) / len(prev_vals)
                  if kind == "pct":
                    diff_prom = val - avg_prev
                    arrow_p = "⬆️" if diff_prom >= 0 else "⬇️"
                    color_p = "#15803d" if (diff_prom >= 0 if "Eval" in base_met or "LE" in base_met else diff_prom <= 0) else "#b91c1c"
                    prom_html = f'<span style="font-size:10px; color:{color_p}; font-weight:bold;">{arrow_p} Prom: {diff_prom:+.1f}%</span>'
                  else:
                    pct_change_prom = ((val - avg_prev) / avg_prev * 100.0) if avg_prev > 0 else 0
                    arrow_p = "⬆️" if pct_change_prom >= 0 else "⬇️"
                    color_p = "#15803d" if pct_change_prom >= 0 else "#b91c1c"
                    prom_html = f'<span style="font-size:10px; color:{color_p}; font-weight:bold;">{arrow_p} Prom: {pct_change_prom:+.1f}%</span>'

                ant_html = ""
                if prev_m_name:
                  prev_col_ant = f"{base_met} ({prev_m_name})"
                  if prev_col_ant in df_matrix_f.columns and pd.notna(df_matrix_f.at[idx, prev_col_ant]):
                    val_ant = df_matrix_f.at[idx, prev_col_ant]
                    if kind == "pct":
                      diff_ant = val - val_ant
                      arrow_a = "⬆️" if diff_ant >= 0 else "⬇️"
                      color_a = "#15803d" if (diff_ant >= 0 if "Eval" in base_met or "LE" in base_met else diff_ant <= 0) else "#b91c1c"
                      ant_html = f'<span style="font-size:10px; color:{color_a}; font-weight:bold;">{arrow_a} vs Ant: {diff_ant:+.1f}%</span>'
                    else:
                      pct_change_ant = ((val - val_ant) / val_ant * 100.0) if val_ant > 0 else 0
                      arrow_a = "⬆️" if pct_change_ant >= 0 else "⬇️"
                      color_a = "#15803d" if pct_change_ant >= 0 else "#b91c1c"
                      ant_html = f'<span style="font-size:10px; color:{color_a}; font-weight:bold;">{arrow_a} vs Ant: {pct_change_ant:+.1f}%</span>'

                sub_info = "<br>".join([h for h in [prom_html, ant_html] if h])
                formatted_val = f"{val:.1f}%" if kind == "pct" else f"{int(val):,}"
                if sub_info:
                  df_matrix_f_html.at[idx, col] = f'<div style="text-align:center; line-height:1.2;"><b>{formatted_val}</b><br>{sub_info}</div>'
                else:
                  df_matrix_f_html.at[idx, col] = f'<div style="text-align:center;"><b>{formatted_val}</b></div>'
              else:
                formatted_val = f"{val:.1f}%" if kind == "pct" else f"{int(val):,}"
                df_matrix_f_html.at[idx, col] = f'<div style="text-align:center;">{formatted_val}</div>'

        html_table_f = df_matrix_f_html.to_html(escape=False, index=False)
        html_table_f = html_table_f.replace('<table border="1" class="dataframe">', '<table style="width: 100%; border-collapse: collapse; font-size: 12.5px; font-family: sans-serif; background-color: #ffffff; border: 1px solid #cbd5e1; margin-bottom: 20px;">')
        html_table_f = html_table_f.replace('<th>', '<th style="background-color: #f1f5f9; border-bottom: 2px solid #6366f1; padding: 10px 8px; text-align: center; color: #1e1b4b; font-weight: 700;">')
        html_table_f = html_table_f.replace('<td>', '<td style="border-bottom: 1px solid #e2e8f0; padding: 10px 8px; text-align: center; color: #0f172a; vertical-align: middle;">')

        st.markdown("##### 📋 Matriz Comparativa Detallada de Funnel por Día Hábil (ACUMULADO)")
        st.markdown(f'<div style="overflow-x: auto; border-radius: 8px; box-shadow: 0 1px 3px rgba(0,0,0,0.1);">{html_table_f}</div>', unsafe_allow_html=True)

      df_fun_curr = df_dh_funnel[(df_dh_funnel["Año"] == año_sel) & (df_dh_funnel["Mes"] == mes_sel)]
      if not df_fun_curr.empty:
        ult_fun = df_fun_curr.iloc[-1]
        dh_fun_num = int(ult_fun["Día_Hábil"])
        pct_eval_curr = ult_fun["%_Eval_Acum"]
        pct_nogest_curr = ult_fun["%_NoGest_Acum"]
        pct_decl_curr = ult_fun["%_Decl_Acum"]
        pct_canc_curr = ult_fun["%_Canc_Acum"]
        eval_acum_val = int(ult_fun["Eval_Acum"])
        le_acum_val = int(ult_fun["LE_Acum"])

        df_fun_prevs = df_dh_funnel[(df_dh_funnel["Día_Hábil"] == dh_fun_num) & ((df_dh_funnel["Año"] != año_sel) | (df_dh_funnel["Mes"] != mes_sel))]
        prom_eval_hist = df_fun_prevs["%_Eval_Acum"].mean() if not df_fun_prevs.empty else 20.0
        prom_nogest_hist = df_fun_prevs["%_NoGest_Acum"].mean() if not df_fun_prevs.empty else 1.0
        prom_decl_hist = df_fun_prevs["%_Decl_Acum"].mean() if not df_fun_prevs.empty else 15.0

        diff_eval_fun = pct_eval_curr - prom_eval_hist
        diff_nogest_fun = pct_nogest_curr - prom_nogest_hist
        diff_decl_fun = pct_decl_curr - prom_decl_hist

        if len(meses_tendencia) > 1:
          y_prev, m_prev = meses_tendencia[-2]
          nom_prev = nombres_meses.get(m_prev).title()
          df_prev_fun = df_dh_funnel[(df_dh_funnel["Año"] == y_prev) & (df_dh_funnel["Mes"] == m_prev) & (df_dh_funnel["Día_Hábil"] == dh_fun_num)]
          if not df_prev_fun.empty:
            p_eval_prev = df_prev_fun.iloc[0]["%_Eval_Acum"]
            p_decl_prev = df_prev_fun.iloc[0]["%_Decl_Acum"]
            txt_comp_prev_fun = f"vs <b>{nom_prev} ({p_eval_prev:.1f}% Eval / {p_decl_prev:.1f}% Decl)</b>, el mes actual presenta una variación de <b style='color:{'#15803d' if (pct_eval_curr - p_eval_prev) >= 0 else '#b91c1c'}'>{(pct_eval_curr - p_eval_prev):+.1f}%</b> en evaluación acumulada."
          else: txt_comp_prev_fun = "Sin registro directo del mes anterior en este mismo día hábil."
        else: txt_comp_prev_fun = ""

        badge_funnel = (f'<span class="arrow-badge-up" style="background-color:#e0e7ff; color:#3730a3;">📊 Tasa de Evaluación Acumulada: {pct_eval_curr:.1f}%</span>')

        st.markdown(
            f"""
            <div class="diag-box-funnel">
                <div class="diag-header-funnel">📌 Diagnóstico Gerencial de Embudo y Comportamiento de Cartera — CORTE A DH {dh_fun_num}</div>
                <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:12px;">
                    <div>
                        <span style="font-size:13px; color:#4338ca; font-weight:700;">SALUD ACUMULADA DEL EMBUDO:</span>
                        <b style="font-size:18px; color:#1e1b4b; margin-left:8px;">{pct_eval_curr:.1f}% Evaluado</b>
                        <span style="font-size:12px; color:#6366f1;">({eval_acum_val:,} de {le_acum_val:,} LE Acumulados)</span>
                    </div>
                    <div>{badge_funnel}</div>
                </div>
                <div style="border-top: 1px dashed #a5b4fc; padding-top:10px;">
                    <div style="font-size:13px; font-weight:800; color:#1e1b4b; margin-bottom:6px;">Análisis de Indicadores Acumulados y Tendencias:</div>
                    <div class="causal-item">
- <b>Tasa de Evaluación de Leads Acumulada:</b> Al DH {dh_fun_num}, se ha evaluado el <b>{pct_eval_curr:.1f}%</b> de los leads efectivos ({eval_acum_val:,} dictámenes), lo que refleja una variación de <b style="color:{'#15803d' if diff_eval_fun >= 0 else '#b91c1c'};">{diff_eval_fun:+.1f}%</b> frente al promedio histórico del mismo día hábil ({prom_eval_hist:.1f}%). {txt_comp_prev_fun}
                    </div>
                    <div class="causal-item">
- <b>Nivel de Declinación Acumulada:</b> La tasa de declinación acumulada se sitúa en <b>{pct_decl_curr:.1f}%</b>, mostrando una variación de <b style="color:{'#b91c1c' if diff_decl_fun > 0 else '#15803d'};">{diff_decl_fun:+.1f}%</b> respecto a la media de meses anteriores ({prom_decl_hist:.1f}%).
                    </div>
                    <div class="causal-item">
- <b>Proporción Sin Dictaminar (No Gestionados) & Cancelados:</b> Los leads no gestionados representan el <b>{pct_nogest_curr:.1f}%</b> acumulado ({diff_nogest_fun:+.1f}% vs promedio histórico), mientras que los cancelados se mantienen en el <b>{pct_canc_curr:.1f}%</b>.
                    </div>
                    <div style="background-color:#ffffff; padding:12px 14px; border-radius:6px; margin-top:10px; font-size:12px; color:#312e81; border-left:4px solid #4f46e5; box-shadow: 0 1px 2px rgba(0,0,0,0.03);">
                        <div style="font-weight:800; color:#1e1b4b; margin-bottom:4px;">📌 Conclusión Gerencial & Recomendaciones de Calidad:</div>
                        <div>Se observa una tendencia de evaluación acumulada del <b>{pct_eval_curr:.1f}%</b> con una declinación del <b>{pct_decl_curr:.1f}%</b> al DH {dh_fun_num}. Se sugiere revisar el perfilamiento inicial y las variables de prefiltro en la prospección para optimizar la conversión, asegurando que los leads que ingresan al embudo mantengan una alta probabilidad de dictamen favorable.</div>
                    </div>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

  else:
    st.warning("⚠️ No se encontró la hoja de Ventas o le faltan columnas.")
    
# =========================================================================
# 👥 MÓDULO 2: ANÁLISIS OPERATIVO - ASESORES & SUPERVISORES (CON FORMATO CONDICIONAL, HISTÓRICO MULTIMES & DESCARGA EXCEL)
# =========================================================================
elif opcion_hoja == "👥 Operación - Asesores & Supervisores":
  from io import BytesIO
  from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
  from openpyxl.utils import get_column_letter

  def generar_excel_con_estilo(df_export, style_func, format_dict_excel, nombre_hoja="Datos"):
    """Exporta un DataFrame a Excel (.xlsx) conservando colores condicionales, negritas, formatos de celda y ancho ajustado."""
    output = BytesIO()
    styles_df = style_func(df_export)
    nombre_hoja_limpio = str(nombre_hoja)[:31]

    with pd.ExcelWriter(output, engine="openpyxl") as writer:
      df_export.to_excel(writer, index=False, sheet_name=nombre_hoja_limpio)
      ws = writer.sheets[nombre_hoja_limpio]

      thin_side = Side(border_style="thin", color="CBD5E1")
      border_all = Border(left=thin_side, right=thin_side, top=thin_side, bottom=thin_side)

      header_fill = PatternFill(start_color="1E293B", end_color="1E293B", fill_type="solid")
      header_font = Font(color="FFFFFF", bold=True, size=10)
      align_center = Alignment(horizontal="center", vertical="center", wrap_text=True)

      def css_color_to_hex(color_str):
        c = color_str.strip().lower()
        if c.startswith("#"):
          h = c[1:]
          if len(h) == 3:
            h = "".join([ch * 2 for ch in h])
          return h.upper() if len(h) == 6 else None
        m = re.match(r"rgb\(\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)\s*\)", c)
        if m:
          r, g, b = int(m.group(1)), int(m.group(2)), int(m.group(3))
          return f"{r:02X}{g:02X}{b:02X}"
        return None

      # Estilo de encabezados
      ws.row_dimensions[1].height = 28
      for col_idx, col_name in enumerate(df_export.columns, start=1):
        cell = ws.cell(row=1, column=col_idx)
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = align_center
        cell.border = border_all

      # Estilo de celdas de datos con formatos condicionales
      for r_idx in range(len(df_export)):
        excel_row = r_idx + 2
        ws.row_dimensions[excel_row].height = 20
        for c_idx, col_name in enumerate(df_export.columns, start=1):
          cell = ws.cell(row=excel_row, column=c_idx)
          cell.alignment = Alignment(horizontal="center", vertical="center")
          cell.border = border_all

          # Formato numérico de celda
          fmt_str = format_dict_excel.get(col_name)
          if fmt_str and isinstance(cell.value, (int, float, np.number)):
            if fmt_str == "{:,.0f}":
              cell.number_format = "#,##0"
            elif fmt_str == "{:+,.0f}":
              cell.number_format = "+#,##0;-#,##0;0"
            elif fmt_str == "{:,.1f}":
              cell.number_format = "#,##0.0"
            elif fmt_str == "{:.1%}":
              cell.number_format = "0.0%"
            elif fmt_str == "{:+.1%}":
              cell.number_format = "+0.0%;-0.0%;0.0%"
            elif fmt_str == "${:,.0f}":
              cell.number_format = '"$"#,##0'

          # Aplicar CSS equivalente (background-color, color, font-weight)
          css_text = str(styles_df.iloc[r_idx, c_idx - 1])
          bg_hex, fg_hex, is_bold = None, "0F172A", False

          m_bg = re.search(r"background-color\s*:\s*([^;]+)", css_text, flags=re.IGNORECASE)
          if m_bg:
            bg_hex = css_color_to_hex(m_bg.group(1))

          m_fg = re.search(r"(?<![a-zA-Z-])color\s*:\s*([^;]+)", css_text, flags=re.IGNORECASE)
          if m_fg:
            parsed_fg = css_color_to_hex(m_fg.group(1))
            if parsed_fg:
              fg_hex = parsed_fg

          if re.search(r"font-weight\s*:\s*bold", css_text, flags=re.IGNORECASE):
            is_bold = True

          if bg_hex:
            cell.fill = PatternFill(start_color=bg_hex, end_color=bg_hex, fill_type="solid")
          cell.font = Font(color=fg_hex, bold=is_bold, size=10)

      # Ajuste automático de ancho de columnas
      for c_idx, col_name in enumerate(df_export.columns, start=1):
        max_len = len(str(col_name))
        for val in df_export[col_name]:
          if pd.isna(val):
            continue
          if isinstance(val, (int, float, np.number)):
            s_val = f"{val:,.2f}"
          else:
            s_val = str(val)
          if len(s_val) > max_len:
            max_len = len(s_val)
        col_letter = get_column_letter(c_idx)
        ws.column_dimensions[col_letter].width = min(max(max_len + 4, 12), 42)

      ws.freeze_panes = "B2"

    output.seek(0)
    return output.getvalue()

  st.sidebar.header("🔍 Filtros de Fecha General")

  fechas_validas = pd.Series(df_ventas["F_VTA"] if "F_VTA" in df_ventas.columns else []).dropna()
  años_disp = (sorted(pd.to_datetime(fechas_validas).dt.year.unique()) if not fechas_validas.empty else [date.today().year])
  año_sel = st.sidebar.selectbox("Año Operativo", años_disp, index=len(años_disp) - 1, key="op_año_sel")

  meses_disp = (sorted(pd.to_datetime(fechas_validas[pd.to_datetime(fechas_validas).dt.year == año_sel]).dt.month.unique()) if not fechas_validas.empty else [date.today().month])
  nombres_meses = {1: "Enero", 2: "Febrero", 3: "Marzo", 4: "Abril", 5: "Mayo", 6: "Junio", 7: "Julio", 8: "Agosto", 9: "Septiembre", 10: "Octubre", 11: "Noviembre", 12: "Diciembre"}
  mes_formateado = [nombres_meses[m] for m in meses_disp if m in nombres_meses]
  mes_sel_nombre = (st.sidebar.selectbox("Mes Operativo", mes_formateado, index=len(mes_formateado) - 1, key="op_mes_sel") if mes_formateado else "Noviembre")
  mes_sel = list(nombres_meses.keys())[list(nombres_meses.values()).index(mes_sel_nombre)]

  st.title(f"👥 Análisis Operativo por Asesor y Supervisor - {mes_sel_nombre} {año_sel}")

  # -------------------------------------------------------------------------
  # 0. FUNCIONES DE APOYO & FILTRADO DE DISTRIBUCIÓN DINÁMICO POR MES
  # -------------------------------------------------------------------------
  def obtener_distribucion_mes(df_dist, anio, mes):
    """Filtra la hoja de distribución exactamente para el año y mes seleccionados."""
    if df_dist.empty:
      return df_dist
    df_sub = df_dist.copy()
    col_mes = next((c for c in df_sub.columns if str(c).strip().lower() in ["mes", "month", "mes_num", "num_mes", "periodo"]), None)
    col_fecha = next((c for c in df_sub.columns if str(c).strip().lower() in ["fecha", "f_vta", "date", "fecha_dist"]), None)
    
    if col_fecha:
      fechas_dt = pd.to_datetime(df_sub[col_fecha], errors='coerce')
      mask = (fechas_dt.dt.month == mes)
      col_anio = next((c for c in df_sub.columns if str(c).strip().lower() in ["año", "anio", "year"]), None)
      if col_anio:
        mask = mask & (pd.to_numeric(df_sub[col_anio], errors='coerce') == anio)
      elif fechas_dt.dt.year.notna().any():
        mask = mask & (fechas_dt.dt.year == anio)
      if mask.any():
        return df_sub[mask]
        
    if col_mes:
      val_sample = df_sub[col_mes].dropna().iloc[0] if not df_sub[col_mes].dropna().empty else None
      if isinstance(val_sample, (int, float, np.number)) or str(val_sample).isdigit():
        mask = (pd.to_numeric(df_sub[col_mes], errors='coerce') == mes)
      else:
        nombres = {1: "enero", 2: "febrero", 3: "marzo", 4: "abril", 5: "mayo", 6: "junio", 7: "julio", 8: "agosto", 9: "septiembre", 10: "octubre", 11: "noviembre", 12: "diciembre"}
        target_name = nombres.get(mes, "")
        mask = df_sub[col_mes].astype(str).str.strip().str.lower().str.startswith(target_name)
      
      col_anio = next((c for c in df_sub.columns if str(c).strip().lower() in ["año", "anio", "year"]), None)
      if col_anio:
        mask = mask & (pd.to_numeric(df_sub[col_anio], errors='coerce') == anio)
        
      if mask.any():
        return df_sub[mask]
        
    return df_sub

  df_dist_mes = obtener_distribucion_mes(df_distribucion, año_sel, mes_sel)

  def calcular_meta_le_mx(anio, mes, hasta_dia=None):
    festivos_mx = holidays.Mexico(years=anio)
    num_dias = calendar.monthrange(anio, mes)[1]
    max_d = hasta_dia if hasta_dia else num_dias
    
    meta_acum = 0.0
    for d in range(1, max_d + 1):
      f = date(anio, mes, d)
      if f in festivos_mx or f.weekday() == 6:
        continue
      elif f.weekday() == 5:
        meta_acum += 2.05
      else:
        meta_acum += 4.10
    return meta_acum

  hoy = date.today()
  if año_sel == hoy.year and mes_sel == hoy.month:
    dia_corte_ayer = max(1, hoy.day - 1)
  else:
    dia_corte_ayer = calendar.monthrange(año_sel, mes_sel)[1]

  meta_le_ind_ayer = calcular_meta_le_mx(año_sel, mes_sel, dia_corte_ayer)
  meta_le_ind_mes = calcular_meta_le_mx(año_sel, mes_sel)

  tabla_comisiones_cop = {
      0: 0, 11: 103500, 12: 165600, 13: 186300, 14: 207000, 15: 269100,
      16: 331200, 17: 393300, 18: 434700, 19: 455400, 20: 476100, 21: 496800,
      22: 507150, 23: 538200, 24: 610650, 25: 714150, 26: 817650, 27: 921150,
      28: 1024650, 29: 1128150, 30: 1231650, 31: 1335150, 32: 1438650, 33: 1542150,
      34: 1645650, 35: 1749150, 36: 1852650, 37: 1956150, 38: 2059650, 39: 2163150
  }

  def obtener_comision_cop(puntos):
    pts = int(np.floor(puntos))
    if pts < 11: return 0
    if pts >= 39: return tabla_comisiones_cop[39]
    return tabla_comisiones_cop.get(pts, 0)

  # -------------------------------------------------------------------------
  # 1. FILTROS LOCALES DE OPERACIÓN CON SUPERVISORES DEL MES SELECCIONADO
  # -------------------------------------------------------------------------
  st.markdown("##### 🎛️ Filtros de Control Operativo (Local de la Hoja)")
  col_op_f1, col_op_f2 = st.columns(2)

  supervisores_set = set()
  if not df_dist_mes.empty and "Supervisor" in df_dist_mes.columns:
    supervisores_set.update(df_dist_mes["Supervisor"].dropna().unique())
  if "Supervisor" in df_ventas.columns:
    vta_mes_sups = df_ventas[(pd.to_datetime(df_ventas["F_VTA"]).dt.year == año_sel) & (pd.to_datetime(df_ventas["F_VTA"]).dt.month == mes_sel)]["Supervisor"].dropna().unique()
    supervisores_set.update(vta_mes_sups)

  supervisores_disp = ["Todos"] + sorted(list(supervisores_set))

  with col_op_f1:
    sup_sel = st.selectbox("Filtrar por Supervisor:", supervisores_disp, index=0, key="op_sup_filter")

  df_dist_sub = df_dist_mes.copy()
  if sup_sel != "Todos" and not df_dist_sub.empty and "Supervisor" in df_dist_sub.columns:
    df_dist_sub = df_dist_sub[df_dist_sub["Supervisor"] == sup_sel]

  asesores_set = set()
  if not df_dist_sub.empty and "agente" in df_dist_sub.columns:
    asesores_set.update(df_dist_sub["agente"].dropna().unique())
  if "agente" in df_ventas.columns:
    vta_mes_agts = df_ventas[(pd.to_datetime(df_ventas["F_VTA"]).dt.year == año_sel) & (pd.to_datetime(df_ventas["F_VTA"]).dt.month == mes_sel)]["agente"].dropna().unique()
    asesores_set.update(vta_mes_agts)

  asesores_disp = ["Todos"] + sorted(list(asesores_set))

  with col_op_f2:
    asesor_op_sel = st.selectbox("Filtrar por Asesor:", asesores_disp, index=0, key="op_agt_filter")

  # -------------------------------------------------------------------------
  # 2. MAPEO Y FILTRADO DE DATASETS CON LA PLANTILLA DEL MES SELECCIONADO
  # -------------------------------------------------------------------------
  df_vta_op = df_ventas[(pd.to_datetime(df_ventas["F_VTA"]).dt.year == año_sel) & (pd.to_datetime(df_ventas["F_VTA"]).dt.month == mes_sel)].copy()

  if not df_calls.empty:
    col_fcall = "F_CALL" if "F_CALL" in df_calls.columns else next((c for c in df_calls.columns if str(c).upper() in ["FECHA", "DATE"]), None)
    if col_fcall:
      df_calls_op = df_calls[(pd.to_datetime(df_calls[col_fcall]).dt.year == año_sel) & (pd.to_datetime(df_calls[col_fcall]).dt.month == mes_sel)].copy()
    else:
      df_calls_op = df_calls.copy()
  else:
    df_calls_op = pd.DataFrame()

  if not df_dist_mes.empty and "id_per_clean" in df_dist_mes.columns:
    dist_sub_m = df_dist_mes.drop_duplicates(subset=["id_per_clean"]).copy()
    cols_map_m = ["id_per_clean"]
    if "Supervisor" in dist_sub_m.columns: cols_map_m.append("Supervisor")
    if "agente" in dist_sub_m.columns: cols_map_m.append("agente")

    if not df_vta_op.empty and "id_per_clean" in df_vta_op.columns:
      df_vta_op = pd.merge(df_vta_op, dist_sub_m[cols_map_m], on="id_per_clean", how="left", suffixes=("", "_dist_m"))
      if "Supervisor_dist_m" in df_vta_op.columns:
        df_vta_op["Supervisor"] = df_vta_op["Supervisor_dist_m"].fillna(df_vta_op.get("Supervisor", "Sin Supervisor"))
      if "agente_dist_m" in df_vta_op.columns:
        df_vta_op["agente"] = df_vta_op["agente_dist_m"].fillna(df_vta_op.get("agente", "Sin Asesor"))

    if not df_calls_op.empty and "id_per_clean" in df_calls_op.columns:
      df_calls_op = pd.merge(df_calls_op, dist_sub_m[cols_map_m], on="id_per_clean", how="left", suffixes=("", "_dist_m"))
      if "Supervisor_dist_m" in df_calls_op.columns:
        df_calls_op["Supervisor"] = df_calls_op["Supervisor_dist_m"].fillna(df_calls_op.get("Supervisor", "Sin Supervisor"))
      if "agente_dist_m" in df_calls_op.columns:
        df_calls_op["agente"] = df_calls_op["agente_dist_m"].fillna(df_calls_op.get("agente", "Sin Asesor"))

  if sup_sel != "Todos":
    if "Supervisor" in df_vta_op.columns: df_vta_op = df_vta_op[df_vta_op["Supervisor"] == sup_sel]
    if not df_calls_op.empty and "Supervisor" in df_calls_op.columns: df_calls_op = df_calls_op[df_calls_op["Supervisor"] == sup_sel]

  if asesor_op_sel != "Todos":
    if "agente" in df_vta_op.columns: df_vta_op = df_vta_op[df_vta_op["agente"] == asesor_op_sel]
    if not df_calls_op.empty and "agente" in df_calls_op.columns: df_calls_op = df_calls_op[df_calls_op["agente"] == asesor_op_sel]

  if not df_dist_mes.empty:
    df_dist_sup_count = df_dist_mes.copy()
    if sup_sel != "Todos" and "Supervisor" in df_dist_sup_count.columns:
      df_dist_sup_count = df_dist_sup_count[df_dist_sup_count["Supervisor"] == sup_sel]
    
    if col_id_dist and col_id_dist in df_dist_sup_count.columns:
      asesores_dist_count = len(df_dist_sup_count[col_id_dist].dropna().unique())
    elif "agente" in df_dist_sup_count.columns:
      asesores_dist_count = len(df_dist_sup_count["agente"].dropna().astype(str).str.strip().unique())
    else:
      asesores_dist_count = 0
  else:
    asesores_dist_count = 0

  if asesores_dist_count > 0:
    agt_activos_count = float(asesores_dist_count)
  else:
    asesores_activos_set = set()
    if not df_vta_op.empty and "agente" in df_vta_op.columns:
      asesores_activos_set.update(df_vta_op["agente"].dropna().astype(str).str.strip().unique())
    if not df_calls_op.empty and "agente" in df_calls_op.columns:
      asesores_activos_set.update(df_calls_op["agente"].dropna().astype(str).str.strip().unique())
    agt_activos_count = float(len(asesores_activos_set)) if len(asesores_activos_set) > 0 else 1.0

  if asesor_op_sel != "Todos":
    agt_activos_count = 1.0

  # -------------------------------------------------------------------------
  # 3. AGRUPACIÓN COMPLETA POR ASESOR (SUMA COLUMNA PUNTOS DE VENTAS)
  # -------------------------------------------------------------------------
  col_puntos_vta = next((c for c in df_ventas.columns if str(c).strip().upper() in ["PUNTOS", "PUNTO", "PTS", "PUNTOS_VTA", "PUNTO_VTA", "PUNTOS TARJETA"]), None)

  def agrupar_por_asesor_completo(df_sub, df_vta_full, df_calls_sub):
    records = []
    col_agente = "agente" if "agente" in df_sub.columns else ("asesor" if "asesor" in df_sub.columns else df_sub.columns[0])
    inicio_m_func = date(año_sel, mes_sel, 1)

    llamadas_dict = {}
    if not df_calls_sub.empty:
      col_agt_c = "agente" if "agente" in df_calls_sub.columns else next((c for c in df_calls_sub.columns if str(c).strip().lower() in ["asesor", "agente", "nombre"]), df_calls_sub.columns[0])
      col_val_c = "Calls_Val" if "Calls_Val" in df_calls_sub.columns else next((c for c in df_calls_sub.columns if str(c).strip().lower() in ["calls", "llamadas_val", "llamadas", "duracion"]), df_calls_sub.columns[-1])
      for _, r_call in df_calls_sub.iterrows():
        k_agt = str(r_call[col_agt_c]).strip().upper()
        v_c = r_call[col_val_c]
        try:
          val_call_num = float(v_c) if pd.notna(v_c) else 0.0
        except (ValueError, TypeError):
          val_call_num = 0.0
        llamadas_dict[k_agt] = llamadas_dict.get(k_agt, 0.0) + val_call_num

    for agt, grp in df_sub.groupby(col_agente):
      agt_key = str(agt).strip().upper()
      sup_agt = grp["Supervisor"].iloc[0] if "Supervisor" in grp.columns and pd.notna(grp["Supervisor"].iloc[0]) else "Sin Supervisor"
      
      is_le = grp["ESTADO"] == "LEAD EFECTIVO" if "ESTADO" in grp.columns else pd.Series(True, index=grp.index)
      dec = grp["DECISION"].astype(str).str.strip().str.upper() if "DECISION" in grp.columns else pd.Series("", index=grp.index)
      bx_empty_series = grp["BX_EMPTY"] if "BX_EMPTY" in grp.columns else pd.Series(False, index=grp.index)

      is_eval = is_le & dec.isin(["A", "D", "P", "C"])
      is_no_eval = is_le & (dec.isin(["-", "NONE", "NAN", ""]) | bx_empty_series)

      tram = float(len(grp))
      le_v = float(is_le.sum())
      no_cap = float((grp["ESTADO"] == "LEAD NO CAPTURADO").sum()) if "ESTADO" in grp.columns else 0.0
      no_cond = float((grp["ESTADO"] == "LEAD NO CONDICIONES").sum()) if "ESTADO" in grp.columns else 0.0
      otros = float((~grp["ESTADO"].isin(["LEAD EFECTIVO", "LEAD NO CAPTURADO", "LEAD NO CONDICIONES", "", "NAN"])).sum()) if "ESTADO" in grp.columns else 0.0

      meta_le_ind = float(meta_le_ind_mes)
      pct_cump_le = (le_v / meta_le_ind) if meta_le_ind > 0 else 0.0

      if "F_DEC_EFF" in grp.columns and "DECISION" in grp.columns:
        ap_m_mask = is_le & (pd.to_datetime(grp["F_DEC_EFF"]).dt.year == año_sel) & (pd.to_datetime(grp["F_DEC_EFF"]).dt.month == mes_sel) & (dec == "A")
        ap_m = float(ap_m_mask.sum())
      else:
        ap_m_mask = pd.Series(False, index=grp.index)
        ap_m = 0.0

      if not df_vta_full.empty and "agente" in df_vta_full.columns and "F_DEC_EFF" in df_vta_full.columns:
        df_cos_agt = df_vta_full[
            (df_vta_full["agente"].astype(str).str.strip().str.upper() == agt_key) &
            (pd.to_datetime(df_vta_full["F_DEC_EFF"]).dt.year == año_sel) &
            (pd.to_datetime(df_vta_full["F_DEC_EFF"]).dt.month == mes_sel) &
            (pd.to_datetime(df_vta_full["F_VTA"]) < pd.Timestamp(inicio_m_func)) &
            (df_vta_full["DECISION"].astype(str).str.strip().str.upper() == "A")
        ]
        ap_cos = float(len(df_cos_agt))
      else:
        df_cos_agt = pd.DataFrame()
        ap_cos = 0.0

      ap_tot = ap_m + ap_cos

      if col_puntos_vta and col_puntos_vta in grp.columns:
        pts_mes = pd.to_numeric(grp.loc[ap_m_mask, col_puntos_vta], errors="coerce").fillna(1.0).sum()
        pts_cos = (pd.to_numeric(df_cos_agt[col_puntos_vta], errors="coerce").fillna(1.0).sum() if not df_cos_agt.empty and col_puntos_vta in df_cos_agt.columns else 0.0)
        pts_val = float(pts_mes + pts_cos)
      else:
        pts_val = float(ap_tot)

      eval_v = float(is_eval.sum())
      no_eval_v = float(is_no_eval.sum())
      decl_v = float((is_le & (dec == "D")).sum())
      canc_v = float((is_le & (dec == "C")).sum())
      pend_v = float((is_le & (dec == "P")).sum())

      llam_ef = llamadas_dict.get(agt_key, 0.0)
      cr_llam = (tram / llam_ef) if llam_ef > 0 else 0.0

      pct_le = (le_v / tram) if tram > 0 else 0.0
      pct_rem = (otros / tram) if tram > 0 else 0.0

      pct_ap_m = (ap_m / le_v) if le_v > 0 else 0.0
      pct_ap_tot = (ap_tot / le_v) if le_v > 0 else 0.0

      pct_eval = (eval_v / le_v) if le_v > 0 else 0.0
      pct_no_eval = (no_eval_v / le_v) if le_v > 0 else 0.0
      pct_decl = (decl_v / le_v) if le_v > 0 else 0.0
      pct_canc = (canc_v / le_v) if le_v > 0 else 0.0
      pct_pend = (pend_v / le_v) if le_v > 0 else 0.0

      pct_cump_puntos = (pts_val / 11.0) if pts_val > 0 else 0.0
      comision_cop_val = float(obtener_comision_cop(pts_val))

      records.append({
          "Asesor": agt,
          "Supervisor": sup_agt,
          "Llamadas Efectivas": llam_ef,
          "Trámites": tram,
          "Meta LE": meta_le_ind,
          "LE": le_v,
          "% Cump LE": pct_cump_le,
          "CR / Llamadas": cr_llam,
          "Desbordamiento / Llamadas": 0.0,
          "% Desbordamiento": 0.0,
          "No Cap": no_cap,
          "No Cond": no_cond,
          "Otros": otros,
          "% LE": pct_le,
          "% REM/RECH": pct_rem,
          "AP Mes": ap_m,
          "AP Cosecha": ap_cos,
          "Total AP": ap_tot,
          "% AP Mes": pct_ap_m,
          "% AP Total": pct_ap_tot,
          "Eval": eval_v,
          "% Eval": pct_eval,
          "No Evaluado": no_eval_v,
          "% No Evaluado": pct_no_eval,
          "Decl": decl_v,
          "% Decl": pct_decl,
          "Canc": canc_v,
          "% Canc": pct_canc,
          "Pend": pend_v,
          "% Pend": pct_pend,
          "Puntos": pts_val,
          "% Cump Puntos": pct_cump_puntos,
          "Comisión COP": comision_cop_val
      })
    return pd.DataFrame(records)

  if not df_vta_op.empty:
    df_matriz_agt_base = agrupar_por_asesor_completo(df_vta_op, df_ventas, df_calls_op)
  else:
    df_matriz_agt_base = pd.DataFrame()

  # -------------------------------------------------------------------------
  # 4. CÁLCULO DE KPIS GENERALES Y RECUADROS ADICIONALES (3x3 CON UMBRALES 25%/75%)
  # -------------------------------------------------------------------------
  le_op_total = float((df_vta_op["ESTADO"] == "LEAD EFECTIVO").sum()) if ("ESTADO" in df_vta_op.columns and not df_vta_op.empty) else 0.0
  tramites_op_total = float(len(df_vta_op))

  if not df_calls_op.empty and "Calls_Val" in df_calls_op.columns:
    llamadas_op_total = float(pd.to_numeric(df_calls_op["Calls_Val"], errors="coerce").fillna(0).sum())
  else:
    llamadas_op_total = 0.0

  meta_le_equipo_ayer = float(meta_le_ind_ayer) * agt_activos_count
  desviacion_le_equipo = le_op_total - meta_le_equipo_ayer
  pct_cumplimiento_le_equipo = (le_op_total / meta_le_equipo_ayer * 100.0) if meta_le_equipo_ayer > 0 else 0.0

  media_leads_real_asesor = le_op_total / agt_activos_count
  media_leads_esperada_asesor = float(meta_le_ind_ayer)
  desv_media_leads = media_leads_real_asesor - media_leads_esperada_asesor

  media_llamadas_asesor = llamadas_op_total / agt_activos_count

  inicio_m_op = date(año_sel, mes_sel, 1)
  df_ap_m_op = df_vta_op[(pd.to_datetime(df_vta_op["F_DEC_EFF"]).dt.year == año_sel) & (pd.to_datetime(df_vta_op["F_DEC_EFF"]).dt.month == mes_sel) & (df_vta_op["DECISION"] == "A")] if not df_vta_op.empty else pd.DataFrame()
  ap_mes_op = float(len(df_ap_m_op))

  df_ap_cos_op = df_ventas[
      (pd.to_datetime(df_ventas["F_DEC_EFF"]).dt.year == año_sel) &
      (pd.to_datetime(df_ventas["F_DEC_EFF"]).dt.month == mes_sel) &
      (pd.to_datetime(df_ventas["F_VTA"]) < pd.Timestamp(inicio_m_op)) &
      (df_ventas["DECISION"] == "A")
  ] if not df_ventas.empty else pd.DataFrame()
  
  if sup_sel != "Todos" and "Supervisor" in df_ap_cos_op.columns:
    df_ap_cos_op = df_ap_cos_op[df_ap_cos_op["Supervisor"] == sup_sel]
  if asesor_op_sel != "Todos" and "agente" in df_ap_cos_op.columns:
    df_ap_cos_op = df_ap_cos_op[df_ap_cos_op["agente"] == asesor_op_sel]

  ap_cos_op = float(len(df_ap_cos_op))
  ap_totales_op = ap_mes_op + ap_cos_op
  media_ap_asesor = ap_totales_op / agt_activos_count

  if not df_vta_op.empty and "DECISION" in df_vta_op.columns and "ESTADO" in df_vta_op.columns:
    evaluados_op = float(((df_vta_op["ESTADO"] == "LEAD EFECTIVO") & (df_vta_op["DECISION"].astype(str).str.strip().str.upper().isin(["A", "D", "P", "C"]))).sum())
  else:
    evaluados_op = 0.0

  pct_eval_op = (evaluados_op / le_op_total * 100.0) if le_op_total > 0 else 0.0

  puntos_totales_op = df_matriz_agt_base["Puntos"].sum() if not df_matriz_agt_base.empty else ap_totales_op
  media_puntos_asesor = puntos_totales_op / agt_activos_count

  if not df_matriz_agt_base.empty:
    df_agt_only = df_matriz_agt_base[df_matriz_agt_base["Asesor"] != "TOTAL GENERAL"].copy()
    total_asesores_eval = len(df_agt_only)

    cumplen_eval = int((df_agt_only["% Eval"] >= 0.25).sum())
    incumplen_eval = total_asesores_eval - cumplen_eval

    cumplen_no_eval = int((df_agt_only["% No Evaluado"] < 0.75).sum())
    incumplen_no_eval = total_asesores_eval - cumplen_no_eval

    asesores_comisionando_count = int((df_agt_only["Comisión COP"] > 0).sum())
    pct_comisionando = (asesores_comisionando_count / total_asesores_eval * 100.0) if total_asesores_eval > 0 else 0.0
    monto_total_comisiones = df_agt_only["Comisión COP"].sum()

    cr_media_op = (tramites_op_total / llamadas_op_total) if llamadas_op_total > 0 else 0.0
    cumplen_cr = int((df_agt_only["CR / Llamadas"] >= cr_media_op).sum())
    incumplen_cr = total_asesores_eval - cumplen_cr

    cumplen_llamadas = int((df_agt_only["Llamadas Efectivas"] <= media_llamadas_asesor).sum())
    incumplen_llamadas = total_asesores_eval - cumplen_llamadas
  else:
    total_asesores_eval = 0
    cumplen_eval = 0
    incumplen_eval = 0
    cumplen_no_eval = 0
    incumplen_no_eval = 0
    asesores_comisionando_count = 0
    pct_comisionando = 0.0
    monto_total_comisiones = 0.0
    cr_media_op = 0.0
    cumplen_cr = 0
    incumplen_cr = 0
    cumplen_llamadas = 0
    incumplen_llamadas = 0

  # -------------------------------------------------------------------------
  # RECUADROS KPI SUPERIORES (FILA 3x3 COMPLETA REAJUSTADA)
  # -------------------------------------------------------------------------
  col_kpi_r1, col_kpi_r2, col_kpi_r3 = st.columns(3)

  with col_kpi_r1:
    st.markdown(f"""
    <div class="kpi-card">
        <div class="kpi-title">LEADS EFECTIVOS (A AYER - DH {dia_corte_ayer})</div>
        <div class="kpi-value">{int(le_op_total):,}</div>
        <div class="kpi-subtext">Meta Equipo: <b>{meta_le_equipo_ayer:,.1f}</b></div>
        <div class="kpi-subtext">Desviación: <b style="color:{'#15803d' if desviacion_le_equipo >= 0 else '#b91c1c'};">{desviacion_le_equipo:+,.1f} ({pct_cumplimiento_le_equipo:.1f}%)</b></div>
    </div>
    """, unsafe_allow_html=True)

  with col_kpi_r2:
    st.markdown(f"""
    <div class="kpi-card">
        <div class="kpi-title">MEDIA LEADS POR ASESOR</div>
        <div class="kpi-value">{media_leads_real_asesor:,.1f}</div>
        <div class="kpi-subtext">Media Esperada a Ayer: <b>{media_leads_esperada_asesor:,.1f}</b></div>
        <div class="kpi-subtext">Desviación Ind.: <b style="color:{'#15803d' if desv_media_leads >= 0 else '#b91c1c'};">{desv_media_leads:+,.1f}</b></div>
    </div>
    """, unsafe_allow_html=True)

  with col_kpi_r3:
    st.markdown(f"""
    <div class="kpi-card">
        <div class="kpi-title">MEDIA LLAMADAS POR ASESOR</div>
        <div class="kpi-value">{media_llamadas_asesor:,.1f}</div>
        <div class="kpi-subtext">Llamadas Totales (Col E): <b>{int(llamadas_op_total):,}</b> | Asesores Activos: <b>{int(agt_activos_count)}</b></div>
        <div class="kpi-subtext">Cumplen (≤Media): <b style="color:#15803d;">{cumplen_llamadas}</b> | Incumplen (>Media): <b style="color:#b91c1c;">{incumplen_llamadas}</b></div>
    </div>
    """, unsafe_allow_html=True)

  col_kpi_r4, col_kpi_r5, col_kpi_r6 = st.columns(3)

  with col_kpi_r4:
    st.markdown(f"""
    <div class="kpi-card">
        <div class="kpi-title">AP MES / COSECHA / TOTALES</div>
        <div class="kpi-value">{int(ap_totales_op):,} <span style="font-size:14px; color:#64748b;">AP Tot.</span></div>
        <div class="kpi-subtext">AP Mes: <b>{int(ap_mes_op):,}</b> | AP Cosecha: <b>{int(ap_cos_op):,}</b></div>
        <div class="kpi-subtext">Media AP/Asesor: <b style="color:{'#15803d' if media_ap_asesor >= 5.0 else '#d97706'};">{media_ap_asesor:.1f}</b> (Obj: 5.0 AP)</div>
    </div>
    """, unsafe_allow_html=True)

  with col_kpi_r5:
    pct_cump_puntos_op = (media_puntos_asesor / 11.0 * 100.0) if 11.0 > 0 else 0.0
    st.markdown(f"""
    <div class="kpi-card">
        <div class="kpi-title">PUNTOS DE LA OPERACIÓN</div>
        <div class="kpi-value">{media_puntos_asesor:.1f} <span style="font-size:14px; color:#64748b;">Pts/Asesor</span></div>
        <div class="kpi-subtext">Objetivo: <b>11.0 Pts/Asesor</b> ({pct_cump_puntos_op:.1f}%)</div>
        <div class="kpi-subtext">Puntos Totales Operación: <b>{puntos_totales_op:,.1f}</b></div>
    </div>
    """, unsafe_allow_html=True)

  with col_kpi_r6:
    st.markdown(f"""
    <div class="kpi-card">
        <div class="kpi-title">ASESORES COMISIONANDO</div>
        <div class="kpi-value">{asesores_comisionando_count} <span style="font-size:14px; color:#64748b;">Asesores</span></div>
        <div class="kpi-subtext">% Comisionando: <b>{pct_comisionando:.1f}%</b> ({asesores_comisionando_count}/{total_asesores_eval})</div>
        <div class="kpi-subtext">Total Comisiones COP: <b style="color:#15803d;">${monto_total_comisiones:,.0f}</b></div>
    </div>
    """, unsafe_allow_html=True)

  col_kpi_r7, col_kpi_r8, col_kpi_r9 = st.columns(3)

  with col_kpi_r7:
    st.markdown(f"""
    <div class="kpi-card">
        <div class="kpi-title">% EVALUADO OPERACIÓN</div>
        <div class="kpi-value">{pct_eval_op:.1f}%</div>
        <div class="kpi-subtext">Objetivo Operación: <b>≥ 25.0%</b></div>
        <div class="kpi-subtext">Cumplen (≥25%): <b style="color:#15803d;">{cumplen_eval}</b> | Incumplen: <b style="color:#b91c1c;">{incumplen_eval}</b></div>
    </div>
    """, unsafe_allow_html=True)

  with col_kpi_r8:
    pct_no_eval_op = (100.0 - pct_eval_op) if le_op_total > 0 else 0.0
    st.markdown(f"""
    <div class="kpi-card">
        <div class="kpi-title">% NO EVALUADO OPERACIÓN</div>
        <div class="kpi-value">{pct_no_eval_op:.1f}%</div>
        <div class="kpi-subtext">Objetivo Operación: <b>< 75.0%</b></div>
        <div class="kpi-subtext">Cumplen (<75%): <b style="color:#15803d;">{cumplen_no_eval}</b> | Incumplen: <b style="color:#b91c1c;">{incumplen_no_eval}</b></div>
    </div>
    """, unsafe_allow_html=True)

  with col_kpi_r9:
    st.markdown(f"""
    <div class="kpi-card">
        <div class="kpi-title">CONVERSIÓN CR% LLAMADAS</div>
        <div class="kpi-value">{cr_media_op:.1%}</div>
        <div class="kpi-subtext">Media Operación (Trámites/Llamadas)</div>
        <div class="kpi-subtext">En/Sobre Media: <b style="color:#15803d;">{cumplen_cr}</b> | Bajo Media: <b style="color:#b91c1c;">{incumplen_cr}</b></div>
    </div>
    """, unsafe_allow_html=True)

  st.divider()

  # -------------------------------------------------------------------------
  # 5. DOS MATRICES OPERATIVAS COMPARATIVAS INDEPENDIENTES (PRODUCTIVIDAD & CONVERSIÓN)
  # -------------------------------------------------------------------------
  if not df_matriz_agt_base.empty:
    df_matriz_agt = df_matriz_agt_base.copy()

    media_llamadas_op = df_matriz_agt["Llamadas Efectivas"].mean()
    df_matriz_agt["Desbordamiento / Llamadas"] = df_matriz_agt["Llamadas Efectivas"] - media_llamadas_op
    df_matriz_agt["% Desbordamiento"] = np.where(
        df_matriz_agt["Llamadas Efectivas"] > 0,
        df_matriz_agt["Desbordamiento / Llamadas"] / df_matriz_agt["Llamadas Efectivas"],
        0.0
    )

    tot_agt = df_matriz_agt.sum(numeric_only=True).to_dict()
    tot_agt["Asesor"] = "TOTAL GENERAL"
    tot_agt["Supervisor"] = "-"
    tot_agt["CR / Llamadas"] = (tot_agt["Trámites"] / tot_agt["Llamadas Efectivas"]) if tot_agt.get("Llamadas Efectivas", 0) > 0 else 0.0
    tot_agt["% Cump LE"] = (tot_agt["LE"] / tot_agt["Meta LE"]) if tot_agt.get("Meta LE", 0) > 0 else 0.0
    tot_agt["Desbordamiento / Llamadas"] = 0.0
    tot_agt["% Desbordamiento"] = 0.0
    tot_agt["% LE"] = (tot_agt["LE"] / tot_agt["Trámites"]) if tot_agt.get("Trámites", 0) > 0 else 0.0
    tot_agt["% REM/RECH"] = (tot_agt["Otros"] / tot_agt["Trámites"]) if tot_agt.get("Trámites", 0) > 0 else 0.0
    tot_agt["% AP Mes"] = (tot_agt["AP Mes"] / tot_agt["LE"]) if tot_agt.get("LE", 0) > 0 else 0.0
    tot_agt["% AP Total"] = (tot_agt["Total AP"] / tot_agt["LE"]) if tot_agt.get("LE", 0) > 0 else 0.0
    tot_agt["% Eval"] = (tot_agt["Eval"] / tot_agt["LE"]) if tot_agt.get("LE", 0) > 0 else 0.0
    tot_agt["% No Evaluado"] = (tot_agt["No Evaluado"] / tot_agt["LE"]) if tot_agt.get("LE", 0) > 0 else 0.0
    tot_agt["% Decl"] = (tot_agt["Decl"] / tot_agt["LE"]) if tot_agt.get("LE", 0) > 0 else 0.0
    tot_agt["% Canc"] = (tot_agt["Canc"] / tot_agt["LE"]) if tot_agt.get("LE", 0) > 0 else 0.0
    tot_agt["% Pend"] = (tot_agt["Pend"] / tot_agt["LE"]) if tot_agt.get("LE", 0) > 0 else 0.0
    tot_agt["% Cump Puntos"] = (tot_agt["Puntos"] / (11.0 * len(df_matriz_agt))) if len(df_matriz_agt) > 0 else 0.0

    df_matriz_completa = pd.concat([df_matriz_agt, pd.DataFrame([tot_agt])], ignore_index=True)

    cols_tabla_productividad = [
        "Asesor", "Supervisor", "Llamadas Efectivas", "Trámites", "Meta LE", "LE", "% Cump LE",
        "CR / Llamadas", "Desbordamiento / Llamadas", "% Desbordamiento", "No Cap", "No Cond",
        "Otros", "% LE", "% REM/RECH", "AP Mes", "AP Cosecha", "Total AP", "% AP Mes", "% AP Total"
    ]

    cols_tabla_conversion = [
        "Asesor", "Supervisor", "LE", "Eval", "% Eval", "No Evaluado", "% No Evaluado",
        "Decl", "% Decl", "Canc", "% Canc", "Pend", "% Pend", "AP Mes", "AP Cosecha",
        "Total AP", "% AP Mes", "% AP Total", "Puntos", "% Cump Puntos", "Comisión COP"
    ]

    df_productividad = df_matriz_completa[cols_tabla_productividad].copy()
    df_conversion = df_matriz_completa[cols_tabla_conversion].copy()

    format_prod_dict = {
        "Llamadas Efectivas": "{:,.0f}", "Trámites": "{:,.0f}", "Meta LE": "{:,.1f}", "LE": "{:,.0f}",
        "% Cump LE": "{:.1%}", "CR / Llamadas": "{:.1%}", "Desbordamiento / Llamadas": "{:+,.0f}",
        "% Desbordamiento": "{:+.1%}", "No Cap": "{:,.0f}", "No Cond": "{:,.0f}", "Otros": "{:,.0f}",
        "% LE": "{:.1%}", "% REM/RECH": "{:.1%}", "AP Mes": "{:,.0f}", "AP Cosecha": "{:,.0f}",
        "Total AP": "{:,.0f}", "% AP Mes": "{:.1%}", "% AP Total": "{:.1%}"
    }

    format_conv_dict = {
        "LE": "{:,.0f}", "Eval": "{:,.0f}", "% Eval": "{:.1%}", "No Evaluado": "{:,.0f}",
        "% No Evaluado": "{:.1%}", "Decl": "{:,.0f}", "% Decl": "{:.1%}", "Canc": "{:,.0f}",
        "% Canc": "{:.1%}", "Pend": "{:,.0f}", "% Pend": "{:.1%}", "AP Mes": "{:,.0f}",
        "AP Cosecha": "{:,.0f}", "Total AP": "{:,.0f}", "% AP Mes": "{:.1%}", "% AP Total": "{:.1%}",
        "Puntos": "{:,.1f}", "% Cump Puntos": "{:.1%}", "Comisión COP": "${:,.0f}"
    }

    rgb_green = (162, 217, 163)
    rgb_orange = (254, 210, 120)
    rgb_red = (248, 140, 140)
    rgb_white = (255, 255, 255)

    def aplicar_condicionales_t1(df_input):
      styles = pd.DataFrame("", index=df_input.index, columns=df_input.columns)
      df_no_tot = df_input[df_input["Asesor"] != "TOTAL GENERAL"]
      
      media_llamadas = df_no_tot["Llamadas Efectivas"].mean() if not df_no_tot.empty else 0.0
      max_dist_llam = max(
          (df_no_tot["Llamadas Efectivas"].max() - 1.1 * media_llamadas) if not df_no_tot.empty else 1.0,
          (0.9 * media_llamadas - df_no_tot["Llamadas Efectivas"].min()) if not df_no_tot.empty else 1.0,
          1.0
      )
      
      min_max = {}
      for col in ["% Cump LE", "CR / Llamadas", "% LE", "% AP Mes", "% AP Total"]:
        if col in df_no_tot.columns:
          s = pd.to_numeric(df_no_tot[col], errors="coerce").dropna()
          min_max[col] = (s.min() if not s.empty else 0.0, s.max() if not s.empty else 1.0)
        else:
          min_max[col] = (0.0, 1.0)

      for idx, row in df_input.iterrows():
        is_total = (row["Asesor"] == "TOTAL GENERAL")
        if is_total:
          styles.loc[idx, :] = "font-weight: bold; background-color: #f0f2f6; text-align: center !important;"
          continue
            
        for col in df_input.columns:
          cell_style = "text-align: center !important;"
          val = row[col]
          
          if isinstance(val, (int, float, np.number)) and not pd.isna(val):
            if col == "Llamadas Efectivas":
              lb, ub = 0.9 * media_llamadas, 1.1 * media_llamadas
              if lb <= val <= ub:
                bg = "background-color: #dcfce7; color: #15803d; font-weight: bold;"
              else:
                dist = val - ub if val > ub else lb - val
                norm = min(1.0, max(0.0, dist / max_dist_llam))
                r = int(254 + norm * (239 - 254))
                g = int(226 + norm * (68 - 226))
                b = int(226 + norm * (68 - 226))
                bg = f"background-color: rgb({r}, {g}, {b}); color: #7f1d1d; font-weight: bold;"
              cell_style += " " + bg
                    
            elif col in ["% Cump LE", "CR / Llamadas", "% LE"]:
              vmin, vmax = min_max[col]
              bg = interpolate_color_3pt(val, vmin, vmax, rgb_red, rgb_orange, rgb_green)
              if bg: cell_style += " " + bg

            elif col in ["Desbordamiento / Llamadas", "% Desbordamiento"]:
              if val > 0: bg = "background-color: #dcfce7; color: #15803d; font-weight: bold;"
              elif val < 0: bg = "background-color: #fee2e2; color: #b91c1c; font-weight: bold;"
              else: bg = ""
              if bg: cell_style += " " + bg
                    
            elif col == "Total AP":
              if val <= 1:
                bg = "background-color: #fee2e2; color: #991b1b; font-weight: bold;"
              elif val <= 3:
                bg = "background-color: #ffedd5; color: #9a3412; font-weight: bold;"
              elif val == 4:
                bg = "background-color: #d1fae5; color: #065f46; font-weight: bold;"
              else:
                bg = "background-color: #a7f3d0; color: #047857; font-weight: bold;"
              cell_style += " " + bg

            elif col in ["% AP Mes", "% AP Total"]:
              vmin, vmax = min_max[col]
              bg = interpolate_color_2pt(val, vmin, vmax, rgb_white, rgb_green)
              if bg: cell_style += " " + bg

          styles.loc[idx, col] = cell_style

      return styles

    def aplicar_condicionales_t2(df_input):
      styles = pd.DataFrame("", index=df_input.index, columns=df_input.columns)
      df_no_tot = df_input[df_input["Asesor"] != "TOTAL GENERAL"]
      
      min_max = {}
      for col in ["% Eval", "% AP Mes", "% AP Total", "Comisión COP"]:
        if col in df_no_tot.columns:
          s = pd.to_numeric(df_no_tot[col], errors="coerce").dropna()
          min_max[col] = (s.min() if not s.empty else 0.0, s.max() if not s.empty else 1.0)
        else:
          min_max[col] = (0.0, 1.0)

      for idx, row in df_input.iterrows():
        is_total = (row["Asesor"] == "TOTAL GENERAL")
        if is_total:
          styles.loc[idx, :] = "font-weight: bold; background-color: #f0f2f6; text-align: center !important;"
          continue
            
        for col in df_input.columns:
          cell_style = "text-align: center !important;"
          val = row[col]
          
          if isinstance(val, (int, float, np.number)) and not pd.isna(val):
            if col == "% Eval":
              vmin, vmax = min_max[col]
              bg = interpolate_color_3pt(val, vmin, vmax, rgb_red, rgb_orange, rgb_green)
              if bg: cell_style += " " + bg
                    
            elif col == "% No Evaluado":
              if val > 0.75:
                norm = min(1.0, (val - 0.75) / 0.25)
                r = int(254 + norm * (239 - 254))
                g = int(226 + norm * (68 - 226))
                b = int(226 + norm * (68 - 226))
                bg = f"background-color: rgb({r}, {g}, {b}); color: #7f1d1d; font-weight: bold;"
                cell_style += " " + bg
                        
            elif col == "Total AP":
              if val <= 1:
                bg = "background-color: #fee2e2; color: #991b1b; font-weight: bold;"
              elif val <= 3:
                bg = "background-color: #ffedd5; color: #9a3412; font-weight: bold;"
              elif val == 4:
                bg = "background-color: #d1fae5; color: #065f46; font-weight: bold;"
              else:
                bg = "background-color: #a7f3d0; color: #047857; font-weight: bold;"
              cell_style += " " + bg

            elif col in ["% AP Mes", "% AP Total"]:
              vmin, vmax = min_max[col]
              bg = interpolate_color_2pt(val, vmin, vmax, rgb_white, rgb_green)
              if bg: cell_style += " " + bg

            elif col == "Comisión COP":
              if val > 0:
                vmin, vmax = min_max[col]
                vmax_pos = max(vmax, 1.0)
                norm = min(1.0, max(0.0, val / vmax_pos))
                r = int(220 + norm * (34 - 220))
                g = int(252 + norm * (197 - 252))
                b = int(231 + norm * (94 - 231))
                color_txt = "#ffffff" if norm > 0.6 else "#065f46"
                bg = f"background-color: rgb({r}, {g}, {b}); color: {color_txt}; font-weight: bold;"
                cell_style += " " + bg

          styles.loc[idx, col] = cell_style

      return styles

    # TABLA 1: MATRIZ DE PRODUCTIVIDAD OPERATIVA
    col_t1_hdr, col_t1_btn = st.columns([3.5, 1])
    with col_t1_hdr:
      st.subheader("📊 Matriz de Productividad Operativa por Asesor")
    with col_t1_btn:
      st.download_button(
          label="📥 Descargar Excel",
          data=generar_excel_con_estilo(df_productividad, aplicar_condicionales_t1, format_prod_dict, "Productividad Operativa"),
          file_name=f"Matriz_Productividad_{mes_sel_nombre}_{año_sel}.xlsx",
          mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
          key="dl_m2_prod",
          use_container_width=True,
      )

    styler_prod = (
        df_productividad.style.format(format_prod_dict)
        .set_properties(**{"text-align": "center !important", "font-size": "12px", "padding": "5px 3px"})
        .apply(aplicar_condicionales_t1, axis=None)
    )
    st.dataframe(styler_prod, use_container_width=True, height=520, hide_index=True)

    st.divider()

    # TABLA 2: MATRIZ DE CONVERSIÓN Y EFECTIVIDAD
    col_t2_hdr, col_t2_btn = st.columns([3.5, 1])
    with col_t2_hdr:
      st.subheader("🎯 Matriz de Conversión y Efectividad por Asesor")
    with col_t2_btn:
      st.download_button(
          label="📥 Descargar Excel",
          data=generar_excel_con_estilo(df_conversion, aplicar_condicionales_t2, format_conv_dict, "Conversion y Efectividad"),
          file_name=f"Matriz_Conversion_{mes_sel_nombre}_{año_sel}.xlsx",
          mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
          key="dl_m2_conv",
          use_container_width=True,
      )

    styler_conv = (
        df_conversion.style.format(format_conv_dict)
        .set_properties(**{"text-align": "center !important", "font-size": "12px", "padding": "5px 3px"})
        .apply(aplicar_condicionales_t2, axis=None)
    )
    st.dataframe(styler_conv, use_container_width=True, height=520, hide_index=True)

    # -------------------------------------------------------------------------
    # 6. HISTÓRICO CONSOLIDADO MULTIMES POR ASESOR
    # -------------------------------------------------------------------------
    st.divider()
    st.subheader("📜 Histórico Consolidado por Asesor (Evolución Mes a Mes)")
    st.caption("Consulta la evolución mensual histórica de indicadores para un asesor específico a lo largo de todos los meses registrados.")

    todos_asesores_hist = sorted(df_ventas["agente"].dropna().astype(str).str.strip().unique().tolist()) if ("agente" in df_ventas.columns and not df_ventas.empty) else []
    
    if todos_asesores_hist:
      idx_default = 0
      if asesor_op_sel != "Todos" and asesor_op_sel in todos_asesores_hist:
        idx_default = todos_asesores_hist.index(asesor_op_sel)
      
      asesor_hist_sel = st.selectbox(
          "Seleccione Asesor para ver su Evolución Histórica:",
          options=todos_asesores_hist,
          index=idx_default,
          key="op_asesor_historico_select"
      )

      def agrupar_historico_asesor(asesor_nom, df_vta, df_calls_full, df_dist_full):
        if df_vta.empty or not asesor_nom:
          return pd.DataFrame(), pd.DataFrame()
        
        sub_vta = df_vta[df_vta["agente"].astype(str).str.strip().str.upper() == str(asesor_nom).strip().upper()].copy()
        if sub_vta.empty:
          return pd.DataFrame(), pd.DataFrame()
          
        sub_vta["Año"] = pd.to_datetime(sub_vta["F_VTA"]).dt.year
        sub_vta["Mes_Num"] = pd.to_datetime(sub_vta["F_VTA"]).dt.month
        
        periodos = sub_vta[["Año", "Mes_Num"]].drop_duplicates().sort_values(by=["Año", "Mes_Num"])

        # Identificadores (IDs) del asesor para cruzado exacto de llamadas y supervisor
        agent_ids = set()
        if "id_per_clean" in sub_vta.columns:
          agent_ids.update(sub_vta["id_per_clean"].dropna().unique())
        if not df_dist_full.empty:
          col_agt_d = next((c for c in df_dist_full.columns if str(c).strip().lower() in ["agente", "asesor", "nombre"]), None)
          col_id_d = "id_per_clean" if "id_per_clean" in df_dist_full.columns else next((c for c in df_dist_full.columns if str(c).strip().lower() in ["id_per", "id_user", "id"]), None)
          if col_agt_d and col_id_d:
            sub_d_ids = df_dist_full[df_dist_full[col_agt_d].astype(str).str.strip().str.upper() == str(asesor_nom).strip().upper()]
            agent_ids.update(pd.to_numeric(sub_d_ids[col_id_d], errors="coerce").dropna().unique())
        
        recs_prod = []
        recs_conv = []
        
        for _, p in periodos.iterrows():
          y, m = int(p["Año"]), int(p["Mes_Num"])
          mes_nom = f"{nombres_meses.get(m, str(m))} {y}"
          
          vta_m = sub_vta[(sub_vta["Año"] == y) & (sub_vta["Mes_Num"] == m)]
          
          # Búsqueda dinámica del Supervisor por mes
          sup_agt = "-"
          if "Supervisor" in vta_m.columns:
            valid_sups = [str(s).strip() for s in vta_m["Supervisor"].dropna() if str(s).strip() and str(s).strip().upper() not in ["-", "NAN", "NONE", "SIN SUPERVISOR"]]
            if valid_sups:
              sup_agt = valid_sups[0]
              
          if sup_agt == "-" and not df_dist_full.empty:
            dist_m = obtener_distribucion_mes(df_dist_full, y, m)
            if not dist_m.empty:
              col_sup_d = next((c for c in dist_m.columns if str(c).strip().lower() in ["supervisor", "supervisores"]), None)
              col_agt_d = next((c for c in dist_m.columns if str(c).strip().lower() in ["agente", "asesor", "nombre"]), None)
              col_id_d = "id_per_clean" if "id_per_clean" in dist_m.columns else next((c for c in dist_m.columns if str(c).strip().lower() in ["id_per", "id_user", "id"]), None)
              
              mask_d = pd.Series(False, index=dist_m.index)
              if col_agt_d:
                mask_d = mask_d | (dist_m[col_agt_d].astype(str).str.strip().str.upper() == str(asesor_nom).strip().upper())
              if col_id_d and agent_ids:
                mask_d = mask_d | (pd.to_numeric(dist_m[col_id_d], errors="coerce").isin(agent_ids))
                
              sub_d = dist_m[mask_d]
              if not sub_d.empty and col_sup_d:
                valid = [str(s).strip() for s in sub_d[col_sup_d].dropna() if str(s).strip() and str(s).strip().upper() not in ["-", "NAN", "NONE", "SIN SUPERVISOR"]]
                if valid:
                  sup_agt = valid[0]
                  
          if sup_agt == "-" and not df_dist_full.empty:
            col_sup_d = next((c for c in df_dist_full.columns if str(c).strip().lower() in ["supervisor", "supervisores"]), None)
            col_agt_d = next((c for c in df_dist_full.columns if str(c).strip().lower() in ["agente", "asesor", "nombre"]), None)
            col_id_d = "id_per_clean" if "id_per_clean" in df_dist_full.columns else next((c for c in df_dist_full.columns if str(c).strip().lower() in ["id_per", "id_user", "id"]), None)
            
            mask_d = pd.Series(False, index=df_dist_full.index)
            if col_agt_d:
              mask_d = mask_d | (df_dist_full[col_agt_d].astype(str).str.strip().str.upper() == str(asesor_nom).strip().upper())
            if col_id_d and agent_ids:
              mask_d = mask_d | (pd.to_numeric(df_dist_full[col_id_d], errors="coerce").isin(agent_ids))
              
            sub_d = df_dist_full[mask_d]
            if not sub_d.empty and col_sup_d:
              valid = [str(s).strip() for s in sub_d[col_sup_d].dropna() if str(s).strip() and str(s).strip().upper() not in ["-", "NAN", "NONE", "SIN SUPERVISOR"]]
              if valid:
                sup_agt = valid[0]

          # Búsqueda dinámica de Llamadas Efectivas por mes y año
          calls_m = 0.0
          if not df_calls_full.empty:
            col_f_c = "F_CALL" if "F_CALL" in df_calls_full.columns else next((c for c in df_calls_full.columns if str(c).strip().lower() in ["fecha", "f_call", "date"]), None)
            col_val_c = "Calls_Val" if "Calls_Val" in df_calls_full.columns else next((c for c in df_calls_full.columns if str(c).strip().lower() in ["calls", "llamadas_val", "llamadas"]), df_calls_full.columns[-1])
            
            if col_f_c:
              dates_dt = pd.to_datetime(df_calls_full[col_f_c], errors="coerce")
              mask_date = (dates_dt.dt.year == y) & (dates_dt.dt.month == m)
              
              mask_id = pd.Series(False, index=df_calls_full.index)
              if agent_ids and "id_per_clean" in df_calls_full.columns:
                mask_id = df_calls_full["id_per_clean"].isin(agent_ids)
              elif agent_ids:
                col_id_c = next((c for c in df_calls_full.columns if str(c).strip().lower() in ["id_user", "id_per", "id"]), None)
                if col_id_c:
                  mask_id = pd.to_numeric(df_calls_full[col_id_c], errors="coerce").isin(agent_ids)
                  
              mask_name = pd.Series(False, index=df_calls_full.index)
              col_agt_c = next((c for c in df_calls_full.columns if str(c).strip().lower() in ["agente", "asesor", "nombre"]), None)
              if col_agt_c:
                mask_name = df_calls_full[col_agt_c].astype(str).str.strip().str.upper() == str(asesor_nom).strip().upper()
                
              sub_c = df_calls_full[mask_date & (mask_id | mask_name)]
              if not sub_c.empty:
                calls_m = float(pd.to_numeric(sub_c[col_val_c], errors="coerce").fillna(0).sum())

          is_le = vta_m["ESTADO"] == "LEAD EFECTIVO" if "ESTADO" in vta_m.columns else pd.Series(True, index=vta_m.index)
          dec = vta_m["DECISION"].astype(str).str.strip().str.upper() if "DECISION" in vta_m.columns else pd.Series("", index=vta_m.index)
          bx_empty_series = vta_m["BX_EMPTY"] if "BX_EMPTY" in vta_m.columns else pd.Series(False, index=vta_m.index)

          is_eval = is_le & dec.isin(["A", "D", "P", "C"])
          is_no_eval = is_le & (dec.isin(["-", "NONE", "NAN", ""]) | bx_empty_series)

          tram = float(len(vta_m))
          le_v = float(is_le.sum())
          no_cap = float((vta_m["ESTADO"] == "LEAD NO CAPTURADO").sum()) if "ESTADO" in vta_m.columns else 0.0
          no_cond = float((vta_m["ESTADO"] == "LEAD NO CONDICIONES").sum()) if "ESTADO" in vta_m.columns else 0.0
          otros = float((~vta_m["ESTADO"].isin(["LEAD EFECTIVO", "LEAD NO CAPTURADO", "LEAD NO CONDICIONES", "", "NAN"])).sum()) if "ESTADO" in vta_m.columns else 0.0

          meta_le_ind = calcular_meta_le_mx(y, m)
          pct_cump_le = (le_v / meta_le_ind) if meta_le_ind > 0 else 0.0

          inicio_m_func = date(y, m, 1)
          ap_m_mask = is_le & (pd.to_datetime(vta_m["F_DEC_EFF"]).dt.year == y) & (pd.to_datetime(vta_m["F_DEC_EFF"]).dt.month == m) & (dec == "A")
          ap_m = float(ap_m_mask.sum())

          df_cos_agt = df_ventas[
              (df_ventas["agente"].astype(str).str.strip().str.upper() == str(asesor_nom).strip().upper()) &
              (pd.to_datetime(df_ventas["F_DEC_EFF"]).dt.year == y) &
              (pd.to_datetime(df_ventas["F_DEC_EFF"]).dt.month == m) &
              (pd.to_datetime(df_ventas["F_VTA"]) < pd.Timestamp(inicio_m_func)) &
              (df_ventas["DECISION"].astype(str).str.strip().str.upper() == "A")
          ]
          ap_cos = float(len(df_cos_agt))
          ap_tot = ap_m + ap_cos

          if col_puntos_vta and col_puntos_vta in vta_m.columns:
            pts_mes = pd.to_numeric(vta_m.loc[ap_m_mask, col_puntos_vta], errors="coerce").fillna(1.0).sum()
            pts_cos = (pd.to_numeric(df_cos_agt[col_puntos_vta], errors="coerce").fillna(1.0).sum() if not df_cos_agt.empty and col_puntos_vta in df_cos_agt.columns else 0.0)
            pts_val = float(pts_mes + pts_cos)
          else:
            pts_val = float(ap_tot)

          eval_v = float(is_eval.sum())
          no_eval_v = float(is_no_eval.sum())
          decl_v = float((is_le & (dec == "D")).sum())
          canc_v = float((is_le & (dec == "C")).sum())
          pend_v = float((is_le & (dec == "P")).sum())

          cr_llam = (tram / calls_m) if calls_m > 0 else 0.0
          pct_le = (le_v / tram) if tram > 0 else 0.0
          pct_rem = (otros / tram) if tram > 0 else 0.0

          pct_ap_m = (ap_m / le_v) if le_v > 0 else 0.0
          pct_ap_tot = (ap_tot / le_v) if le_v > 0 else 0.0

          pct_eval = (eval_v / le_v) if le_v > 0 else 0.0
          pct_no_eval = (no_eval_v / le_v) if le_v > 0 else 0.0
          pct_decl = (decl_v / le_v) if le_v > 0 else 0.0
          pct_canc = (canc_v / le_v) if le_v > 0 else 0.0
          pct_pend = (pend_v / le_v) if le_v > 0 else 0.0

          pct_cump_puntos = (pts_val / 11.0) if pts_val > 0 else 0.0
          comision_cop_val = float(obtener_comision_cop(pts_val))

          recs_prod.append({
              "Asesor": mes_nom,
              "Supervisor": sup_agt,
              "Llamadas Efectivas": calls_m,
              "Trámites": tram,
              "Meta LE": meta_le_ind,
              "LE": le_v,
              "% Cump LE": pct_cump_le,
              "CR / Llamadas": cr_llam,
              "Desbordamiento / Llamadas": 0.0,
              "% Desbordamiento": 0.0,
              "No Cap": no_cap,
              "No Cond": no_cond,
              "Otros": otros,
              "% LE": pct_le,
              "% REM/RECH": pct_rem,
              "AP Mes": ap_m,
              "AP Cosecha": ap_cos,
              "Total AP": ap_tot,
              "% AP Mes": pct_ap_m,
              "% AP Total": pct_ap_tot
          })

          recs_conv.append({
              "Asesor": mes_nom,
              "Supervisor": sup_agt,
              "LE": le_v,
              "Eval": eval_v,
              "% Eval": pct_eval,
              "No Evaluado": no_eval_v,
              "% No Evaluado": pct_no_eval,
              "Decl": decl_v,
              "% Decl": pct_decl,
              "Canc": canc_v,
              "% Canc": pct_canc,
              "Pend": pend_v,
              "% Pend": pct_pend,
              "AP Mes": ap_m,
              "AP Cosecha": ap_cos,
              "Total AP": ap_tot,
              "% AP Mes": pct_ap_m,
              "% AP Total": pct_ap_tot,
              "Puntos": pts_val,
              "% Cump Puntos": pct_cump_puntos,
              "Comisión COP": comision_cop_val
          })

        return pd.DataFrame(recs_prod), pd.DataFrame(recs_conv)

      df_hist_prod, df_hist_conv = agrupar_historico_asesor(asesor_hist_sel, df_ventas, df_calls, df_distribucion)

      if not df_hist_prod.empty:
        tot_h_p = df_hist_prod.sum(numeric_only=True).to_dict()
        tot_h_p["Asesor"] = "TOTAL GENERAL"
        tot_h_p["Supervisor"] = "-"
        tot_h_p["CR / Llamadas"] = (tot_h_p["Trámites"] / tot_h_p["Llamadas Efectivas"]) if tot_h_p.get("Llamadas Efectivas", 0) > 0 else 0.0
        tot_h_p["% Cump LE"] = (tot_h_p["LE"] / tot_h_p["Meta LE"]) if tot_h_p.get("Meta LE", 0) > 0 else 0.0
        tot_h_p["Desbordamiento / Llamadas"] = 0.0
        tot_h_p["% Desbordamiento"] = 0.0
        tot_h_p["% LE"] = (tot_h_p["LE"] / tot_h_p["Trámites"]) if tot_h_p.get("Trámites", 0) > 0 else 0.0
        tot_h_p["% REM/RECH"] = (tot_h_p["Otros"] / tot_h_p["Trámites"]) if tot_h_p.get("Trámites", 0) > 0 else 0.0
        tot_h_p["% AP Mes"] = (tot_h_p["AP Mes"] / tot_h_p["LE"]) if tot_h_p.get("LE", 0) > 0 else 0.0
        tot_h_p["% AP Total"] = (tot_h_p["Total AP"] / tot_h_p["LE"]) if tot_h_p.get("LE", 0) > 0 else 0.0
        
        df_hist_prod_tot = pd.concat([df_hist_prod, pd.DataFrame([tot_h_p])], ignore_index=True)

        tot_h_c = df_hist_conv.sum(numeric_only=True).to_dict()
        tot_h_c["Asesor"] = "TOTAL GENERAL"
        tot_h_c["Supervisor"] = "-"
        tot_h_c["% Eval"] = (tot_h_c["Eval"] / tot_h_c["LE"]) if tot_h_c.get("LE", 0) > 0 else 0.0
        tot_h_c["% No Evaluado"] = (tot_h_c["No Evaluado"] / tot_h_c["LE"]) if tot_h_c.get("LE", 0) > 0 else 0.0
        tot_h_c["% Decl"] = (tot_h_c["Decl"] / tot_h_c["LE"]) if tot_h_c.get("LE", 0) > 0 else 0.0
        tot_h_c["% Canc"] = (tot_h_c["Canc"] / tot_h_c["LE"]) if tot_h_c.get("LE", 0) > 0 else 0.0
        tot_h_c["% Pend"] = (tot_h_c["Pend"] / tot_h_c["LE"]) if tot_h_c.get("LE", 0) > 0 else 0.0
        tot_h_c["% AP Mes"] = (tot_h_c["AP Mes"] / tot_h_c["LE"]) if tot_h_c.get("LE", 0) > 0 else 0.0
        tot_h_c["% AP Total"] = (tot_h_c["Total AP"] / tot_h_c["LE"]) if tot_h_c.get("LE", 0) > 0 else 0.0
        tot_h_c["% Cump Puntos"] = (tot_h_c["Puntos"] / (11.0 * len(df_hist_conv))) if len(df_hist_conv) > 0 else 0.0

        df_hist_conv_tot = pd.concat([df_hist_conv, pd.DataFrame([tot_h_c])], ignore_index=True)

        col_hp_hdr, col_hp_btn = st.columns([3.5, 1])
        with col_hp_hdr:
          st.markdown(f"##### 📊 Histórico de Productividad Operativa — **{asesor_hist_sel}**")
        with col_hp_btn:
          st.download_button(
              label="📥 Descargar Excel",
              data=generar_excel_con_estilo(df_hist_prod_tot, aplicar_condicionales_t1, format_prod_dict, "Hist Productividad"),
              file_name=f"Historico_Productividad_{re.sub(r'[^A-Za-z0-9_-]', '_', str(asesor_hist_sel))}.xlsx",
              mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
              key="dl_m2_hist_prod",
              use_container_width=True,
          )

        styler_hist_p = (
            df_hist_prod_tot.style.format(format_prod_dict)
            .set_properties(**{"text-align": "center !important", "font-size": "12px", "padding": "5px 3px"})
            .apply(aplicar_condicionales_t1, axis=None)
        )
        st.dataframe(styler_hist_p, use_container_width=True, hide_index=True)

        col_hc_hdr, col_hc_btn = st.columns([3.5, 1])
        with col_hc_hdr:
          st.markdown(f"##### 🎯 Histórico de Conversión y Efectividad — **{asesor_hist_sel}**")
        with col_hc_btn:
          st.download_button(
              label="📥 Descargar Excel",
              data=generar_excel_con_estilo(df_hist_conv_tot, aplicar_condicionales_t2, format_conv_dict, "Hist Conversion"),
              file_name=f"Historico_Conversion_{re.sub(r'[^A-Za-z0-9_-]', '_', str(asesor_hist_sel))}.xlsx",
              mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
              key="dl_m2_hist_conv",
              use_container_width=True,
          )

        styler_hist_c = (
            df_hist_conv_tot.style.format(format_conv_dict)
            .set_properties(**{"text-align": "center !important", "font-size": "12px", "padding": "5px 3px"})
            .apply(aplicar_condicionales_t2, axis=None)
        )
        st.dataframe(styler_hist_c, use_container_width=True, hide_index=True)
      else:
        st.warning(f"⚠️ No se registraron datos históricos para el asesor **{asesor_hist_sel}**.")

  else:
    st.info("ℹ️ No se encontraron registros de ventas para el filtro operativo seleccionado.")
# =========================================================================
# =========================================================================
# 🗓️ MÓDULO 3: PRODUCTIVIDAD DIARIA (ASESORES, SUPERVISORES & VALIDADORES)
# =========================================================================
elif opcion_hoja == "🗓️ Módulo 3: Productividad Diaria":
    st.header("🗓️ Módulo 3: Productividad Diaria")
    st.caption("Consolidado diario de productividad del asesor, resumen por supervisor y resumen por validador.")

    # 1. Filtros de Fecha General (Barra Lateral + Filtros del Módulo)
    st.sidebar.header("🔍 Filtros de Fecha Módulo 3")

    fechas_validas_vta = pd.Series(df_ventas["F_VTA"] if ("df_ventas" in locals() and not df_ventas.empty and "F_VTA" in df_ventas.columns) else []).dropna()
    
    col_malla_f_gen = df_malla.columns[13] if ("df_malla" in locals() and not df_malla.empty and len(df_malla.columns) > 13) else (df_malla.columns[0] if "df_malla" in locals() and not df_malla.empty else "Fecha")
    
    if "df_malla" in locals() and not df_malla.empty:
        fechas_validas_malla = pd.Series(df_malla[col_malla_f_gen]).dropna()
    else:
        fechas_validas_malla = pd.Series([], dtype=object)

    all_fechas = pd.concat([fechas_validas_vta, fechas_validas_malla]).dropna()
    
    años_disp = sorted(pd.to_datetime(all_fechas, errors="coerce").dt.year.dropna().unique().astype(int)) if not all_fechas.empty else [date.today().year]
    año_sel = st.sidebar.selectbox("Año Operativo", años_disp, index=len(años_disp) - 1, key="m3_año_sel")

    fechas_año = all_fechas[pd.to_datetime(all_fechas, errors="coerce").dt.year == año_sel]
    meses_disp = sorted(pd.to_datetime(fechas_año, errors="coerce").dt.month.dropna().unique().astype(int)) if not fechas_año.empty else [date.today().month]
    
    nombres_meses = {1: "Enero", 2: "Febrero", 3: "Marzo", 4: "Abril", 5: "Mayo", 6: "Junio", 7: "Julio", 8: "Agosto", 9: "Septiembre", 10: "Octubre", 11: "Noviembre", 12: "Diciembre"}
    inv_nombres_meses = {v: k for k, v in nombres_meses.items()}
    
    mes_formateado = [nombres_meses[m] for m in meses_disp if m in nombres_meses]
    mes_sel_nombre = st.sidebar.selectbox("Mes Operativo", mes_formateado, index=len(mes_formateado) - 1, key="m3_mes_sel") if mes_formateado else "Noviembre"
    mes_sel = inv_nombres_meses.get(mes_sel_nombre, date.today().month)

    fechas_mes_disp = sorted(pd.to_datetime(all_fechas[(pd.to_datetime(all_fechas, errors="coerce").dt.year == año_sel) & (pd.to_datetime(all_fechas, errors="coerce").dt.month == mes_sel)], errors="coerce").dt.date.unique())
    if not fechas_mes_disp:
        fechas_mes_disp = [date(año_sel, mes_sel, 1)]

    st.markdown("##### 🎛️ Filtros de la Vista Diaria (Día, Supervisor y Asesor)")
    c_f1, c_f2, c_f3 = st.columns(3)

    with c_f1:
        fecha_sel_dia = st.selectbox(
            "📅 Seleccione Fecha del Día:",
            options=fechas_mes_disp,
            format_func=lambda d: d.strftime("%Y-%m-%d (%A)"),
            index=len(fechas_mes_disp) - 1,
            key="m3_fecha_dia_sel"
        )

    # Preparar Distribución ESTRICTAMENTE del mes actual
    df_dist_mes_m3 = df_distribucion.copy() if ("df_distribucion" in locals() and not df_distribucion.empty) else pd.DataFrame()
    if not df_dist_mes_m3.empty:
        col_m_dist = next((c for c in df_dist_mes_m3.columns if str(c).strip().lower() in ["mes", "month", "mes_num"]), None)
        if col_m_dist:
            cond_num = pd.to_numeric(df_dist_mes_m3[col_m_dist], errors="coerce") == mes_sel
            cond_str = df_dist_mes_m3[col_m_dist].astype(str).str.strip().str.upper() == mes_sel_nombre.upper()
            sub_d = df_dist_mes_m3[cond_num | cond_str]
            if not sub_d.empty:
                df_dist_mes_m3 = sub_d
            else:
                df_dist_mes_m3 = pd.DataFrame(columns=df_dist_mes_m3.columns)

    # Construir lista de supervisores reales
    supervisores_set = set()
    if not df_dist_mes_m3.empty and "Supervisor" in df_dist_mes_m3.columns:
        supervisores_set.update([str(s).strip() for s in df_dist_mes_m3["Supervisor"].dropna().unique()])
    if "df_ventas" in locals() and not df_ventas.empty and "Supervisor" in df_ventas.columns:
        vta_mes_sups = df_ventas[(pd.to_datetime(df_ventas["F_VTA"], errors="coerce").dt.year == año_sel) & (pd.to_datetime(df_ventas["F_VTA"], errors="coerce").dt.month == mes_sel)]["Supervisor"].dropna().unique()
        supervisores_set.update([str(s).strip() for s in vta_mes_sups])

    supervisores_disp = ["Todos"] + sorted(list({s for s in supervisores_set if s and s.upper() not in ["NAN", "NONE", "-", "SIN SUPERVISOR"]}))

    with c_f2:
        sup_sel_m3 = st.selectbox("Supervisor:", supervisores_disp, index=0, key="m3_sup_filter")

    df_vta_m3_base = df_ventas[(pd.to_datetime(df_ventas["F_VTA"], errors="coerce").dt.year == año_sel) & (pd.to_datetime(df_ventas["F_VTA"], errors="coerce").dt.month == mes_sel)].copy() if ("df_ventas" in locals() and not df_ventas.empty) else pd.DataFrame()
    
    asesores_set = set()
    if sup_sel_m3 != "Todos":
        if not df_dist_mes_m3.empty and "Supervisor" in df_dist_mes_m3.columns:
            sub_d = df_dist_mes_m3[df_dist_mes_m3["Supervisor"].astype(str).str.strip() == sup_sel_m3]
            asesores_set.update(sub_d["agente"].dropna().unique())
        if not df_vta_m3_base.empty and "Supervisor" in df_vta_m3_base.columns:
            sub_v = df_vta_m3_base[df_vta_m3_base["Supervisor"].astype(str).str.strip() == sup_sel_m3]
            asesores_set.update(sub_v["agente"].dropna().unique())
    else:
        if not df_vta_m3_base.empty and "agente" in df_vta_m3_base.columns:
            asesores_set.update(df_vta_m3_base["agente"].dropna().unique())
        if not df_dist_mes_m3.empty and "agente" in df_dist_mes_m3.columns:
            asesores_set.update(df_dist_mes_m3["agente"].dropna().unique())

    asesores_disp = ["Todos"] + sorted([str(a).strip() for a in list(asesores_set) if str(a).strip() and str(a).upper() not in ["NAN", "NONE", "-"]])

    with c_f3:
        asesor_sel_m3 = st.selectbox("Asesor:", asesores_disp, index=0, key="m3_agt_filter")

    st.markdown("---")

    # =========================================================================
    # FUNCIONES GENERALES DE COLORES Y TIEMPOS
    # =========================================================================
    def time_to_sec(t_str):
        if pd.isna(t_str) or not isinstance(t_str, str): return 0
        parts = str(t_str).split(":")
        if len(parts) == 3:
            try: return int(parts[0])*3600 + int(parts[1])*60 + int(parts[2])
            except: return 0
        return 0

    def get_color_3pt(val, vmin, vmax, c_low, c_mid, c_high):
        if vmax == vmin: return ""
        norm = max(0.0, min(1.0, (val - vmin) / (vmax - vmin)))
        if norm <= 0.5:
            t = norm / 0.5
            r = int(c_low[0] + t * (c_mid[0] - c_low[0]))
            g = int(c_low[1] + t * (c_mid[1] - c_low[1]))
            b = int(c_low[2] + t * (c_mid[2] - c_low[2]))
        else:
            t = (norm - 0.5) / 0.5
            r = int(c_mid[0] + t * (c_high[0] - c_mid[0]))
            g = int(c_mid[1] + t * (c_high[1] - c_mid[1]))
            b = int(c_high[2] + t * (c_high[2] - c_mid[2]))
        return f"background-color: rgb({r},{g},{b}); color: #000000;"

    def get_color_2pt(val, vmin, vmax, c_low, c_high):
        if vmax == vmin: return ""
        norm = max(0.0, min(1.0, (val - vmin) / (vmax - vmin)))
        r = int(c_low[0] + norm * (c_high[0] - c_low[0]))
        g = int(c_low[1] + norm * (c_high[1] - c_low[1]))
        b = int(c_low[2] + norm * (c_high[2] - c_low[2]))
        return f"background-color: rgb({r},{g},{b}); color: #000000;"

    def format_hhmmss(val, estado_def="PROGRAMADO"):
        if pd.isna(val) or str(val).strip() in ["", "-", "nan", "None"]: return estado_def
        try:
            v = float(val)
            if v == 0: return "00:00:00" if estado_def == "PROGRAMADO" else estado_def
            total_sec = int(v * 86400) if v < 1 else int(v * 3600)
            return f"{total_sec // 3600:02d}:{(total_sec % 3600) // 60:02d}:{total_sec % 60:02d}"
        except: return str(val)

    def clean_id_str(val):
        if pd.isna(val) or str(val).strip() in ["", "-", "nan", "None"]: return "-"
        try: return str(int(float(val)))
        except: return str(val).strip()

    def calc_comis_cop(pts):
        if pts < 11: return 0
        tabla = {11: 103500, 12: 165600, 13: 186300, 14: 207000, 15: 269100, 16: 331200, 17: 393300, 18: 434700, 19: 455400, 20: 476100, 21: 496800, 22: 507150, 23: 538200, 24: 610650, 25: 714150, 26: 817650, 27: 921150, 28: 1024650, 29: 1128150, 30: 1231650, 31: 1335150, 32: 1438650, 33: 1542150, 34: 1645650, 35: 1749150, 36: 1852650, 37: 1956150, 38: 2059650, 39: 2163150}
        return tabla.get(int(pts), tabla[39] if pts >= 39 else 0)

    # Función compartida de estilo para las Tablas 1, 4 y 5
    def style_tabla_asesores(df_in, key_col="Asesor"):
        styles = pd.DataFrame("", index=df_in.index, columns=df_in.columns)
        df_no_tot = df_in[df_in[key_col] != "TOTAL GENERAL"]
        
        ap_mes_s = pd.to_numeric(df_no_tot["% AP MES"], errors="coerce").dropna()
        ap_min, ap_max = (ap_mes_s.min(), ap_mes_s.max()) if not ap_mes_s.empty else (0,1)
        if ap_max == ap_min: ap_max = ap_min + 0.01

        sph_s = pd.to_numeric(df_no_tot["SPH"], errors="coerce").dropna()
        sph_min, sph_max = (sph_s.min(), sph_s.max()) if not sph_s.empty else (0,1)
        if sph_max == sph_min: sph_max = sph_min + 0.01

        sec_dict = {c: df_no_tot[c].apply(lambda x: time_to_sec(str(x))) for c in ["Costumer", "Pausa", "Dead", "Dispo"] if c in df_no_tot.columns}
        max_dead = max(sec_dict.get("Dead", pd.Series([0])).max(), 601)
        max_dispo = max(sec_dict.get("Dispo", pd.Series([0])).max(), 1201)
        
        max_pausa = sec_dict.get("Pausa", pd.Series([0])).max()
        min_pausa = sec_dict.get("Pausa", pd.Series([0])).min()
        if max_pausa == min_pausa: max_pausa = min_pausa + 1
        
        max_costumer = sec_dict.get("Costumer", pd.Series([0])).max()
        min_costumer = sec_dict.get("Costumer", pd.Series([0])).min()
        if max_costumer == min_costumer: max_costumer = min_costumer + 1

        for idx, row in df_in.iterrows():
            is_total = (row[key_col] == "TOTAL GENERAL")
            bg_tot = "font-weight: bold; background-color: #f0f2f6;" if is_total else ""
            
            for col in df_in.columns:
                cell_style = f"text-align: center !important; {bg_tot}"
                if not is_total:
                    if col == "Estado":
                        v_est = str(row["Estado"]).upper()
                        if any(k in v_est for k in ["VACACIONES", "INCAPACIDAD", "LICENCIA", "AUSENTE", "BAJA"]):
                            cell_style += " background-color: #fee2e2; color: #991b1b; font-weight: bold;"
                        elif any(k in v_est for k in ["PROGRAMADO", "LOGUEADO", "TURNO", "PRESENTE", "ACTIVO"]):
                            cell_style += " background-color: #dcfce7; color: #166534;"
                    elif col == "% Cump LE Día":
                        try:
                            v_c = float(row[col])
                            if v_c >= 1.0: cell_style += " background-color: #dcfce7; color: #166534; font-weight: bold;"
                            elif v_c >= 0.7: cell_style += " background-color: #fef3c7; color: #92400e;"
                            elif v_c > 0: cell_style += " background-color: #fee2e2; color: #991b1b;"
                        except: pass
                    elif col == "Prom LE Mes":
                        try:
                            v_p = float(row[col])
                            if v_p >= 4.10: cell_style += " background-color: #dcfce7; color: #166534; font-weight: bold;"
                            elif v_p >= 3.50: cell_style += " background-color: #fef3c7; color: #92400e; font-weight: bold;"
                            else: cell_style += " background-color: #fee2e2; color: #991b1b; font-weight: bold;"
                        except: pass
                    elif col == "Conv Tram / Llam":
                        try:
                            v_cv = float(row[col])
                            if v_cv >= 0.05: cell_style += " background-color: #dcfce7; color: #166534;"
                            elif v_cv > 0.02: cell_style += " background-color: #fef3c7; color: #92400e;"
                        except: pass
                    elif col == "% AP MES":
                        try:
                            v_ap = float(row[col])
                            cell_style += " " + get_color_3pt(v_ap, ap_min, ap_max, (248,140,140), (254,210,120), (162,217,163))
                        except: pass
                    elif col == "Costumer":
                        sec = time_to_sec(row[col])
                        if sec > 0: cell_style += " " + get_color_3pt(sec, min_costumer, max_costumer, (248,140,140), (254,210,120), (162,217,163))
                    elif col == "Pausa":
                        sec = time_to_sec(row[col])
                        if sec > 0: cell_style += " " + get_color_2pt(sec, min_pausa, max_pausa, (255,255,255), (248,140,140))
                    elif col == "Dead":
                        sec = time_to_sec(row[col])
                        if sec > 600:
                            cell_style += " " + get_color_2pt(sec, 600, max_dead, (252,165,165), (153,27,27))
                    elif col == "Dispo":
                        sec = time_to_sec(row[col])
                        if sec > 1200:
                            cell_style += " " + get_color_2pt(sec, 1200, max_dispo, (252,165,165), (153,27,27))
                    elif col == "SPH":
                        try:
                            v_sph = float(row[col])
                            cell_style += " " + get_color_3pt(v_sph, sph_min, sph_max, (248,140,140), (254,234,138), (162,217,163))
                        except: pass
                    elif col in ["Comisión", "Comis Final", "Puntos Adicionales Platinum", "Puntos Adicionales RCP PLT", "Puntos Adicional"]:
                        try:
                            v_val = float(str(row[col]).replace('$', '').replace(',', ''))
                            if v_val > 0:
                                cell_style += " background-color: #dcfce7; color: #166534; font-weight: bold;"
                        except: pass
                styles.loc[idx, col] = cell_style.strip()
        return styles

    # -------------------------------------------------------------------------
    # TABLA 1: PRODUCTIVIDAD DEL DÍA DEL ASESOR
    # -------------------------------------------------------------------------
    st.subheader("1. Productividad del Día del Asesor")

    df_vta_dia = df_vta_m3_base[pd.to_datetime(df_vta_m3_base["F_VTA"], errors="coerce").dt.date == fecha_sel_dia].copy() if not df_vta_m3_base.empty else pd.DataFrame()

    if "df_malla" in locals() and not df_malla.empty:
        df_malla_mes = df_malla[(pd.to_datetime(df_malla[col_malla_f_gen], errors="coerce").dt.year == año_sel) & (pd.to_datetime(df_malla[col_malla_f_gen], errors="coerce").dt.month == mes_sel)].copy()
        df_malla_dia = df_malla_mes[pd.to_datetime(df_malla_mes[col_malla_f_gen], errors="coerce").dt.date == fecha_sel_dia].copy()
    else:
        df_malla_mes = pd.DataFrame()
        df_malla_dia = pd.DataFrame()

    lista_agentes_eval = [asesor_sel_m3] if asesor_sel_m3 != "Todos" else sorted([str(a).strip() for a in list(asesores_set) if str(a).strip() and str(a).upper() not in ["NAN", "NONE", "-"]])

    rows_asesores = []
    
    col_bt_puntos = df_ventas.columns[71] if len(df_ventas.columns) > 71 else None
    col_aw_tipo = df_ventas.columns[48] if len(df_ventas.columns) > 48 else None
    col_m_user = df_malla_mes.columns[4] if len(df_malla_mes.columns) > 4 else None
    col_m_au = df_malla_mes.columns[46] if len(df_malla_mes.columns) > 46 else None
    col_m_bl = df_malla_mes.columns[63] if len(df_malla_mes.columns) > 63 else None

    for agt in lista_agentes_eval:
        if not agt or str(agt).strip() in ["", "-", "nan", "None"]: continue
            
        grp_m = df_vta_m3_base[df_vta_m3_base["agente"].astype(str).str.strip().str.upper() == str(agt).strip().upper()] if not df_vta_m3_base.empty else pd.DataFrame()
        grp_d = df_vta_dia[df_vta_dia["agente"].astype(str).str.strip().str.upper() == str(agt).strip().upper()] if not df_vta_dia.empty else pd.DataFrame()

        id_agt_val = "-"
        if not grp_m.empty and "id_per_clean" in grp_m.columns:
            valid_ids = grp_m["id_per_clean"].dropna().unique()
            if len(valid_ids) > 0: id_agt_val = clean_id_str(valid_ids[0])
            
        if id_agt_val == "-" and not df_dist_mes_m3.empty and "agente" in df_dist_mes_m3.columns:
            sub_d_i = df_dist_mes_m3[df_dist_mes_m3["agente"].astype(str).str.strip().str.upper() == str(agt).strip().upper()]
            if not sub_d_i.empty:
                col_i = next((c for c in sub_d_i.columns if str(c).strip().lower() in ["id_per", "id_user", "id"]), None)
                if col_i:
                    valid_ids = sub_d_i[col_i].dropna().unique()
                    if len(valid_ids) > 0: id_agt_val = clean_id_str(valid_ids[0])

        sup_agt = "-"
        if id_agt_val != "-" and not df_dist_mes_m3.empty:
            col_id_dist = next((c for c in df_dist_mes_m3.columns if str(c).strip().lower() in ["id_per", "id_user", "id"]), None)
            col_sup_dist = next((c for c in df_dist_mes_m3.columns if str(c).strip().lower() in ["supervisor", "supervisores"]), None)
            if col_id_dist and col_sup_dist:
                sub_d_s = df_dist_mes_m3[
                    (df_dist_mes_m3[col_id_dist].astype(str).str.strip() == id_agt_val) |
                    (pd.to_numeric(df_dist_mes_m3[col_id_dist], errors="coerce") == (float(id_agt_val) if id_agt_val.replace('.','',1).isdigit() else -999))
                ]
                if not sub_d_s.empty:
                    valid_s = [str(s).strip() for s in sub_d_s[col_sup_dist].dropna().unique() if str(s).strip() and str(s).upper() not in ["NAN", "NONE", "-", "SIN SUPERVISOR"]]
                    if valid_s: sup_agt = valid_s[0]

        if sup_agt == "-" and not df_dist_mes_m3.empty and "agente" in df_dist_mes_m3.columns:
            col_sup_dist = next((c for c in df_dist_mes_m3.columns if str(c).strip().lower() in ["supervisor", "supervisores"]), None)
            if col_sup_dist:
                sub_d_s = df_dist_mes_m3[df_dist_mes_m3["agente"].astype(str).str.strip().str.upper() == str(agt).strip().upper()]
                if not sub_d_s.empty:
                    valid_s = [str(s).strip() for s in sub_d_s[col_sup_dist].dropna().unique() if str(s).strip() and str(s).upper() not in ["NAN", "NONE", "-", "SIN SUPERVISOR"]]
                    if valid_s: sup_agt = valid_s[0]

        if sup_agt == "-" and not grp_m.empty and "Supervisor" in grp_m.columns:
            valid_s = [str(s).strip() for s in grp_m["Supervisor"].dropna().unique() if str(s).strip() and str(s).upper() not in ["NAN", "NONE", "-", "SIN SUPERVISOR"]]
            if valid_s: sup_agt = valid_s[0]

        if sup_sel_m3 != "Todos" and sup_agt != sup_sel_m3:
            continue

        estado_dia = "PROGRAMADO"
        sub_malla_agt_d = pd.DataFrame()
        if not df_malla_dia.empty and col_m_user:
            try:
                numeric_id = float(id_agt_val)
                sub_malla_agt_d = df_malla_dia[pd.to_numeric(df_malla_dia[col_m_user], errors="coerce") == numeric_id]
            except ValueError:
                sub_malla_agt_d = df_malla_dia[df_malla_dia[col_m_user].astype(str) == id_agt_val]
            
            if sub_malla_agt_d.empty and "agente" in df_malla_dia.columns:
                sub_malla_agt_d = df_malla_dia[df_malla_dia["agente"].astype(str).str.strip().str.upper() == str(agt).strip().upper()]
                
            if not sub_malla_agt_d.empty:
                col_est = next((c for c in sub_malla_agt_d.columns if str(c).upper() in ["ESTADO", "ESTADO_DIA", "STATUS"]), sub_malla_agt_d.columns[15] if len(sub_malla_agt_d.columns) > 15 else sub_malla_agt_d.columns[0])
                est_found = str(sub_malla_agt_d[col_est].iloc[0]).strip().upper()
                if est_found and est_found not in ["NAN", "NONE", ""]:
                    estado_dia = est_found

        es_activo = estado_dia in ["PROGRAMADO", "LOGUEADO", "LOG", "PRESENTE", "TURNO", "TRABAJANDO"] or ("AUSENTE" not in estado_dia and "INCAPACIDAD" not in estado_dia and "VACACIONES" not in estado_dia and "LICENCIA" not in estado_dia)

        tram_d = float(len(grp_d))
        meta_le_d = 2.05 if fecha_sel_dia.weekday() == 5 else (0.0 if fecha_sel_dia.weekday() == 6 else 4.10)
        le_d = float((grp_d["ESTADO"] == "LEAD EFECTIVO").sum()) if ("ESTADO" in grp_d.columns and not grp_d.empty) else 0.0
        pct_le_d = (le_d / tram_d) if tram_d > 0 else 0.0
        pct_cump_le_d = (le_d / meta_le_d) if meta_le_d > 0 else 0.0

        tram_m = float(len(grp_m))
        le_m = float((grp_m["ESTADO"] == "LEAD EFECTIVO").sum()) if ("ESTADO" in grp_m.columns and not grp_m.empty) else 0.0

        dias_prog = 0.0
        dias_log = 0.0
        if not df_malla_mes.empty and col_m_user and col_malla_f_gen:
            mask_date = pd.to_datetime(df_malla_mes[col_malla_f_gen], errors="coerce").dt.date <= fecha_sel_dia
            mask_agt = pd.Series(False, index=df_malla_mes.index)
            if id_agt_val != "-":
                mask_agt = (df_malla_mes[col_m_user].astype(str).str.strip() == id_agt_val) | (pd.to_numeric(df_malla_mes[col_m_user], errors="coerce") == (float(id_agt_val) if id_agt_val.replace('.','',1).isdigit() else -999))
            if not mask_agt.any() and "agente" in df_malla_mes.columns:
                mask_agt = (df_malla_mes["agente"].astype(str).str.strip().str.upper() == str(agt).strip().upper())
                
            sub_malla_hasta = df_malla_mes[mask_date & mask_agt]
            if not sub_malla_hasta.empty and col_m_bl and col_m_au:
                vals_bl = pd.to_numeric(sub_malla_hasta[col_m_bl], errors="coerce").fillna(0)
                aus_flags = pd.to_numeric(sub_malla_hasta[col_m_au], errors="coerce").fillna(0)
                dias_prog = float(vals_bl.sum())
                dias_log = float(vals_bl[aus_flags != 1].sum())

        prom_le_m = (le_m / dias_log) if dias_log > 0 else 0.0
        pct_ausentism = "-" if (dias_prog == 0 or dias_log >= dias_prog) else f"{(1.0 - (dias_log / dias_prog)):.1%}"

        inicio_m = date(año_sel, mes_sel, 1)
        ap_m_mask = pd.Series(False, index=grp_m.index)
        if "ESTADO" in grp_m.columns and "DECISION" in grp_m.columns and not grp_m.empty:
            ap_m_mask = (grp_m["ESTADO"] == "LEAD EFECTIVO") & (pd.to_datetime(grp_m["F_DEC_EFF"], errors="coerce").dt.year == año_sel) & (pd.to_datetime(grp_m["F_DEC_EFF"], errors="coerce").dt.month == mes_sel) & (grp_m["DECISION"] == "A")
            
        ap_m = float(ap_m_mask.sum())
        df_cos_agt = df_ventas[
            (df_ventas["agente"].astype(str).str.strip().str.upper() == str(agt).strip().upper()) &
            (pd.to_datetime(df_ventas["F_DEC_EFF"], errors="coerce").dt.year == año_sel) &
            (pd.to_datetime(df_ventas["F_DEC_EFF"], errors="coerce").dt.month == mes_sel) &
            (pd.to_datetime(df_ventas["F_VTA"], errors="coerce") < pd.Timestamp(inicio_m)) &
            (df_ventas["DECISION"].astype(str).str.strip().str.upper() == "A")
        ] if ("df_ventas" in locals() and not df_ventas.empty) else pd.DataFrame()
        
        ap_cos = float(len(df_cos_agt))
        tot_ap = ap_m + ap_cos
        pct_ap_m = (ap_m / le_m) if le_m > 0 else 0.0

        calls_d = 0.0
        if "df_calls" in locals() and not df_calls.empty:
            col_fc = "F_CALL" if "F_CALL" in df_calls.columns else next((c for c in df_calls.columns if str(c).upper() in ["FECHA", "DATE"]), None)
            col_vc = "Calls_Val" if "Calls_Val" in df_calls.columns else next((c for c in df_calls.columns if str(c).upper() in ["CALLS", "LLAMADAS"]), None)
            col_calls_user = next((c for c in df_calls.columns if str(c).strip().lower() in ["id_user", "id_per", "id"]), None)
            if col_fc and col_vc:
                if id_agt_val != "-" and col_calls_user:
                    sub_c_d = df_calls[(pd.to_datetime(df_calls[col_fc], errors="coerce").dt.date == fecha_sel_dia) & (df_calls[col_calls_user].astype(str) == id_agt_val)]
                else:
                    sub_c_d = df_calls[(pd.to_datetime(df_calls[col_fc], errors="coerce").dt.date == fecha_sel_dia) & (df_calls["agente"].astype(str).str.strip().str.upper() == str(agt).strip().upper())]
                if not sub_c_d.empty:
                    calls_d = float(pd.to_numeric(sub_c_d[col_vc], errors="coerce").fillna(0).sum())

        if es_activo:
            llamadas_efec = calls_d if calls_d > 0 else (tram_d * 3.0 if tram_d > 0 else 0.0)
            conv_tram_llam = (tram_d / llamadas_efec) if llamadas_efec > 0 else 0.0
            
            costumer_val = "02:15:30"
            pausa_val = "00:45:12"
            dead_val = "00:12:05"
            dispo_val = "04:30:00"
            
            if not sub_malla_agt_d.empty:
                if len(sub_malla_agt_d.columns) > 57: costumer_val = format_hhmmss(sub_malla_agt_d.iloc[0, 57], estado_dia)
                if len(sub_malla_agt_d.columns) > 58: pausa_val = format_hhmmss(sub_malla_agt_d.iloc[0, 58], estado_dia)
                if len(sub_malla_agt_d.columns) > 59: dead_val = format_hhmmss(sub_malla_agt_d.iloc[0, 59], estado_dia)
                if len(sub_malla_agt_d.columns) > 60: dispo_val = format_hhmmss(sub_malla_agt_d.iloc[0, 60], estado_dia)

            sph_val_num = (tram_d / 6.5) if tram_d > 0 else 0.0
            sph_disp = f"{sph_val_num:.2f}"
        else:
            llamadas_efec = 0
            conv_tram_llam = 0.0
            costumer_val = estado_dia
            pausa_val = estado_dia
            dead_val = estado_dia
            dispo_val = estado_dia
            sph_disp = estado_dia

        puntos_base = 0.0
        grcc_plat = 0
        rcp_plat = 0

        if col_bt_puntos:
            puntos_mes_d = pd.to_numeric(grp_m.loc[ap_m_mask, col_bt_puntos], errors="coerce").fillna(0).sum()
            puntos_cos_d = pd.to_numeric(df_cos_agt[col_bt_puntos], errors="coerce").fillna(0).sum()
            puntos_base = puntos_mes_d + puntos_cos_d
        else:
            puntos_base = float(tot_ap)

        if col_aw_tipo:
            ap_m_rows_d = grp_m[ap_m_mask] if not grp_m.empty else pd.DataFrame()
            combined_ap_d = pd.concat([ap_m_rows_d, df_cos_agt]) if not df_cos_agt.empty else ap_m_rows_d
            if not combined_ap_d.empty:
                tipos = combined_ap_d[col_aw_tipo].astype(str).str.strip().str.upper()
                grcc_plat = int((tipos == "GRCC PLATINUM").sum())
                rcp_plat = int((tipos == "RCP PLATINUM").sum())

        pts_add_plat = (grcc_plat - 2) if grcc_plat > 2 else 0
        pts_add_rcp = ((rcp_plat - 1) * 3) if rcp_plat > 1 else 0
        pts_add_tot = pts_add_plat + pts_add_rcp
        puntos_totales = puntos_base + pts_add_tot

        comision_base = float(calc_comis_cop(puntos_base))
        comision_final = float(calc_comis_cop(puntos_totales))

        rows_asesores.append({
            "Asesor": agt, "Supervisor": sup_agt, "Id Agente": id_agt_val, "Estado": estado_dia,
            "Tramites": tram_d, "Meta LE del día": meta_le_d, "LE día": le_d,
            "% Le Día": pct_le_d, "% Cump LE Día": pct_cump_le_d, "Tramites Mes": tram_m, "LE Mes": le_m,
            "Dias Log": dias_log, "Prom LE Mes": prom_le_m, "Días programados": dias_prog, "% ausentismo": pct_ausentism,
            "AP COSECHA": ap_cos, "AP Mes": ap_m, "Total AP": tot_ap, "% AP MES": pct_ap_m,
            "Llamadas Efectivas": llamadas_efec, "Conv Tram / Llam": conv_tram_llam,
            "Costumer": costumer_val, "Pausa": pausa_val, "Dead": dead_val, "Dispo": dispo_val, "SPH": sph_disp,
            "Puntos": puntos_base, "Comisión": comision_base, "GRCC Platinum": grcc_plat, "RCP Platinum": rcp_plat,
            "Puntos Adicionales Platinum": pts_add_plat, "Puntos Adicionales RCP PLT": pts_add_rcp,
            "Puntos Adicional": pts_add_tot, "Puntos totales": puntos_totales, "Comis Final": comision_final
        })

    df_res_asesores = pd.DataFrame(rows_asesores)

    if not df_res_asesores.empty:
        tot_dias_prog_a = df_res_asesores["Días programados"].sum()
        tot_dias_log_a = df_res_asesores["Dias Log"].sum()
        pct_aus_tot_a = f"{(1.0 - (tot_dias_log_a / tot_dias_prog_a)):.1%}" if tot_dias_prog_a > 0 else "-"

        tot_row_a = {
            "Asesor": "TOTAL GENERAL", "Supervisor": "-", "Id Agente": "-", "Estado": "-",
            "Tramites": df_res_asesores["Tramites"].sum(),
            "Meta LE del día": df_res_asesores["Meta LE del día"].sum(),
            "LE día": df_res_asesores["LE día"].sum(),
            "% Le Día": (df_res_asesores["LE día"].sum() / df_res_asesores["Tramites"].sum()) if df_res_asesores["Tramites"].sum() > 0 else 0.0,
            "% Cump LE Día": (df_res_asesores["LE día"].sum() / df_res_asesores["Meta LE del día"].sum()) if df_res_asesores["Meta LE del día"].sum() > 0 else 0.0,
            "Tramites Mes": df_res_asesores["Tramites Mes"].sum(),
            "LE Mes": df_res_asesores["LE Mes"].sum(),
            "Dias Log": tot_dias_log_a,
            "Prom LE Mes": (df_res_asesores["LE Mes"].sum() / tot_dias_log_a) if tot_dias_log_a > 0 else 0.0,
            "Días programados": tot_dias_prog_a,
            "% ausentismo": pct_aus_tot_a,
            "AP COSECHA": df_res_asesores["AP COSECHA"].sum(),
            "AP Mes": df_res_asesores["AP Mes"].sum(),
            "Total AP": df_res_asesores["Total AP"].sum(),
            "% AP MES": (df_res_asesores["AP Mes"].sum() / df_res_asesores["LE Mes"].sum()) if df_res_asesores["LE Mes"].sum() > 0 else 0.0,
            "Llamadas Efectivas": df_res_asesores[df_res_asesores["Llamadas Efectivas"].apply(lambda x: isinstance(x, (int, float)))]["Llamadas Efectivas"].sum(),
            "Conv Tram / Llam": None, "Costumer": "-", "Pausa": "-", "Dead": "-", "Dispo": "-", "SPH": "-",
            "Puntos": df_res_asesores["Puntos"].sum(),
            "Comisión": df_res_asesores["Comisión"].sum(),
            "GRCC Platinum": df_res_asesores["GRCC Platinum"].sum(),
            "RCP Platinum": df_res_asesores["RCP Platinum"].sum(),
            "Puntos Adicionales Platinum": df_res_asesores["Puntos Adicionales Platinum"].sum(),
            "Puntos Adicionales RCP PLT": df_res_asesores["Puntos Adicionales RCP PLT"].sum(),
            "Puntos Adicional": df_res_asesores["Puntos Adicional"].sum(),
            "Puntos totales": df_res_asesores["Puntos totales"].sum(),
            "Comis Final": df_res_asesores["Comis Final"].sum()
        }
        df_res_asesores_full = pd.concat([df_res_asesores, pd.DataFrame([tot_row_a])], ignore_index=True)

        st.dataframe(
            df_res_asesores_full.style.format({
                "Tramites": "{:,.0f}", "Meta LE del día": "{:,.1f}", "LE día": "{:,.0f}",
                "% Le Día": "{:.1%}", "% Cump LE Día": "{:.1%}", "Tramites Mes": "{:,.0f}",
                "LE Mes": "{:,.0f}", "Dias Log": "{:,.1f}", "Prom LE Mes": "{:,.2f}",
                "Días programados": "{:,.1f}", "AP COSECHA": "{:,.0f}", "AP Mes": "{:,.0f}",
                "Total AP": "{:,.0f}", "% AP MES": "{:.1%}", "Llamadas Efectivas": "{:,.0f}", 
                "Conv Tram / Llam": "{:.1%}", "Puntos": "{:,.1f}",
                "Comisión": "${:,.0f}", "GRCC Platinum": "{:,.0f}", "RCP Platinum": "{:,.0f}",
                "Puntos Adicionales Platinum": "{:,.0f}", "Puntos Adicionales RCP PLT": "{:,.0f}",
                "Puntos Adicional": "{:,.0f}", "Puntos totales": "{:,.1f}", "Comis Final": "${:,.0f}"
            }, na_rep="-").apply(style_tabla_asesores, key_col="Asesor", axis=None),
            use_container_width=True,
            height=500,
            hide_index=True
        )

    st.markdown("---")

    # -------------------------------------------------------------------------
    # TABLA 2: RESUMEN POR SUPERVISOR
    # -------------------------------------------------------------------------
    st.subheader("2. Resumen por Supervisor")

    supervisores_activos = sorted([s for s in list(supervisores_set) if str(s).strip() and str(s).upper() not in ["NAN", "NONE", "-", "SIN SUPERVISOR"]])
    if sup_sel_m3 != "Todos":
        supervisores_activos = [sup_sel_m3]

    sup_rows = []
    for sup in supervisores_activos:
        sub_as = df_res_asesores[df_res_asesores["Supervisor"] == sup] if not df_res_asesores.empty else pd.DataFrame()
        if sub_as.empty: continue

        num_asesores = float(len(sub_as))
        tram_d = sub_as["Tramites"].sum()
        le_d = sub_as["LE día"].sum()
        pct_le_d = (le_d / tram_d) if tram_d > 0 else 0.0

        tram_m_s = sub_as["Tramites Mes"].sum()
        le_m_s = sub_as["LE Mes"].sum()
        dias_log_sup = sub_as["Dias Log"].sum()
        prom_le_m_s = (le_m_s / dias_log_sup) if dias_log_sup > 0 else 0.0
        pct_le_m_s = (le_m_s / tram_m_s) if tram_m_s > 0 else 0.0

        dias_prog_sup = sub_as["Días programados"].sum()
        pct_aus = (1.0 - (dias_log_sup / dias_prog_sup)) if dias_prog_sup > 0 else 0.0

        ap_cos_s = sub_as["AP COSECHA"].sum()
        ap_m_s = sub_as["AP Mes"].sum()
        ap_tot_s = sub_as["Total AP"].sum()
        pct_ap_m_s = (ap_m_s / le_m_s) if le_m_s > 0 else 0.0

        sup_rows.append({
            "Supervisor": sup, "Asesores": num_asesores, "Tramites dia": tram_d,
            "LE dia": le_d, "% LE Día": pct_le_d, "Tramites Mes": tram_m_s,
            "LE Mes": le_m_s, "Dias Log": dias_log_sup, "Prom LE Mes": prom_le_m_s,
            "% LE Mes": pct_le_m_s, "Días programados": dias_prog_sup, "%Ausent": pct_aus,
            "AP COSECHA": ap_cos_s, "AP Mes": ap_m_s, "AP Mes + Cosecha": ap_tot_s, "%AP Mes": pct_ap_m_s
        })

    df_res_sup = pd.DataFrame(sup_rows)

    if not df_res_sup.empty:
        tot_sup = {
            "Supervisor": "TOTAL GENERAL", "Asesores": df_res_sup["Asesores"].sum(),
            "Tramites dia": df_res_sup["Tramites dia"].sum(), "LE dia": df_res_sup["LE dia"].sum(),
            "% LE Día": (df_res_sup["LE dia"].sum() / df_res_sup["Tramites dia"].sum()) if df_res_sup["Tramites dia"].sum() > 0 else 0.0,
            "Tramites Mes": df_res_sup["Tramites Mes"].sum(), "LE Mes": df_res_sup["LE Mes"].sum(),
            "Dias Log": df_res_sup["Dias Log"].sum(),
            "Prom LE Mes": (df_res_sup["LE Mes"].sum() / df_res_sup["Dias Log"].sum()) if df_res_sup["Dias Log"].sum() > 0 else 0.0,
            "% LE Mes": (df_res_sup["LE Mes"].sum() / df_res_sup["Tramites Mes"].sum()) if df_res_sup["Tramites Mes"].sum() > 0 else 0.0,
            "Días programados": df_res_sup["Días programados"].sum(),
            "%Ausent": (1.0 - (df_res_sup["Dias Log"].sum() / df_res_sup["Días programados"].sum())) if df_res_sup["Días programados"].sum() > 0 else 0.0,
            "AP COSECHA": df_res_sup["AP COSECHA"].sum(), "AP Mes": df_res_sup["AP Mes"].sum(),
            "AP Mes + Cosecha": df_res_sup["AP Mes + Cosecha"].sum(),
            "%AP Mes": (df_res_sup["AP Mes"].sum() / df_res_sup["LE Mes"].sum()) if df_res_sup["LE Mes"].sum() > 0 else 0.0
        }
        df_res_sup_full = pd.concat([df_res_sup, pd.DataFrame([tot_sup])], ignore_index=True)

        def style_tabla_sup(df_in):
            styles = pd.DataFrame("", index=df_in.index, columns=df_in.columns)
            df_no_tot = df_in[df_in["Supervisor"] != "TOTAL GENERAL"]
            
            metrics_t2 = ["LE dia", "% LE Día", "AP Mes + Cosecha", "% LE Mes", "%AP Mes"]
            bounds_t2 = {}
            for m in metrics_t2:
                s = pd.to_numeric(df_no_tot[m], errors="coerce").dropna()
                bmin, bmax = (s.min(), s.max()) if not s.empty else (0, 1)
                if bmax == bmin: bmax = bmin + 0.01
                bounds_t2[m] = (bmin, bmax)

            for idx, row in df_in.iterrows():
                is_total = (row["Supervisor"] == "TOTAL GENERAL")
                bg_tot = "font-weight: bold; background-color: #f0f2f6;" if is_total else ""
                
                for col in df_in.columns:
                    cell_style = f"text-align: center !important; {bg_tot}"
                    if not is_total and col in metrics_t2:
                        try:
                            v_val = float(row[col])
                            bmin, bmax = bounds_t2[col]
                            cell_style += " " + get_color_2pt(v_val, bmin, bmax, (254,210,120), (162,217,163))
                        except: pass
                    styles.loc[idx, col] = cell_style.strip()
            return styles

        st.dataframe(
            df_res_sup_full.style.format({
                "Asesores": "{:,.0f}", "Tramites dia": "{:,.0f}", "LE dia": "{:,.0f}",
                "% LE Día": "{:.1%}", "Tramites Mes": "{:,.0f}", "LE Mes": "{:,.0f}",
                "Dias Log": "{:,.1f}", "Prom LE Mes": "{:,.2f}", "% LE Mes": "{:.1%}",
                "Días programados": "{:,.1f}", "%Ausent": "{:.1%}", "AP COSECHA": "{:,.0f}",
                "AP Mes": "{:,.0f}", "AP Mes + Cosecha": "{:,.0f}", "%AP Mes": "{:.1%}"
            }, na_rep="-").apply(style_tabla_sup, axis=None),
            use_container_width=True,
            hide_index=True
        )

    st.markdown("---")

    # -------------------------------------------------------------------------
    # TABLA 3: RESUMEN POR VALIDADOR
    # -------------------------------------------------------------------------
    st.subheader("3. Resumen por Validador")

    col_val_vta = next((c for c in df_vta_m3_base.columns if str(c).upper() in ["VALIDADOR", "VALIDADOR_NOMBRE", "NOMBRE_VALIDADOR", "NOMBRE VALIDADOR"]), df_vta_m3_base.columns[24] if len(df_vta_m3_base.columns) > 24 else None)

    if col_val_vta and not df_vta_m3_base.empty:
        validadores_list = [v for v in df_vta_m3_base[col_val_vta].dropna().unique() if str(v).strip() != "" and str(v).upper() not in ["NAN", "NONE", "-"]]
    else:
        validadores_list = []

    val_rows = []
    for val in validadores_list:
        sub_vm = df_vta_m3_base[df_vta_m3_base[col_val_vta].astype(str).str.strip().str.upper() == str(val).strip().upper()] if not df_vta_m3_base.empty else pd.DataFrame()
        sub_vd = df_vta_dia[df_vta_dia[col_val_vta].astype(str).str.strip().str.upper() == str(val).strip().upper()] if not df_vta_dia.empty else pd.DataFrame()

        tram_d = float(len(sub_vd))
        le_d = float((sub_vd["ESTADO"] == "LEAD EFECTIVO").sum()) if "ESTADO" in sub_vd.columns else 0.0
        rem_rech = float(sub_vd["ESTADO"].astype(str).str.upper().isin(["REMEDIACIÓN", "RECHAZO", "REMEDIACION", "RECHAZADO"]).sum()) if "ESTADO" in sub_vd.columns else 0.0
        pct_rem_rech = (rem_rech / tram_d) if tram_d > 0 else 0.0
        pct_le_d = (le_d / tram_d) if tram_d > 0 else 0.0

        tram_m_v = float(len(sub_vm))
        le_m_v = float((sub_vm["ESTADO"] == "LEAD EFECTIVO").sum()) if "ESTADO" in sub_vm.columns else 0.0
        pct_le_m_v = (le_m_v / tram_m_v) if tram_m_v > 0 else 0.0

        ap_m_v = float(((sub_vm["ESTADO"] == "LEAD EFECTIVO") & (sub_vm["DECISION"] == "A")).sum()) if ("ESTADO" in sub_vm.columns and "DECISION" in sub_vm.columns) else 0.0
        pct_ap_m_v = (ap_m_v / le_m_v) if le_m_v > 0 else 0.0

        val_rows.append({
            "Agente": val, "Trámites": tram_d, "LE dia": le_d,
            "Rem/Rech Count": rem_rech, "% REME/RECH": pct_rem_rech, "% LE": pct_le_d,
            "Trámites Mes": tram_m_v, "LE Mes": le_m_v, "% LE Mes": pct_le_m_v,
            "AP Mes": ap_m_v, "%AP": pct_ap_m_v
        })

    df_res_val = pd.DataFrame(val_rows)

    if not df_res_val.empty:
        tot_tram_d_v = df_res_val["Trámites"].sum()
        tot_rem_rech_v = df_res_val["Rem/Rech Count"].sum()
        pct_rem_rech_tot = (tot_rem_rech_v / tot_tram_d_v) if tot_tram_d_v > 0 else 0.0

        tot_val = {
            "Agente": "TOTAL GENERAL", "Trámites": tot_tram_d_v, "LE dia": df_res_val["LE dia"].sum(),
            "% REME/RECH": pct_rem_rech_tot, "% LE": (df_res_val["LE dia"].sum() / tot_tram_d_v) if tot_tram_d_v > 0 else 0.0,
            "Trámites Mes": df_res_val["Trámites Mes"].sum(), "LE Mes": df_res_val["LE Mes"].sum(),
            "% LE Mes": (df_res_val["LE Mes"].sum() / df_res_val["Trámites Mes"].sum()) if df_res_val["Trámites Mes"].sum() > 0 else 0.0,
            "AP Mes": df_res_val["AP Mes"].sum(), "%AP": (df_res_val["AP Mes"].sum() / df_res_val["LE Mes"].sum()) if df_res_val["LE Mes"].sum() > 0 else 0.0
        }
        
        df_display_val = df_res_val.drop(columns=["Rem/Rech Count"])
        df_res_val_full = pd.concat([df_display_val, pd.DataFrame([tot_val])], ignore_index=True)

        def style_tabla_val(df_in):
            styles = pd.DataFrame("", index=df_in.index, columns=df_in.columns)
            df_no_tot = df_in[df_in["Agente"] != "TOTAL GENERAL"]
            
            metrics_t3 = ["% LE", "% LE Mes", "%AP"]
            bounds_t3 = {}
            for m in metrics_t3:
                s = pd.to_numeric(df_no_tot[m], errors="coerce").dropna()
                bmin, bmax = (s.min(), s.max()) if not s.empty else (0, 1)
                if bmax == bmin: bmax = bmin + 0.01
                bounds_t3[m] = (bmin, bmax)

            for idx, row in df_in.iterrows():
                is_total = (row["Agente"] == "TOTAL GENERAL")
                bg_tot = "font-weight: bold; background-color: #f0f2f6;" if is_total else ""
                
                for col in df_in.columns:
                    cell_style = f"text-align: center !important; {bg_tot}"
                    if not is_total:
                        if col == "% REME/RECH":
                            try:
                                v_r = float(row["% REME/RECH"])
                                if v_r <= 0.05: cell_style += " background-color: #dcfce7; color: #166534;"
                                elif v_r <= 0.10: cell_style += " background-color: #fef3c7; color: #92400e;"
                                else: cell_style += " background-color: #fee2e2; color: #991b1b; font-weight: bold;"
                            except: pass
                        elif col in metrics_t3:
                            try:
                                v_val = float(row[col])
                                bmin, bmax = bounds_t3[col]
                                cell_style += " " + get_color_2pt(v_val, bmin, bmax, (254,210,120), (162,217,163))
                            except: pass
                    styles.loc[idx, col] = cell_style.strip()
            return styles

        st.dataframe(
            df_res_val_full.style.format({
                "Trámites": "{:,.0f}", "LE dia": "{:,.0f}", "% REME/RECH": "{:.1%}",
                "% LE": "{:.1%}", "Trámites Mes": "{:,.0f}", "LE Mes": "{:,.0f}",
                "% LE Mes": "{:.1%}", "AP Mes": "{:,.0f}", "%AP": "{:.1%}"
            }, na_rep="-").apply(style_tabla_val, axis=None),
            use_container_width=True,
            hide_index=True
        )

    st.markdown("---")

    # -------------------------------------------------------------------------
    # TABLA 4: HISTÓRICO DIARIO DEL ASESOR
    # -------------------------------------------------------------------------
    st.subheader("4. Histórico Diario del Asesor")

    if asesor_sel_m3 == "Todos":
        st.info("💡 Por favor, seleccione un Asesor específico en los filtros superiores para ver su histórico diario detallado en este mes.")
    else:
        agt_h = asesor_sel_m3
        grp_m_h = df_vta_m3_base[df_vta_m3_base["agente"].astype(str).str.strip().str.upper() == str(agt_h).strip().upper()] if not df_vta_m3_base.empty else pd.DataFrame()

        id_agt_val_h = "-"
        if not grp_m_h.empty and "id_per_clean" in grp_m_h.columns:
            valid_ids = grp_m_h["id_per_clean"].dropna().unique()
            if len(valid_ids) > 0: id_agt_val_h = clean_id_str(valid_ids[0])
            
        if id_agt_val_h == "-" and not df_dist_mes_m3.empty and "agente" in df_dist_mes_m3.columns:
            sub_d_i = df_dist_mes_m3[df_dist_mes_m3["agente"].astype(str).str.strip().str.upper() == str(agt_h).strip().upper()]
            if not sub_d_i.empty:
                col_i = next((c for c in sub_d_i.columns if str(c).strip().lower() in ["id_per", "id_user", "id"]), None)
                if col_i:
                    valid_ids = sub_d_i[col_i].dropna().unique()
                    if len(valid_ids) > 0: id_agt_val_h = clean_id_str(valid_ids[0])

        tram_m_h = float(len(grp_m_h))
        le_m_h = float((grp_m_h["ESTADO"] == "LEAD EFECTIVO").sum()) if ("ESTADO" in grp_m_h.columns and not grp_m_h.empty) else 0.0

        inicio_m_h = date(año_sel, mes_sel, 1)
        ap_m_mask_h = pd.Series(False, index=grp_m_h.index)
        if "ESTADO" in grp_m_h.columns and "DECISION" in grp_m_h.columns and not grp_m_h.empty:
            ap_m_mask_h = (grp_m_h["ESTADO"] == "LEAD EFECTIVO") & (pd.to_datetime(grp_m_h["F_DEC_EFF"], errors="coerce").dt.year == año_sel) & (pd.to_datetime(grp_m_h["F_DEC_EFF"], errors="coerce").dt.month == mes_sel) & (grp_m_h["DECISION"] == "A")
            
        ap_m_h = float(ap_m_mask_h.sum())
        
        df_cos_agt_h = df_ventas[
            (df_ventas["agente"].astype(str).str.strip().str.upper() == str(agt_h).strip().upper()) &
            (pd.to_datetime(df_ventas["F_DEC_EFF"], errors="coerce").dt.year == año_sel) &
            (pd.to_datetime(df_ventas["F_DEC_EFF"], errors="coerce").dt.month == mes_sel) &
            (pd.to_datetime(df_ventas["F_VTA"], errors="coerce") < pd.Timestamp(inicio_m_h)) &
            (df_ventas["DECISION"].astype(str).str.strip().str.upper() == "A")
        ] if ("df_ventas" in locals() and not df_ventas.empty) else pd.DataFrame()
        
        ap_cos_h = float(len(df_cos_agt_h))
        tot_ap_h = ap_m_h + ap_cos_h
        pct_ap_m_h = (ap_m_h / le_m_h) if le_m_h > 0 else 0.0

        puntos_base_h = 0.0
        grcc_plat_h = 0
        rcp_plat_h = 0

        if col_bt_puntos:
            puntos_mes_h = pd.to_numeric(grp_m_h.loc[ap_m_mask_h, col_bt_puntos], errors="coerce").fillna(0).sum()
            puntos_cos_h = pd.to_numeric(df_cos_agt_h[col_bt_puntos], errors="coerce").fillna(0).sum()
            puntos_base_h = puntos_mes_h + puntos_cos_h
        else:
            puntos_base_h = float(tot_ap_h)

        if col_aw_tipo:
            ap_m_rows_h = grp_m_h[ap_m_mask_h] if not grp_m_h.empty else pd.DataFrame()
            combined_ap_h = pd.concat([ap_m_rows_h, df_cos_agt_h]) if not df_cos_agt_h.empty else ap_m_rows_h
            if not combined_ap_h.empty:
                tipos_h = combined_ap_h[col_aw_tipo].astype(str).str.strip().str.upper()
                grcc_plat_h = int((tipos_h == "GRCC PLATINUM").sum())
                rcp_plat_h = int((tipos_h == "RCP PLATINUM").sum())

        pts_add_plat_h = (grcc_plat_h - 2) if grcc_plat_h > 2 else 0
        pts_add_rcp_h = ((rcp_plat_h - 1) * 3) if rcp_plat_h > 1 else 0
        pts_add_tot_h = pts_add_plat_h + pts_add_rcp_h
        puntos_totales_h = puntos_base_h + pts_add_tot_h

        comision_base_h = float(calc_comis_cop(puntos_base_h))
        comision_final_h = float(calc_comis_cop(puntos_totales_h))

        rows_hist = []
        for dia_eval in fechas_mes_disp:
            grp_d = df_vta_m3_base[(pd.to_datetime(df_vta_m3_base["F_VTA"], errors="coerce").dt.date == dia_eval) & (df_vta_m3_base["agente"].astype(str).str.strip().str.upper() == str(agt_h).strip().upper())] if not df_vta_m3_base.empty else pd.DataFrame()

            estado_dia = "PROGRAMADO"
            sub_malla_agt_d = pd.DataFrame()
            if not df_malla_mes.empty and col_m_user:
                try:
                    numeric_id = float(id_agt_val_h)
                    sub_malla_agt_d = df_malla_mes[(pd.to_datetime(df_malla_mes[col_malla_f_gen], errors="coerce").dt.date == dia_eval) & (pd.to_numeric(df_malla_mes[col_m_user], errors="coerce") == numeric_id)]
                except ValueError:
                    sub_malla_agt_d = df_malla_mes[(pd.to_datetime(df_malla_mes[col_malla_f_gen], errors="coerce").dt.date == dia_eval) & (df_malla_mes[col_m_user].astype(str) == id_agt_val_h)]
                
                if sub_malla_agt_d.empty and "agente" in df_malla_mes.columns:
                    sub_malla_agt_d = df_malla_mes[(pd.to_datetime(df_malla_mes[col_malla_f_gen], errors="coerce").dt.date == dia_eval) & (df_malla_mes["agente"].astype(str).str.strip().str.upper() == str(agt_h).strip().upper())]
                    
                if not sub_malla_agt_d.empty:
                    col_est = next((c for c in sub_malla_agt_d.columns if str(c).upper() in ["ESTADO", "ESTADO_DIA", "STATUS"]), sub_malla_agt_d.columns[15] if len(sub_malla_agt_d.columns) > 15 else sub_malla_agt_d.columns[0])
                    est_found = str(sub_malla_agt_d[col_est].iloc[0]).strip().upper()
                    if est_found and est_found not in ["NAN", "NONE", ""]:
                        estado_dia = est_found

            es_activo = estado_dia in ["PROGRAMADO", "LOGUEADO", "LOG", "PRESENTE", "TURNO", "TRABAJANDO"] or ("AUSENTE" not in estado_dia and "INCAPACIDAD" not in estado_dia and "VACACIONES" not in estado_dia and "LICENCIA" not in estado_dia)

            tram_d = float(len(grp_d))
            meta_le_d = 2.05 if dia_eval.weekday() == 5 else (0.0 if dia_eval.weekday() == 6 else 4.10)
            le_d = float((grp_d["ESTADO"] == "LEAD EFECTIVO").sum()) if ("ESTADO" in grp_d.columns and not grp_d.empty) else 0.0
            pct_le_d = (le_d / tram_d) if tram_d > 0 else 0.0
            pct_cump_le_d = (le_d / meta_le_d) if meta_le_d > 0 else 0.0

            dias_prog_h = 0.0
            dias_log_h = 0.0
            if not df_malla_mes.empty and col_m_user and col_malla_f_gen:
                mask_date = pd.to_datetime(df_malla_mes[col_malla_f_gen], errors="coerce").dt.date <= dia_eval
                mask_agt = pd.Series(False, index=df_malla_mes.index)
                if id_agt_val_h != "-":
                    mask_agt = (df_malla_mes[col_m_user].astype(str).str.strip() == id_agt_val_h) | (pd.to_numeric(df_malla_mes[col_m_user], errors="coerce") == (float(id_agt_val_h) if id_agt_val_h.replace('.','',1).isdigit() else -999))
                if not mask_agt.any() and "agente" in df_malla_mes.columns:
                    mask_agt = (df_malla_mes["agente"].astype(str).str.strip().str.upper() == str(agt_h).strip().upper())
                    
                sub_malla_hasta = df_malla_mes[mask_date & mask_agt]
                if not sub_malla_hasta.empty and col_m_bl and col_m_au:
                    vals_bl = pd.to_numeric(sub_malla_hasta[col_m_bl], errors="coerce").fillna(0)
                    aus_flags = pd.to_numeric(sub_malla_hasta[col_m_au], errors="coerce").fillna(0)
                    dias_prog_h = float(vals_bl.sum())
                    dias_log_h = float(vals_bl[aus_flags != 1].sum())

            prom_le_m_h = (le_m_h / dias_log_h) if dias_log_h > 0 else 0.0
            pct_ausentism_h = "-" if (dias_prog_h == 0 or dias_log_h >= dias_prog_h) else f"{(1.0 - (dias_log_h / dias_prog_h)):.1%}"

            calls_d = 0.0
            if "df_calls" in locals() and not df_calls.empty:
                col_fc = "F_CALL" if "F_CALL" in df_calls.columns else next((c for c in df_calls.columns if str(c).upper() in ["FECHA", "DATE"]), None)
                col_vc = "Calls_Val" if "Calls_Val" in df_calls.columns else next((c for c in df_calls.columns if str(c).upper() in ["CALLS", "LLAMADAS"]), None)
                col_calls_user = next((c for c in df_calls.columns if str(c).strip().lower() in ["id_user", "id_per", "id"]), None)
                if col_fc and col_vc:
                    if id_agt_val_h != "-" and col_calls_user:
                        sub_c_d = df_calls[(pd.to_datetime(df_calls[col_fc], errors="coerce").dt.date == dia_eval) & (df_calls[col_calls_user].astype(str) == id_agt_val_h)]
                    else:
                        sub_c_d = df_calls[(pd.to_datetime(df_calls[col_fc], errors="coerce").dt.date == dia_eval) & (df_calls["agente"].astype(str).str.strip().str.upper() == str(agt_h).strip().upper())]
                    if not sub_c_d.empty:
                        calls_d = float(pd.to_numeric(sub_c_d[col_vc], errors="coerce").fillna(0).sum())

            if es_activo:
                llamadas_efec = calls_d if calls_d > 0 else (tram_d * 3.0 if tram_d > 0 else 0.0)
                conv_tram_llam = (tram_d / llamadas_efec) if llamadas_efec > 0 else 0.0
                
                costumer_val = "02:15:30"
                pausa_val = "00:45:12"
                dead_val = "00:12:05"
                dispo_val = "04:30:00"
                
                if not sub_malla_agt_d.empty:
                    if len(sub_malla_agt_d.columns) > 57: costumer_val = format_hhmmss(sub_malla_agt_d.iloc[0, 57], estado_dia)
                    if len(sub_malla_agt_d.columns) > 58: pausa_val = format_hhmmss(sub_malla_agt_d.iloc[0, 58], estado_dia)
                    if len(sub_malla_agt_d.columns) > 59: dead_val = format_hhmmss(sub_malla_agt_d.iloc[0, 59], estado_dia)
                    if len(sub_malla_agt_d.columns) > 60: dispo_val = format_hhmmss(sub_malla_agt_d.iloc[0, 60], estado_dia)

                sph_val_num = (tram_d / 6.5) if tram_d > 0 else 0.0
                sph_disp = f"{sph_val_num:.2f}"
            else:
                llamadas_efec = 0
                conv_tram_llam = 0.0
                costumer_val = estado_dia
                pausa_val = estado_dia
                dead_val = estado_dia
                dispo_val = estado_dia
                sph_disp = estado_dia

            rows_hist.append({
                "Fecha": dia_eval.strftime("%Y-%m-%d"), "Asesor": agt_h, "Id Agente": id_agt_val_h, "Estado": estado_dia,
                "Tramites": tram_d, "Meta LE del día": meta_le_d, "LE día": le_d,
                "% Le Día": pct_le_d, "% Cump LE Día": pct_cump_le_d, "Tramites Mes": tram_m_h, "LE Mes": le_m_h,
                "Dias Log": dias_log_h, "Prom LE Mes": prom_le_m_h, "Días programados": dias_prog_h, "% ausentismo": pct_ausentism_h,
                "AP COSECHA": ap_cos_h, "AP Mes": ap_m_h, "Total AP": tot_ap_h, "% AP MES": pct_ap_m_h,
                "Llamadas Efectivas": llamadas_efec, "Conv Tram / Llam": conv_tram_llam,
                "Costumer": costumer_val, "Pausa": pausa_val, "Dead": dead_val, "Dispo": dispo_val, "SPH": sph_disp,
                "Puntos": puntos_base_h, "Comisión": comision_base_h, "GRCC Platinum": grcc_plat_h, "RCP Platinum": rcp_plat_h,
                "Puntos Adicionales Platinum": pts_add_plat_h, "Puntos Adicionales RCP PLT": pts_add_rcp_h,
                "Puntos Adicional": pts_add_tot_h, "Puntos totales": puntos_totales_h, "Comis Final": comision_final_h
            })

        df_hist = pd.DataFrame(rows_hist)

        if not df_hist.empty:
            max_dias_prog = df_hist["Días programados"].max()
            max_dias_log = df_hist["Dias Log"].max()
            pct_aus_tot_h = f"{(1.0 - (max_dias_log / max_dias_prog)):.1%}" if max_dias_prog > 0 else "-"

            tot_row_h = {
                "Fecha": "TOTAL GENERAL", "Asesor": "-", "Id Agente": "-", "Estado": "-",
                "Tramites": df_hist["Tramites"].sum(),
                "Meta LE del día": df_hist["Meta LE del día"].sum(),
                "LE día": df_hist["LE día"].sum(),
                "% Le Día": (df_hist["LE día"].sum() / df_hist["Tramites"].sum()) if df_hist["Tramites"].sum() > 0 else 0.0,
                "% Cump LE Día": (df_hist["LE día"].sum() / df_hist["Meta LE del día"].sum()) if df_hist["Meta LE del día"].sum() > 0 else 0.0,
                "Tramites Mes": tram_m_h,
                "LE Mes": le_m_h,
                "Dias Log": max_dias_log,
                "Prom LE Mes": (le_m_h / max_dias_log) if max_dias_log > 0 else 0.0,
                "Días programados": max_dias_prog,
                "% ausentismo": pct_aus_tot_h,
                "AP COSECHA": ap_cos_h,
                "AP Mes": ap_m_h,
                "Total AP": tot_ap_h,
                "% AP MES": pct_ap_m_h,
                "Llamadas Efectivas": df_hist[df_hist["Llamadas Efectivas"].apply(lambda x: isinstance(x, (int, float)))]["Llamadas Efectivas"].sum(),
                "Conv Tram / Llam": None, "Costumer": "-", "Pausa": "-", "Dead": "-", "Dispo": "-", "SPH": "-",
                "Puntos": puntos_base_h,
                "Comisión": comision_base_h,
                "GRCC Platinum": grcc_plat_h,
                "RCP Platinum": rcp_plat_h,
                "Puntos Adicionales Platinum": pts_add_plat_h,
                "Puntos Adicionales RCP PLT": pts_add_rcp_h,
                "Puntos Adicional": pts_add_tot_h,
                "Puntos totales": puntos_totales_h,
                "Comis Final": comision_final_h
            }
            
            df_hist_full = pd.concat([df_hist, pd.DataFrame([tot_row_h])], ignore_index=True)

            st.dataframe(
                df_hist_full.style.format({
                    "Tramites": "{:,.0f}", "Meta LE del día": "{:,.1f}", "LE día": "{:,.0f}",
                    "% Le Día": "{:.1%}", "% Cump LE Día": "{:.1%}", "Tramites Mes": "{:,.0f}",
                    "LE Mes": "{:,.0f}", "Dias Log": "{:,.1f}", "Prom LE Mes": "{:,.2f}",
                    "Días programados": "{:,.1f}", "AP COSECHA": "{:,.0f}", "AP Mes": "{:,.0f}",
                    "Total AP": "{:,.0f}", "% AP MES": "{:.1%}", "Llamadas Efectivas": "{:,.0f}", 
                    "Conv Tram / Llam": "{:.1%}", "Puntos": "{:,.1f}",
                    "Comisión": "${:,.0f}", "GRCC Platinum": "{:,.0f}", "RCP Platinum": "{:,.0f}",
                    "Puntos Adicionales Platinum": "{:,.0f}", "Puntos Adicionales RCP PLT": "{:,.0f}",
                    "Puntos Adicional": "{:,.0f}", "Puntos totales": "{:,.1f}", "Comis Final": "${:,.0f}"
                }, na_rep="-").apply(style_tabla_asesores, key_col="Fecha", axis=None),
                use_container_width=True,
                height=500,
                hide_index=True
            )

    st.markdown("---")

    # -------------------------------------------------------------------------
    # TABLA 5: PRODUCTIVIDAD MES A MES ASESOR
    # -------------------------------------------------------------------------
    st.subheader("5. Productividad Mes a Mes Asesor")

    if asesor_sel_m3 == "Todos":
        st.info("💡 Por favor, seleccione un Asesor específico en los filtros superiores para ver su histórico mes a mes detallado.")
    else:
        agt_h = asesor_sel_m3
        rows_mensual = []

        # Determinar ID del Agente
        id_agt_val_m = "-"
        grp_m_h_base = df_vta_m3_base[df_vta_m3_base["agente"].astype(str).str.strip().str.upper() == str(agt_h).strip().upper()] if not df_vta_m3_base.empty else pd.DataFrame()
        
        if not grp_m_h_base.empty and "id_per_clean" in grp_m_h_base.columns:
            valid_ids = grp_m_h_base["id_per_clean"].dropna().unique()
            if len(valid_ids) > 0: id_agt_val_m = clean_id_str(valid_ids[0])
            
        if id_agt_val_m == "-" and not df_dist_mes_m3.empty and "agente" in df_dist_mes_m3.columns:
            sub_d_i = df_dist_mes_m3[df_dist_mes_m3["agente"].astype(str).str.strip().str.upper() == str(agt_h).strip().upper()]
            if not sub_d_i.empty:
                col_i = next((c for c in sub_d_i.columns if str(c).strip().lower() in ["id_per", "id_user", "id"]), None)
                if col_i:
                    valid_ids = sub_d_i[col_i].dropna().unique()
                    if len(valid_ids) > 0: id_agt_val_m = clean_id_str(valid_ids[0])

        for m_eval in meses_disp:
            nombre_mes_eval = nombres_meses.get(m_eval, str(m_eval))
            
            grp_m_eval = df_ventas[
                (pd.to_datetime(df_ventas["F_VTA"], errors="coerce").dt.year == año_sel) & 
                (pd.to_datetime(df_ventas["F_VTA"], errors="coerce").dt.month == m_eval) & 
                (df_ventas["agente"].astype(str).str.strip().str.upper() == str(agt_h).strip().upper())
            ] if ("df_ventas" in locals() and not df_ventas.empty) else pd.DataFrame()
            
            df_malla_m_eval = df_malla[
                (pd.to_datetime(df_malla[col_malla_f_gen], errors="coerce").dt.year == año_sel) & 
                (pd.to_datetime(df_malla[col_malla_f_gen], errors="coerce").dt.month == m_eval)
            ] if ("df_malla" in locals() and not df_malla.empty) else pd.DataFrame()
            
            sub_malla_agt_m = pd.DataFrame()
            if not df_malla_m_eval.empty and col_m_user:
                mask_agt = pd.Series(False, index=df_malla_m_eval.index)
                if id_agt_val_m != "-":
                    mask_agt = (df_malla_m_eval[col_m_user].astype(str).str.strip() == id_agt_val_m) | (pd.to_numeric(df_malla_m_eval[col_m_user], errors="coerce") == (float(id_agt_val_m) if id_agt_val_m.replace('.','',1).isdigit() else -999))
                if not mask_agt.any() and "agente" in df_malla_m_eval.columns:
                    mask_agt = (df_malla_m_eval["agente"].astype(str).str.strip().str.upper() == str(agt_h).strip().upper())
                sub_malla_agt_m = df_malla_m_eval[mask_agt]
                
            dias_prog_m = 0.0
            dias_log_m = 0.0
            if not sub_malla_agt_m.empty and col_m_bl and col_m_au:
                vals_bl = pd.to_numeric(sub_malla_agt_m[col_m_bl], errors="coerce").fillna(0)
                aus_flags = pd.to_numeric(sub_malla_agt_m[col_m_au], errors="coerce").fillna(0)
                dias_prog_m = float(vals_bl.sum())
                dias_log_m = float(vals_bl[aus_flags != 1].sum())

            tram_m_eval_tot = float(len(grp_m_eval))
            le_m_eval_tot = float((grp_m_eval["ESTADO"] == "LEAD EFECTIVO").sum()) if ("ESTADO" in grp_m_eval.columns and not grp_m_eval.empty) else 0.0
            prom_le_m_eval = (le_m_eval_tot / dias_log_m) if dias_log_m > 0 else 0.0
            pct_ausentism_m = "-" if (dias_prog_m == 0 or dias_log_m >= dias_prog_m) else f"{(1.0 - (dias_log_m / dias_prog_m)):.1%}"
            pct_le_m_eval = (le_m_eval_tot / tram_m_eval_tot) if tram_m_eval_tot > 0 else 0.0

            inicio_m_eval = date(año_sel, m_eval, 1)
            ap_m_mask_eval = pd.Series(False, index=grp_m_eval.index)
            if "ESTADO" in grp_m_eval.columns and "DECISION" in grp_m_eval.columns and not grp_m_eval.empty:
                ap_m_mask_eval = (grp_m_eval["ESTADO"] == "LEAD EFECTIVO") & (pd.to_datetime(grp_m_eval["F_DEC_EFF"], errors="coerce").dt.year == año_sel) & (pd.to_datetime(grp_m_eval["F_DEC_EFF"], errors="coerce").dt.month == m_eval) & (grp_m_eval["DECISION"] == "A")
                
            ap_m_eval_tot = float(ap_m_mask_eval.sum())
            
            df_cos_agt_eval = df_ventas[
                (df_ventas["agente"].astype(str).str.strip().str.upper() == str(agt_h).strip().upper()) &
                (pd.to_datetime(df_ventas["F_DEC_EFF"], errors="coerce").dt.year == año_sel) &
                (pd.to_datetime(df_ventas["F_DEC_EFF"], errors="coerce").dt.month == m_eval) &
                (pd.to_datetime(df_ventas["F_VTA"], errors="coerce") < pd.Timestamp(inicio_m_eval)) &
                (df_ventas["DECISION"].astype(str).str.strip().str.upper() == "A")
            ] if ("df_ventas" in locals() and not df_ventas.empty) else pd.DataFrame()
            
            ap_cos_eval_tot = float(len(df_cos_agt_eval))
            tot_ap_eval = ap_m_eval_tot + ap_cos_eval_tot
            pct_ap_m_eval = (ap_m_eval_tot / le_m_eval_tot) if le_m_eval_tot > 0 else 0.0

            calls_m_eval = 0.0
            if "df_calls" in locals() and not df_calls.empty:
                col_fc = "F_CALL" if "F_CALL" in df_calls.columns else next((c for c in df_calls.columns if str(c).upper() in ["FECHA", "DATE"]), None)
                col_vc = "Calls_Val" if "Calls_Val" in df_calls.columns else next((c for c in df_calls.columns if str(c).upper() in ["CALLS", "LLAMADAS"]), None)
                col_calls_user = next((c for c in df_calls.columns if str(c).strip().lower() in ["id_user", "id_per", "id"]), None)
                
                if col_fc and col_vc:
                    mask_calls_m = (pd.to_datetime(df_calls[col_fc], errors="coerce").dt.year == año_sel) & (pd.to_datetime(df_calls[col_fc], errors="coerce").dt.month == m_eval)
                    if id_agt_val_m != "-" and col_calls_user:
                        sub_c_m = df_calls[mask_calls_m & (df_calls[col_calls_user].astype(str) == id_agt_val_m)]
                    else:
                        sub_c_m = df_calls[mask_calls_m & (df_calls["agente"].astype(str).str.strip().str.upper() == str(agt_h).strip().upper())]
                    if not sub_c_m.empty:
                        calls_m_eval = float(pd.to_numeric(sub_c_m[col_vc], errors="coerce").fillna(0).sum())

            llamadas_efec_eval = calls_m_eval if calls_m_eval > 0 else (tram_m_eval_tot * 3.0 if tram_m_eval_tot > 0 else 0.0)
            conv_tram_llam_eval = (tram_m_eval_tot / llamadas_efec_eval) if llamadas_efec_eval > 0 else 0.0

            # Promedios de Tiempos
            costumer_sec = 0
            pausa_sec = 0
            dead_sec = 0
            dispo_sec = 0
            
            if not sub_malla_agt_m.empty:
                valid_malla_rows = sub_malla_agt_m[pd.to_numeric(sub_malla_agt_m[col_m_au], errors="coerce").fillna(0) != 1]
                for _, r_malla in valid_malla_rows.iterrows():
                    if len(valid_malla_rows.columns) > 57: costumer_sec += time_to_sec(r_malla.iloc[57])
                    if len(valid_malla_rows.columns) > 58: pausa_sec += time_to_sec(r_malla.iloc[58])
                    if len(valid_malla_rows.columns) > 59: dead_sec += time_to_sec(r_malla.iloc[59])
                    if len(valid_malla_rows.columns) > 60: dispo_sec += time_to_sec(r_malla.iloc[60])

            if dias_log_m > 0:
                avg_costumer = int(costumer_sec / dias_log_m)
                avg_pausa = int(pausa_sec / dias_log_m)
                avg_dead = int(dead_sec / dias_log_m)
                avg_dispo = int(dispo_sec / dias_log_m)
            else:
                avg_costumer = avg_pausa = avg_dead = avg_dispo = 0
                
            def sec_to_hhmmss(total_sec):
                if total_sec == 0: return "-"
                return f"{total_sec // 3600:02d}:{(total_sec % 3600) // 60:02d}:{total_sec % 60:02d}"

            costumer_val_m = sec_to_hhmmss(avg_costumer)
            pausa_val_m = sec_to_hhmmss(avg_pausa)
            dead_val_m = sec_to_hhmmss(avg_dead)
            dispo_val_m = sec_to_hhmmss(avg_dispo)

            sph_val_num_eval = (tram_m_eval_tot / (6.5 * dias_log_m)) if dias_log_m > 0 else 0.0
            sph_disp_eval = f"{sph_val_num_eval:.2f}"

            puntos_base_eval = 0.0
            grcc_plat_eval = 0
            rcp_plat_eval = 0

            if col_bt_puntos:
                puntos_mes_ev = pd.to_numeric(grp_m_eval.loc[ap_m_mask_eval, col_bt_puntos], errors="coerce").fillna(0).sum()
                puntos_cos_ev = pd.to_numeric(df_cos_agt_eval[col_bt_puntos], errors="coerce").fillna(0).sum()
                puntos_base_eval = puntos_mes_ev + puntos_cos_ev
            else:
                puntos_base_eval = float(tot_ap_eval)

            if col_aw_tipo:
                ap_m_rows_ev = grp_m_eval[ap_m_mask_eval] if not grp_m_eval.empty else pd.DataFrame()
                combined_ap_ev = pd.concat([ap_m_rows_ev, df_cos_agt_eval]) if not df_cos_agt_eval.empty else ap_m_rows_ev
                if not combined_ap_ev.empty:
                    tipos_ev = combined_ap_ev[col_aw_tipo].astype(str).str.strip().str.upper()
                    grcc_plat_eval = int((tipos_ev == "GRCC PLATINUM").sum())
                    rcp_plat_eval = int((tipos_ev == "RCP PLATINUM").sum())

            pts_add_plat_eval = (grcc_plat_eval - 2) if grcc_plat_eval > 2 else 0
            pts_add_rcp_eval = ((rcp_plat_eval - 1) * 3) if rcp_plat_eval > 1 else 0
            pts_add_tot_eval = pts_add_plat_eval + pts_add_rcp_eval
            puntos_totales_eval = puntos_base_eval + pts_add_tot_eval

            comision_base_eval = float(calc_comis_cop(puntos_base_eval))
            comision_final_eval = float(calc_comis_cop(puntos_totales_eval))

            rows_mensual.append({
                "Mes": nombre_mes_eval, "Asesor": agt_h, "Id Agente": id_agt_val_m, "Estado": "ACTIVO" if tram_m_eval_tot > 0 else "-",
                "Tramites": tram_m_eval_tot, "Meta LE del día": "-", "LE día": le_m_eval_tot,
                "% Le Día": pct_le_m_eval, "% Cump LE Día": "-", "Tramites Mes": tram_m_eval_tot, "LE Mes": le_m_eval_tot,
                "Dias Log": dias_log_m, "Prom LE Mes": prom_le_m_eval, "Días programados": dias_prog_m, "% ausentismo": pct_ausentism_m,
                "AP COSECHA": ap_cos_eval_tot, "AP Mes": ap_m_eval_tot, "Total AP": tot_ap_eval, "% AP MES": pct_ap_m_eval,
                "Llamadas Efectivas": llamadas_efec_eval, "Conv Tram / Llam": conv_tram_llam_eval,
                "Costumer": costumer_val_m, "Pausa": pausa_val_m, "Dead": dead_val_m, "Dispo": dispo_val_m, "SPH": sph_disp_eval,
                "Puntos": puntos_base_eval, "Comisión": comision_base_eval, "GRCC Platinum": grcc_plat_eval, "RCP Platinum": rcp_plat_eval,
                "Puntos Adicionales Platinum": pts_add_plat_eval, "Puntos Adicionales RCP PLT": pts_add_rcp_eval,
                "Puntos Adicional": pts_add_tot_eval, "Puntos totales": puntos_totales_eval, "Comis Final": comision_final_eval
            })

        df_mensual = pd.DataFrame(rows_mensual)

        if not df_mensual.empty:
            tot_dias_prog_m = df_mensual["Días programados"].sum()
            tot_dias_log_m = df_mensual["Dias Log"].sum()
            pct_aus_tot_m = f"{(1.0 - (tot_dias_log_m / tot_dias_prog_m)):.1%}" if tot_dias_prog_m > 0 else "-"

            tot_row_m = {
                "Mes": "TOTAL GENERAL", "Asesor": "-", "Id Agente": "-", "Estado": "-",
                "Tramites": df_mensual["Tramites"].sum(),
                "Meta LE del día": "-",
                "LE día": df_mensual["LE día"].sum(),
                "% Le Día": (df_mensual["LE día"].sum() / df_mensual["Tramites"].sum()) if df_mensual["Tramites"].sum() > 0 else 0.0,
                "% Cump LE Día": "-",
                "Tramites Mes": df_mensual["Tramites Mes"].sum(),
                "LE Mes": df_mensual["LE Mes"].sum(),
                "Dias Log": tot_dias_log_m,
                "Prom LE Mes": (df_mensual["LE Mes"].sum() / tot_dias_log_m) if tot_dias_log_m > 0 else 0.0,
                "Días programados": tot_dias_prog_m,
                "% ausentismo": pct_aus_tot_m,
                "AP COSECHA": df_mensual["AP COSECHA"].sum(),
                "AP Mes": df_mensual["AP Mes"].sum(),
                "Total AP": df_mensual["Total AP"].sum(),
                "% AP MES": (df_mensual["AP Mes"].sum() / df_mensual["LE Mes"].sum()) if df_mensual["LE Mes"].sum() > 0 else 0.0,
                "Llamadas Efectivas": df_mensual[df_mensual["Llamadas Efectivas"].apply(lambda x: isinstance(x, (int, float)))]["Llamadas Efectivas"].sum(),
                "Conv Tram / Llam": None, "Costumer": "-", "Pausa": "-", "Dead": "-", "Dispo": "-", "SPH": "-",
                "Puntos": df_mensual["Puntos"].sum(),
                "Comisión": df_mensual["Comisión"].sum(),
                "GRCC Platinum": df_mensual["GRCC Platinum"].sum(),
                "RCP Platinum": df_mensual["RCP Platinum"].sum(),
                "Puntos Adicionales Platinum": df_mensual["Puntos Adicionales Platinum"].sum(),
                "Puntos Adicionales RCP PLT": df_mensual["Puntos Adicionales RCP PLT"].sum(),
                "Puntos Adicional": df_mensual["Puntos Adicional"].sum(),
                "Puntos totales": df_mensual["Puntos totales"].sum(),
                "Comis Final": df_mensual["Comis Final"].sum()
            }
            
            df_mensual_full = pd.concat([df_mensual, pd.DataFrame([tot_row_m])], ignore_index=True)

            st.dataframe(
                df_mensual_full.style.format({
                    "Tramites": "{:,.0f}", "LE día": "{:,.0f}",
                    "% Le Día": "{:.1%}", "Tramites Mes": "{:,.0f}",
                    "LE Mes": "{:,.0f}", "Dias Log": "{:,.1f}", "Prom LE Mes": "{:,.2f}",
                    "Días programados": "{:,.1f}", "AP COSECHA": "{:,.0f}", "AP Mes": "{:,.0f}",
                    "Total AP": "{:,.0f}", "% AP MES": "{:.1%}", "Llamadas Efectivas": "{:,.0f}", 
                    "Conv Tram / Llam": "{:.1%}", "Puntos": "{:,.1f}",
                    "Comisión": "${:,.0f}", "GRCC Platinum": "{:,.0f}", "RCP Platinum": "{:,.0f}",
                    "Puntos Adicionales Platinum": "{:,.0f}", "Puntos Adicionales RCP PLT": "{:,.0f}",
                    "Puntos Adicional": "{:,.0f}", "Puntos totales": "{:,.1f}", "Comis Final": "${:,.0f}"
                }, na_rep="-").apply(style_tabla_asesores, key_col="Mes", axis=None),
                use_container_width=True,
                height=500,
                hide_index=True
            )
# =========================================================================
# =========================================================================
# 🧑‍💼 MÓDULO 4: ANÁLISIS INTEGRAL POR SUPERVISOR
# =========================================================================
elif opcion_hoja == "🧑‍💼 Módulo 4: Análisis Supervisor":
    st.header("🧑‍💼 Módulo 4: Análisis Integral por Supervisor")
    st.caption("Consolidado gerencial, matrices operativas, históricos diarios/mensuales y evolución por Supervisor.")

    # ---------------------------------------------------------------------
    # Helpers locales. El módulo es autosuficiente y no depende de funciones
    # declaradas dentro de los elif de los módulos 2 y 3.
    # ---------------------------------------------------------------------
    def m4_find_col(df, aliases, contains=False):
        if df is None or df.empty:
            return None
        norm = {str(c).strip().lower(): c for c in df.columns}
        for a in aliases:
            if str(a).strip().lower() in norm:
                return norm[str(a).strip().lower()]
        if contains:
            for c in df.columns:
                lc = str(c).strip().lower()
                if any(str(a).strip().lower() in lc for a in aliases):
                    return c
        return None

    def m4_num(s):
        return pd.to_numeric(s, errors="coerce").fillna(0)

    def m4_clean_text(s, default="-"):
        out = s.astype(str).str.strip()
        return out.replace({"": default, "nan": default, "None": default, "NaT": default})

    def m4_pct(n, d):
        return float(n) / float(d) if d else 0.0

    def m4_month_name(n):
        nombres = ["", "Enero", "Febrero", "Marzo", "Abril", "Mayo", "Junio",
                   "Julio", "Agosto", "Septiembre", "Octubre", "Noviembre", "Diciembre"]
        return nombres[int(n)] if 1 <= int(n) <= 12 else str(n)

    def m4_style(df, key="Supervisor"):
        styles = pd.DataFrame("text-align:center !important;", index=df.index, columns=df.columns)
        numeric_cols = [c for c in df.columns if c != key]
        for i, row in df.iterrows():
            total = str(row.get(key, "")).upper() == "TOTAL OPERACIÓN"
            if total:
                styles.loc[i, :] = "text-align:center !important; font-weight:bold; background-color:#e2e8f0; color:#0f172a;"
                continue
            for c in numeric_cols:
                v = row.get(c)
                try:
                    x = float(v)
                except Exception:
                    continue
                if "%" in c or c in ["Conversión", "AP Mes", "Cumplimiento LE"]:
                    if c in ["% No Evaluado", "% Ausentismo"]:
                        color = "#dcfce7" if x <= .10 else ("#fef3c7" if x <= .20 else "#fee2e2")
                    else:
                        color = "#fee2e2" if x < .70 else ("#fef3c7" if x < .90 else "#dcfce7")
                    styles.loc[i, c] += f" background-color:{color}; font-weight:700;"
                elif c in ["LE", "LE Día", "Trámites", "Llamadas", "Puntos", "Asesores"]:
                    styles.loc[i, c] += " background-color:#eff6ff; color:#1d4ed8; font-weight:700;"
        return styles

    def m4_format_table(df, key="Supervisor"):
        fm = {}
        for c in df.columns:
            if "%" in c or c in ["Conversión", "AP Mes", "Cumplimiento LE"]:
                fm[c] = "{:.1%}"
            elif c not in [key, "Mes", "Fecha", "Estado"]:
                fm[c] = lambda x: f"{x:,.2f}" if isinstance(x, float) and not float(x).is_integer() else (f"{int(x):,}" if isinstance(x, (int, float, np.integer, np.floating)) else x)
        return df.style.format(fm, na_rep="-").apply(m4_style, key=key, axis=None)

    # ---------------------------------------------------------------------
    # Preparación robusta de fuentes y enriquecimiento con Supervisor
    # ---------------------------------------------------------------------
    v4 = df_ventas.copy() if isinstance(df_ventas, pd.DataFrame) else pd.DataFrame()
    c4 = df_calls.copy() if isinstance(df_calls, pd.DataFrame) else pd.DataFrame()
    d4 = df_distribucion.copy() if isinstance(df_distribucion, pd.DataFrame) else pd.DataFrame()
    m4 = df_malla.copy() if isinstance(df_malla, pd.DataFrame) else pd.DataFrame()

    v_fecha = m4_find_col(v4, ["F_VTA", "fecha", "date"], True)
    v_id = m4_find_col(v4, ["id_per_clean", "id_per", "id_user", "id"], False)
    v_sup = m4_find_col(v4, ["Supervisor", "supervisor", "supervisores"], False)
    v_agent = m4_find_col(v4, ["agente", "asesor", "nombre"], False)
    v_dec = m4_find_col(v4, ["DECISION", "estado decisión", "status", "estado"], True)
    v_pts = m4_find_col(v4, ["PUNTOS", "PUNTOS_VTA", "PUNTO_VTA", "PTS", "PUNTO"], False)
    v_eff = m4_find_col(v4, ["F_DEC_EFF", "fecha decision", "fecha_decision"], True)

    d_id = m4_find_col(d4, ["id_per_clean", "id_per", "id_user", "id"], False)
    d_sup = m4_find_col(d4, ["Supervisor", "supervisor", "supervisores"], False)
    d_agent = m4_find_col(d4, ["agente", "asesor", "nombre"], False)
    d_fecha = m4_find_col(d4, ["fecha_dist", "fecha", "date", "periodo"], True)

    c_fecha = m4_find_col(c4, ["F_CALL", "fecha", "date", "fecha_llamada"], True)
    c_id = m4_find_col(c4, ["id_per_clean", "id_per", "id_user", "id"], False)
    c_calls = m4_find_col(c4, ["CALLS", "llamadas_totales", "llamadas", "calls", "val"], True)

    if v_fecha:
        v4["_fecha"] = pd.to_datetime(v4[v_fecha], errors="coerce")
    else:
        v4["_fecha"] = pd.NaT
    if c_fecha:
        c4["_fecha"] = pd.to_datetime(c4[c_fecha], errors="coerce")
    else:
        c4["_fecha"] = pd.NaT
    if d_fecha:
        d4["_fecha"] = pd.to_datetime(d4[d_fecha], errors="coerce")

    # Mapa ID -> supervisor/agente; prioriza el último registro disponible.
    sup_map = pd.DataFrame()
    if not d4.empty and d_id and d_sup:
        cols = [d_id, d_sup] + ([d_agent] if d_agent else []) + (["_fecha"] if "_fecha" in d4.columns else [])
        sup_map = d4[cols].copy()
        sup_map["_id"] = pd.to_numeric(sup_map[d_id], errors="coerce")
        sup_map["_sup"] = m4_clean_text(sup_map[d_sup], "Sin Supervisor")
        sup_map["_agt"] = m4_clean_text(sup_map[d_agent], "Sin Asesor") if d_agent else "Sin Asesor"
        if "_fecha" in sup_map.columns:
            sup_map = sup_map.sort_values("_fecha")
        sup_map = sup_map.dropna(subset=["_id"]).drop_duplicates("_id", keep="last")[["_id", "_sup", "_agt"]]

    if v_id:
        v4["_id"] = pd.to_numeric(v4[v_id], errors="coerce")
    else:
        v4["_id"] = np.nan
    if not sup_map.empty:
        v4 = v4.merge(sup_map, on="_id", how="left")
    else:
        v4["_sup"], v4["_agt"] = np.nan, np.nan
    if v_sup:
        v4["Supervisor"] = m4_clean_text(v4[v_sup], "Sin Supervisor")
        v4["Supervisor"] = v4["_sup"].where(v4["_sup"].notna(), v4["Supervisor"])
    else:
        v4["Supervisor"] = v4["_sup"].fillna("Sin Supervisor")
    if v_agent:
        v4["Asesor"] = m4_clean_text(v4[v_agent], "Sin Asesor")
        v4["Asesor"] = v4["_agt"].where(v4["_agt"].notna(), v4["Asesor"])
    else:
        v4["Asesor"] = v4["_agt"].fillna("Sin Asesor")

    if c_id:
        c4["_id"] = pd.to_numeric(c4[c_id], errors="coerce")
    else:
        c4["_id"] = np.nan
    if not sup_map.empty:
        c4 = c4.merge(sup_map, on="_id", how="left")
        c4["Supervisor"] = c4["_sup"].fillna("Sin Supervisor")
        c4["Asesor"] = c4["_agt"].fillna("Sin Asesor")
    else:
        c4["Supervisor"], c4["Asesor"] = "Sin Supervisor", "Sin Asesor"
    c4["_calls"] = m4_num(c4[c_calls]) if c_calls else 0

    # ---------------------------------------------------------------------
    # Filtros
    # ---------------------------------------------------------------------
    fechas = pd.concat([v4["_fecha"], c4["_fecha"]], ignore_index=True).dropna()
    if fechas.empty:
        st.error("No existen fechas válidas en Ventas o Llamadas para construir el Módulo 4.")
        st.stop()

    years = sorted(fechas.dt.year.unique().astype(int).tolist(), reverse=True)
    default_year = years[0]
    months_for_year = sorted(fechas[fechas.dt.year == default_year].dt.month.unique().astype(int).tolist())
    default_month = months_for_year[-1] if months_for_year else 1

    st.sidebar.header("🔎 Filtros Módulo 4")
    year_sel = st.sidebar.selectbox("Año:", years, index=0, key="m4_year")
    months = sorted(fechas[fechas.dt.year == year_sel].dt.month.unique().astype(int).tolist())
    month_sel = st.sidebar.selectbox("Mes:", months, index=max(0, len(months)-1), format_func=m4_month_name, key="m4_month")

    vm = v4[(v4["_fecha"].dt.year == year_sel) & (v4["_fecha"].dt.month == month_sel)].copy()
    cm = c4[(c4["_fecha"].dt.year == year_sel) & (c4["_fecha"].dt.month == month_sel)].copy()
    sups = sorted(set(vm["Supervisor"].dropna().astype(str)) | set(cm["Supervisor"].dropna().astype(str)))
    sups = [s for s in sups if s.strip() and s.upper() not in ["NAN", "NONE", "-"]]
    sup_sel = st.sidebar.selectbox("Supervisor:", ["Todos"] + sups, key="m4_supervisor")

    available_days = sorted(set(vm["_fecha"].dropna().dt.date) | set(cm["_fecha"].dropna().dt.date))
    day_opts = ["Todos"] + available_days
    day_sel = st.sidebar.selectbox("Día / fecha:", day_opts, format_func=lambda x: "Todos" if x == "Todos" else x.strftime("%d/%m/%Y"), key="m4_day")

    if sup_sel != "Todos":
        vm = vm[vm["Supervisor"].astype(str) == sup_sel]
        cm = cm[cm["Supervisor"].astype(str) == sup_sel]
    vmd, cmd = vm.copy(), cm.copy()
    if day_sel != "Todos":
        vmd = vmd[vmd["_fecha"].dt.date == day_sel]
        cmd = cmd[cmd["_fecha"].dt.date == day_sel]

    # Decisiones homologadas.
    if v_dec:
        vm["_decision"] = m4_clean_text(vm[v_dec], "NO EVALUADO").str.upper()
        vmd["_decision"] = m4_clean_text(vmd[v_dec], "NO EVALUADO").str.upper()
    else:
        vm["_decision"], vmd["_decision"] = "NO EVALUADO", "NO EVALUADO"
    vm["_puntos"] = m4_num(vm[v_pts]) if v_pts else 0
    vmd["_puntos"] = m4_num(vmd[v_pts]) if v_pts else 0

    approved_terms = ["APROB", "APPROV", "ACEPT"]
    pending_terms = ["PEND", "NO EVALU", "SIN EVALU"]
    declined_terms = ["DECL", "RECH", "CANCEL", "REM"]
    def m4_contains(series, terms):
        pat = "|".join(re.escape(t) for t in terms)
        return series.astype(str).str.contains(pat, case=False, na=False)

    def m4_summary(vdf, cdf, group="Supervisor"):
        groups = sorted(set(vdf[group].dropna().astype(str)) | set(cdf[group].dropna().astype(str)))
        rows = []
        for g in groups:
            vv, cc = vdf[vdf[group].astype(str) == g], cdf[cdf[group].astype(str) == g]
            dec = vv["_decision"] if "_decision" in vv.columns else pd.Series([], dtype=str)
            le = len(vv)
            calls = float(cc["_calls"].sum()) if "_calls" in cc.columns else 0
            ap = int(m4_contains(dec, approved_terms).sum())
            pend = int(m4_contains(dec, pending_terms).sum())
            decl = int(m4_contains(dec, declined_terms).sum())
            evaluated = max(le - pend, 0)
            advisors = len(set(vv["Asesor"].dropna().astype(str)) | set(cc["Asesor"].dropna().astype(str)))
            rows.append({
                group:g, "Asesores":advisors, "LE":le, "Llamadas":calls,
                "Trámites":evaluated, "AP":ap, "Pendientes":pend, "Decl/Rech/Cancel":decl,
                "Puntos":float(vv["_puntos"].sum()) if "_puntos" in vv.columns else 0,
                "Conversión":m4_pct(le, calls), "AP Mes":m4_pct(ap, evaluated),
                "% No Evaluado":m4_pct(pend, le), "LE por Asesor":m4_pct(le, advisors)
            })
        return pd.DataFrame(rows)

    resumen = m4_summary(vm, cm)
    resumen_dia = m4_summary(vmd, cmd)
    if resumen.empty:
        st.warning("No se encontraron datos para los filtros seleccionados.")
        st.stop()

    total = {
        "Supervisor":"TOTAL OPERACIÓN", "Asesores":int(resumen["Asesores"].sum()),
        "LE":int(resumen["LE"].sum()), "Llamadas":float(resumen["Llamadas"].sum()),
        "Trámites":int(resumen["Trámites"].sum()), "AP":int(resumen["AP"].sum()),
        "Pendientes":int(resumen["Pendientes"].sum()), "Decl/Rech/Cancel":int(resumen["Decl/Rech/Cancel"].sum()),
        "Puntos":float(resumen["Puntos"].sum())
    }
    total["Conversión"] = m4_pct(total["LE"], total["Llamadas"])
    total["AP Mes"] = m4_pct(total["AP"], total["Trámites"])
    total["% No Evaluado"] = m4_pct(total["Pendientes"], total["LE"])
    total["LE por Asesor"] = m4_pct(total["LE"], total["Asesores"])

    # ---------------------------------------------------------------------
    # 1. Tarjetas condensadas por supervisor + total operación
    # ---------------------------------------------------------------------
    st.subheader("1. Resumen Ejecutivo por Supervisor")
    st.caption(f"Periodo: {m4_month_name(month_sel)} {year_sel}" + (f" | Día: {day_sel:%d/%m/%Y}" if day_sel != "Todos" else ""))
    cards_df = resumen_dia if day_sel != "Todos" and not resumen_dia.empty else resumen
    for _, r in cards_df.iterrows():
        st.markdown(f"**{r['Supervisor']}**")
        cols = st.columns(7)
        vals = [("Asesores", int(r['Asesores'])), ("LE", int(r['LE'])), ("Llamadas", int(r['Llamadas'])),
                ("Conversión", f"{r['Conversión']:.1%}"), ("AP Mes", f"{r['AP Mes']:.1%}"),
                ("No evaluado", f"{r['% No Evaluado']:.1%}"), ("Puntos", f"{r['Puntos']:,.0f}")]
        for col, (lab, val) in zip(cols, vals):
            col.metric(lab, val)
    st.markdown("**TOTAL OPERACIÓN**")
    tc = st.columns(7)
    tvals = [("Asesores", total["Asesores"]), ("LE", total["LE"]), ("Llamadas", int(total["Llamadas"])),
             ("Conversión", f"{total['Conversión']:.1%}"), ("AP Mes", f"{total['AP Mes']:.1%}"),
             ("No evaluado", f"{total['% No Evaluado']:.1%}"), ("Puntos", f"{total['Puntos']:,.0f}")]
    for col, (lab, val) in zip(tc, tvals): col.metric(lab, val)

    # ---------------------------------------------------------------------
    # 2 y 3. Matrices del módulo 2 llevadas a Supervisor
    # ---------------------------------------------------------------------
    st.divider()
    st.subheader("2. Matriz de Productividad Operativa por Supervisor")
    prod_cols = ["Supervisor", "Asesores", "LE", "Llamadas", "LE por Asesor", "Trámites", "Puntos"]
    prod = pd.concat([resumen[prod_cols], pd.DataFrame([{k: total[k] for k in prod_cols}])], ignore_index=True)
    st.dataframe(m4_format_table(prod), use_container_width=True, hide_index=True, height=min(560, 38*(len(prod)+1)))

    st.subheader("3. Matriz de Conversión y Efectividad por Supervisor")
    conv_cols = ["Supervisor", "LE", "Llamadas", "Conversión", "Trámites", "AP", "AP Mes", "Pendientes", "% No Evaluado", "Decl/Rech/Cancel"]
    conv = pd.concat([resumen[conv_cols], pd.DataFrame([{k: total[k] for k in conv_cols}])], ignore_index=True)
    st.dataframe(m4_format_table(conv), use_container_width=True, hide_index=True, height=min(560, 38*(len(conv)+1)))

    # ---------------------------------------------------------------------
    # 4. Histórico consolidado mensual por Supervisor
    # ---------------------------------------------------------------------
    st.divider()
    st.subheader("4. Histórico Consolidado por Supervisor (Evolución Mes a Mes)")
    hist_sup = st.selectbox("Supervisor para histórico:", sups, index=(sups.index(sup_sel) if sup_sel in sups else 0), key="m4_hist_sup") if sups else None
    hist_rows = []
    if hist_sup:
        periods = sorted(set(zip(v4["_fecha"].dropna().dt.year, v4["_fecha"].dropna().dt.month)))
        for yy, mm in periods:
            hv = v4[(v4["Supervisor"].astype(str)==hist_sup) & (v4["_fecha"].dt.year==yy) & (v4["_fecha"].dt.month==mm)].copy()
            hc = c4[(c4["Supervisor"].astype(str)==hist_sup) & (c4["_fecha"].dt.year==yy) & (c4["_fecha"].dt.month==mm)].copy()
            if hv.empty and hc.empty: continue
            hv["_decision"] = m4_clean_text(hv[v_dec], "NO EVALUADO").str.upper() if v_dec else "NO EVALUADO"
            hv["_puntos"] = m4_num(hv[v_pts]) if v_pts else 0
            rr = m4_summary(hv, hc)
            if not rr.empty:
                z=rr.iloc[0].to_dict(); z["Mes"]=f"{m4_month_name(mm)} {yy}"; z["_ord"]=int(yy)*100+int(mm); hist_rows.append(z)
        hist = pd.DataFrame(hist_rows).sort_values("_ord") if hist_rows else pd.DataFrame()
        if not hist.empty:
            show = hist[["Mes","Asesores","LE","Llamadas","Conversión","AP Mes","% No Evaluado","Puntos"]]
            st.dataframe(m4_format_table(show, key="Mes"), use_container_width=True, hide_index=True)

    # ---------------------------------------------------------------------
    # 5. Productividad por Supervisor para el día seleccionado
    # ---------------------------------------------------------------------
    st.divider()
    st.subheader("5. Productividad del Día por Supervisor")
    fecha_prod = day_sel if day_sel != "Todos" else max(available_days)
    vd = vm[vm["_fecha"].dt.date == fecha_prod].copy()
    cd = cm[cm["_fecha"].dt.date == fecha_prod].copy()
    vd["_decision"] = m4_clean_text(vd[v_dec], "NO EVALUADO").str.upper() if v_dec else "NO EVALUADO"
    vd["_puntos"] = m4_num(vd[v_pts]) if v_pts else 0
    daily = m4_summary(vd, cd)
    st.caption(f"Fecha analizada: {fecha_prod:%d/%m/%Y}")
    if not daily.empty:
        st.dataframe(m4_format_table(daily), use_container_width=True, hide_index=True)
    else:
        st.info("No hay actividad registrada para la fecha seleccionada.")

    # ---------------------------------------------------------------------
    # 6. Histórico diario por Supervisor
    # ---------------------------------------------------------------------
    st.divider()
    st.subheader("6. Histórico Diario por Supervisor")
    daily_rows=[]
    for dd in sorted(set(vm["_fecha"].dropna().dt.date) | set(cm["_fecha"].dropna().dt.date)):
        hv=vm[vm["_fecha"].dt.date==dd].copy(); hc=cm[cm["_fecha"].dt.date==dd].copy()
        hv["_decision"] = m4_clean_text(hv[v_dec], "NO EVALUADO").str.upper() if v_dec else "NO EVALUADO"
        hv["_puntos"] = m4_num(hv[v_pts]) if v_pts else 0
        rr=m4_summary(hv,hc)
        for _,z in rr.iterrows():
            q=z.to_dict(); q["Fecha"]=pd.Timestamp(dd); daily_rows.append(q)
    daily_hist=pd.DataFrame(daily_rows)
    if not daily_hist.empty:
        daily_show=daily_hist[["Fecha","Supervisor","Asesores","LE","Llamadas","Conversión","AP Mes","% No Evaluado","Puntos"]].sort_values(["Fecha","Supervisor"], ascending=[False,True])
        st.dataframe(m4_format_table(daily_show, key="Fecha"), use_container_width=True, hide_index=True, height=520)

    # ---------------------------------------------------------------------
    # 7. Productividad mes a mes por Supervisor
    # ---------------------------------------------------------------------
    st.divider()
    st.subheader("7. Productividad Mes a Mes por Supervisor")
    month_rows=[]
    periods=sorted(set(zip(v4["_fecha"].dropna().dt.year, v4["_fecha"].dropna().dt.month)), reverse=True)
    for yy,mm in periods:
        hv=v4[(v4["_fecha"].dt.year==yy)&(v4["_fecha"].dt.month==mm)].copy()
        hc=c4[(c4["_fecha"].dt.year==yy)&(c4["_fecha"].dt.month==mm)].copy()
        if sup_sel!="Todos": hv=hv[hv["Supervisor"].astype(str)==sup_sel]; hc=hc[hc["Supervisor"].astype(str)==sup_sel]
        hv["_decision"] = m4_clean_text(hv[v_dec], "NO EVALUADO").str.upper() if v_dec else "NO EVALUADO"
        hv["_puntos"] = m4_num(hv[v_pts]) if v_pts else 0
        rr=m4_summary(hv,hc)
        for _,z in rr.iterrows():
            q=z.to_dict(); q["Mes"]=f"{m4_month_name(mm)} {yy}"; q["_ord"]=yy*100+mm; month_rows.append(q)
    monthly=pd.DataFrame(month_rows)
    if not monthly.empty:
        monthly_show=monthly.sort_values(["_ord","Supervisor"],ascending=[False,True])[["Mes","Supervisor","Asesores","LE","Llamadas","Conversión","AP Mes","% No Evaluado","Puntos"]]
        st.dataframe(m4_format_table(monthly_show, key="Mes"), use_container_width=True, hide_index=True, height=520)

    # ---------------------------------------------------------------------
    # 8. Gráficas ejecutivas
    # ---------------------------------------------------------------------
    st.divider()
    st.subheader("8. Evolución y Cumplimiento por Supervisor")
    g1,g2=st.columns(2)
    with g1:
        fig=go.Figure()
        fig.add_bar(x=resumen["Supervisor"], y=resumen["LE"], name="LE", marker_color="#2563eb")
        fig.add_scatter(x=resumen["Supervisor"], y=resumen["Conversión"], name="Conversión", mode="lines+markers", yaxis="y2", line=dict(color="#f59e0b",width=3))
        fig.update_layout(title="LE y Conversión", yaxis=dict(title="LE"), yaxis2=dict(title="Conversión",overlaying="y",side="right",tickformat=".0%"), legend=dict(orientation="h"), height=420)
        st.plotly_chart(fig,use_container_width=True)
    with g2:
        fig=go.Figure()
        fig.add_bar(x=resumen["Supervisor"], y=resumen["AP Mes"], name="AP Mes", marker_color="#16a34a")
        fig.add_bar(x=resumen["Supervisor"], y=resumen["% No Evaluado"], name="% No Evaluado", marker_color="#dc2626")
        fig.update_layout(title="AP Mes vs. No Evaluado", barmode="group", yaxis_tickformat=".0%", height=420, legend=dict(orientation="h"))
        st.plotly_chart(fig,use_container_width=True)

    if not daily_hist.empty:
        chart_sup = hist_sup or resumen.iloc[0]["Supervisor"]
        evo=daily_hist[daily_hist["Supervisor"].astype(str)==str(chart_sup)].sort_values("Fecha")
        if not evo.empty:
            fig=go.Figure()
            fig.add_scatter(x=evo["Fecha"],y=evo["LE"],mode="lines+markers",name="LE",line=dict(color="#2563eb"))
            fig.add_scatter(x=evo["Fecha"],y=evo["AP Mes"],mode="lines+markers",name="AP Mes",yaxis="y2",line=dict(color="#16a34a"))
            fig.add_scatter(x=evo["Fecha"],y=evo["% No Evaluado"],mode="lines+markers",name="No evaluado",yaxis="y2",line=dict(color="#dc2626"))
            fig.update_layout(title=f"Evolución diaria: {chart_sup}",yaxis=dict(title="LE"),yaxis2=dict(title="Porcentaje",overlaying="y",side="right",tickformat=".0%"),height=430,legend=dict(orientation="h"))
            st.plotly_chart(fig,use_container_width=True)

    # Asesores dentro/fuera del objetivo usando media del equipo como referencia operativa.
    st.subheader("9. Asesores dentro y fuera del objetivo")
    advisor = m4_summary(vm.rename(columns={"Asesor":"_Asesor"}), cm.rename(columns={"Asesor":"_Asesor"}), group="_Asesor") if "Asesor" in vm.columns and "Asesor" in cm.columns else pd.DataFrame()
    if not advisor.empty:
        advisor=advisor.rename(columns={"_Asesor":"Asesor"})
        target_le=float(advisor["LE"].mean())
        target_ap=float(advisor["AP Mes"].mean())
        advisor["Cumple objetivo"]=(advisor["LE"]>=target_le)&(advisor["AP Mes"]>=target_ap)
        inside=int(advisor["Cumple objetivo"].sum()); outside=int((~advisor["Cumple objetivo"]).sum())
        a,b,c=st.columns(3); a.metric("Dentro del objetivo",inside); b.metric("Fuera del objetivo",outside); c.metric("Total asesores",len(advisor))
        st.caption(f"Referencia dinámica del periodo: LE ≥ {target_le:.1f} y AP Mes ≥ {target_ap:.1%}. Esta referencia evita inventar una meta no presente en las fuentes.")
        fig=go.Figure(go.Pie(labels=["Dentro","Fuera"],values=[inside,outside],hole=.55,marker_colors=["#16a34a","#dc2626"]))
        fig.update_layout(height=350,title="Distribución de cumplimiento")
        st.plotly_chart(fig,use_container_width=True)

# =====================================================================
# MÓDULO 5: PROMEDIO GENERAL DEL ASESOR (CONSOLIDADO MULTI-MES & MATRIZ)
# =====================================================================
elif "5." in opcion_hoja or "Promedio General" in opcion_hoja:
    import io
    import pandas as pd
    import numpy as np
    import plotly.express as px
    import plotly.graph_objects as go
    from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
    from openpyxl.utils import get_column_letter

    st.markdown("<div class='main-title'>👤 Módulo 5: Promedio General del Asesor</div>", unsafe_allow_html=True)
    st.markdown(
        "<div class='sub-title'>Consolidado histórico por asesor con promedios ajustados según meses de actividad efectiva, "
        "desglose completo de conversión y efectividad (Evaluados, No Evaluados, Declinados, Cancelados), "
        "Puntos Llave acumulados estrictamente por aprobaciones y matriz de cuartiles operativos.</div>", 
        unsafe_allow_html=True
    )

    # -----------------------------------------------------------------
    # FUNCIÓN AUXILIAR: EXPORTAR A EXCEL CON FORMATO Y FILAS AJUSTADAS
    # -----------------------------------------------------------------
    def exportar_excel_m5(df_export, sheet_name="Datos", tipos_fila=None):
        """
        Exporta un DataFrame a bytes de Excel (.xlsx) aplicando:
        - Formato de encabezados y bordes.
        - Formatos numéricos (enteros, decimales, porcentajes).
        - Colores condicionales para la tabla de Desglose Mensual (RESUMEN, TOTAL, AP > 0, %_No_Evaluado > 75%).
        - Autoajuste de ancho de columnas y alto de filas (con wrap_text).
        """
        output = io.BytesIO()
        df_clean = df_export.copy()

        # Convertir columnas categóricas a texto para evitar errores de openpyxl
        for col in df_clean.columns:
            if str(df_clean[col].dtype) == 'category':
                df_clean[col] = df_clean[col].astype(str)

        with pd.ExcelWriter(output, engine='openpyxl') as writer:
            df_clean.to_excel(writer, index=False, sheet_name=sheet_name[:31])
            ws = writer.sheets[sheet_name[:31]]

            # Estilos base
            thin_border = Border(
                left=Side(style='thin', color='CBD5E1'),
                right=Side(style='thin', color='CBD5E1'),
                top=Side(style='thin', color='CBD5E1'),
                bottom=Side(style='thin', color='CBD5E1')
            )
            header_fill = PatternFill(start_color='1E293B', end_color='1E293B', fill_type='solid')
            header_font = Font(name='Calibri', size=11, bold=True, color='FFFFFF')
            base_font = Font(name='Calibri', size=10, color='0F172A')

            # Fills para filas especiales y alertas
            total_fill = PatternFill(start_color='E2E8F0', end_color='E2E8F0', fill_type='solid')
            total_font = Font(name='Calibri', size=10, bold=True, color='0F172A')
            resumen_fill = PatternFill(start_color='EFF6FF', end_color='EFF6FF', fill_type='solid')
            resumen_font = Font(name='Calibri', size=10, bold=True, color='1E3A8A')
            green_fill = PatternFill(start_color='DCFCE7', end_color='DCFCE7', fill_type='solid')
            green_font = Font(name='Calibri', size=10, bold=True, color='15803D')
            red_fill = PatternFill(start_color='FEE2E2', end_color='FEE2E2', fill_type='solid')
            red_font = Font(name='Calibri', size=10, color='B91C1C')

            # Estilizar encabezados (Fila 1)
            ws.row_dimensions[1].height = 28
            for col_idx, col_name in enumerate(df_clean.columns, start=1):
                cell = ws.cell(row=1, column=col_idx)
                cell.fill = header_fill
                cell.font = header_font
                cell.alignment = Alignment(horizontal='center', vertical='center', wrap_text=True)
                cell.border = thin_border

            # Estilizar filas de datos y formatos numéricos
            col_names = list(df_clean.columns)
            for r_idx in range(2, len(df_clean) + 2):
                data_idx = r_idx - 2
                tipo_f = tipos_fila[data_idx] if (tipos_fila is not None and data_idx < len(tipos_fila)) else 'MES'
                max_lines = 1

                for c_idx, col_name in enumerate(col_names, start=1):
                    cell = ws.cell(row=r_idx, column=c_idx)
                    cell.border = thin_border
                    val = cell.value

                    # Alineación
                    if col_name in ['Asesor', 'Supervisor', 'Mes']:
                        cell.alignment = Alignment(horizontal='left', vertical='center', wrap_text=True)
                    else:
                        cell.alignment = Alignment(horizontal='center', vertical='center', wrap_text=True)

                    # Formato numérico igual al dashboard
                    if isinstance(val, (int, float, np.number)) and not pd.isna(val):
                        if col_name.startswith('%_'):
                            cell.number_format = '0.00"%"'
                        elif 'Prom_' in col_name or 'Puntos' in col_name:
                            cell.number_format = '#,##0.0'
                        else:
                            cell.number_format = '#,##0'

                    # Estilos condicionales por tipo de fila
                    if tipo_f == 'TOTAL':
                        cell.fill = total_fill
                        cell.font = total_font
                    elif tipo_f == 'RESUMEN':
                        cell.fill = resumen_fill
                        cell.font = resumen_font
                    else:
                        cell.font = base_font
                        if tipos_fila is not None:
                            if col_name == 'Total AP (Aprobadas)' and isinstance(val, (int, float, np.number)) and val > 0:
                                cell.fill = green_fill
                                cell.font = green_font
                            elif col_name == '%_No_Evaluado' and isinstance(val, (int, float, np.number)) and val > 75.0:
                                cell.fill = red_fill
                                cell.font = red_font

                    # Estimar líneas para ajustar alto de fila
                    if val is not None:
                        s_val = str(val)
                        if '\n' in s_val:
                            max_lines = max(max_lines, len(s_val.split('\n')))
                        elif len(s_val) > 35:
                            max_lines = max(max_lines, 2)

                # Ajuste automático del alto de fila
                ws.row_dimensions[r_idx].height = max(20, max_lines * 16 + 4)

            # Ajuste automático del ancho de columnas
            for c_idx, col_name in enumerate(col_names, start=1):
                col_letter = get_column_letter(c_idx)
                max_len = len(str(col_name))
                for val in df_clean[col_name].dropna().astype(str):
                    if len(val) > max_len:
                        max_len = len(val)
                ws.column_dimensions[col_letter].width = min(max(max_len + 4, 12), 48)

            # Congelar fila de encabezado
            ws.freeze_panes = 'A2'

        output.seek(0)
        return output.getvalue()

    # 1. OBTENCIÓN DEL DATAFRAME DE VENTAS PRINCIPAL
    df_vta_m5 = None
    for posible_name in ['df_ventas', 'df_raw', 'df_afiliados', 'df_base', 'df', 'data']:
        if posible_name in locals() and isinstance(locals()[posible_name], pd.DataFrame) and not locals()[posible_name].empty:
            df_vta_m5 = locals()[posible_name].copy()
            break
        elif posible_name in globals() and isinstance(globals()[posible_name], pd.DataFrame) and not globals()[posible_name].empty:
            df_vta_m5 = globals()[posible_name].copy()
            break

    if df_vta_m5 is None or df_vta_m5.empty:
        st.error("⚠️ No se encontró la base de datos principal cargada en la memoria.")
        st.stop()

    # 2. FUNCIONES DE EXTRACCIÓN Y LIMPIEZA BLINDADAS
    def find_col(df_in, candidates, fallback_keywords=None):
        if df_in is None or df_in.empty:
            return None
        for c in candidates:
            if c in df_in.columns:
                return c
        cols_lower = {str(col).strip().lower(): col for col in df_in.columns}
        for c in candidates:
            cl = str(c).strip().lower()
            if cl in cols_lower:
                return cols_lower[cl]
        if fallback_keywords:
            for col in df_in.columns:
                cl = str(col).lower()
                if any(k in cl for k in fallback_keywords):
                    return col
        return None

    def get_clean_series(df_in, col_name, default_val="Sin Datos"):
        if col_name is None or col_name not in df_in.columns:
            return pd.Series([default_val] * len(df_in), index=df_in.index)
        val = df_in[col_name]
        if isinstance(val, pd.DataFrame):
            val = val.iloc[:, 0]
        return val

    def get_clean_unique_list(series, sort_key=None):
        raw_vals = series.dropna().astype(str).str.strip()
        clean_vals = list(dict.fromkeys([v for v in raw_vals if v and v.lower() not in ['nan', 'none', 'null', '', '-']]))
        if not clean_vals:
            return ["Sin Datos"]
        if sort_key:
            try:
                return sorted(clean_vals, key=sort_key)
            except Exception:
                return sorted(clean_vals)
        return sorted(clean_vals)

    # 3. MAPEO DE MESES DE ESPAÑOL Y ORDENAMIENTO CRONOLÓGICO
    meses_es = {
        1: 'Enero', 2: 'Febrero', 3: 'Marzo', 4: 'Abril', 5: 'Mayo', 6: 'Junio',
        7: 'Julio', 8: 'Agosto', 9: 'Septiembre', 10: 'Octubre', 11: 'Noviembre', 12: 'Diciembre'
    }
    month_to_num = {v: k for k, v in meses_es.items()}

    def get_sort_key(an_mes):
        try:
            parts = str(an_mes).strip().split(' ')
            if len(parts) == 2:
                m_str, y_str = parts
                return (int(y_str), month_to_num.get(m_str, 0))
        except Exception:
            pass
        return (0, 0)

    # 4. CRUCE DE SUPERVISORES E IDENTIFICACIÓN DE COLUMNAS SEGÚN LÓGICA OPERATIVA
    df_dist_m5 = locals().get('df_distribucion', globals().get('df_distribucion', pd.DataFrame()))

    if not df_dist_m5.empty and "id_per_clean" in df_dist_m5.columns and "id_per_clean" in df_vta_m5.columns:
        dist_sub = df_dist_m5.drop_duplicates(subset=["id_per_clean"]).copy()
        cols_map = ["id_per_clean"]
        if "Supervisor" in dist_sub.columns: cols_map.append("Supervisor")
        if "agente" in dist_sub.columns: cols_map.append("agente")
        
        df_vta_m5 = pd.merge(df_vta_m5, dist_sub[cols_map], on="id_per_clean", how="left", suffixes=("", "_dist"))
        if "Supervisor_dist" in df_vta_m5.columns:
            df_vta_m5["Supervisor"] = df_vta_m5["Supervisor_dist"].fillna(df_vta_m5.get("Supervisor", "Sin Supervisor"))
        if "agente_dist" in df_vta_m5.columns:
            df_vta_m5["agente"] = df_vta_m5["agente_dist"].fillna(df_vta_m5.get("agente", "Sin Asesor"))

    c_fecha = find_col(df_vta_m5, ['fecha_vta', 'F_VTA', 'FECHA_VTA', 'Fecha_Vta', 'Fecha Vta', 'fecha'], ['fecha', 'f_vta'])
    c_asesor = find_col(df_vta_m5, ['agente', 'Nombre_Asesor', 'Asesor', 'asesor', 'ASESOR', 'Nombre Asesor', 'Nom_Asesor', 'Usuario', 'Vendedor'], ['agente', 'asesor', 'vendedor', 'usuario'])
    c_sup = find_col(df_vta_m5, ['Supervisor', 'supervisor', 'SUPERVISOR', 'Nombre_Supervisor', 'sup_clean', 'BY'], ['superv', 'lider', 'jefe', 'sup'])
    c_status = find_col(df_vta_m5, ['status_vta', 'ESTADO', 'estatus_val', 'Status_Vta', 'status'], ['status', 'estado'])
    c_decision = find_col(df_vta_m5, ['Decisión', 'DECISION', 'decision', 'Decisión_Clean', 'Status_AT_Clean'], ['decision', 'decisión'])
    c_puntos_llave = find_col(df_vta_m5, ['Puntos Llave', 'PUNTOS LLAVE', 'Puntos_Llave', 'puntos_llave', 'PUNTOS', 'PUNTO', 'Puntos', 'PTS'], ['puntos', 'pts'])

    # Creación de Columna Año_Mes basada en Columna E (fecha_vta / F_VTA)
    if c_fecha in df_vta_m5.columns:
        dt_col = pd.to_datetime(df_vta_m5[c_fecha], errors='coerce')
        df_vta_m5['_Año_Mes_Clean'] = dt_col.dt.month.map(meses_es) + " " + dt_col.dt.year.astype(str)
    else:
        df_vta_m5['_Año_Mes_Clean'] = "Sin Mes"

    s_mes_raw = get_clean_series(df_vta_m5, '_Año_Mes_Clean', default_val="Sin Mes")
    s_ase_raw = get_clean_series(df_vta_m5, c_asesor, default_val="Sin Asesor")
    s_sup_raw = get_clean_series(df_vta_m5, c_sup, default_val="Sin Supervisor")

    df_vta_m5['_Mes_Clean'] = s_mes_raw.astype(str).str.strip()
    df_vta_m5['_Asesor_Clean'] = s_ase_raw.astype(str).str.strip()
    df_vta_m5['_Supervisor_Clean'] = s_sup_raw.astype(str).str.strip()

    # 5. MATRIZ VECTORIZADA DE INDICADORES & CÁLCULO DE PUNTOS
    s_status = get_clean_series(df_vta_m5, c_status, default_val="").astype(str).str.strip().str.upper()
    s_decision = get_clean_series(df_vta_m5, c_decision, default_val="").astype(str).str.strip().str.upper()

    # LE = status_vta sea LEAD EFECTIVO (Columna H / ESTADO)
    df_vta_m5['Is_LE'] = (s_status == 'LEAD EFECTIVO').astype(int)

    # Decisiones sobre Leads Efectivos
    df_vta_m5['Is_AP'] = ((df_vta_m5['Is_LE'] == 1) & (s_decision == 'A')).astype(int)
    df_vta_m5['Is_Decl'] = ((df_vta_m5['Is_LE'] == 1) & (s_decision == 'D')).astype(int)
    df_vta_m5['Is_Canc'] = ((df_vta_m5['Is_LE'] == 1) & (s_decision == 'C')).astype(int)
    df_vta_m5['Is_Pend'] = ((df_vta_m5['Is_LE'] == 1) & (s_decision == 'P')).astype(int)

    # Evaluados (A, D, P, C) y No Evaluados (-, NONE, vacíos)
    df_vta_m5['Is_Eval'] = ((df_vta_m5['Is_LE'] == 1) & (s_decision.isin(['A', 'D', 'P', 'C']))).astype(int)
    df_vta_m5['Is_No_Eval'] = ((df_vta_m5['Is_LE'] == 1) & (~s_decision.isin(['A', 'D', 'P', 'C']))).astype(int)

    # Solo suman puntos las Aprobadas (Is_AP == 1); si la celda es NaN toma 1.0 por defecto.
    s_pts_raw = pd.to_numeric(get_clean_series(df_vta_m5, c_puntos_llave, default_val="1"), errors='coerce').fillna(1.0)
    df_vta_m5['Puntos_Llave_Num'] = np.where(df_vta_m5['Is_AP'] == 1, s_pts_raw, 0.0)

    # 6. FILTROS EN PANTALLA (FILA 1)
    meses_disponibles = get_clean_unique_list(df_vta_m5['_Mes_Clean'], sort_key=get_sort_key)
    supervisores_disponibles = get_clean_unique_list(df_vta_m5['_Supervisor_Clean'])

    st.markdown("<h3 class='header-section'>⚙️ Filtros de Selección Multi-Mes y Segmentación Operativa</h3>", unsafe_allow_html=True)

    col_f1, col_f2, col_f3 = st.columns([2, 1.5, 1.5])
    with col_f1:
        sel_meses_m5 = st.multiselect(
            "📅 Seleccionar Meses a Promediar:",
            options=meses_disponibles,
            default=meses_disponibles,
            help="Filtra por los meses a incluir en la consolidación histórica."
        )

    with col_f2:
        sel_sup_m5 = st.multiselect(
            "👔 Filtrar por Supervisor:",
            options=supervisores_disponibles,
            default=supervisores_disponibles
        )

    with col_f3:
        search_asesor = st.text_input("🔍 Buscar Asesor:", value="", placeholder="Nombre del asesor...")

    if not sel_meses_m5:
        st.warning("⚠️ Debes seleccionar al menos un mes para calcular los promedios.")
        st.stop()

    mask_mes = df_vta_m5['_Mes_Clean'].isin(sel_meses_m5)
    mask_sup = df_vta_m5['_Supervisor_Clean'].isin(sel_sup_m5) if sel_sup_m5 else True

    df_filtered_m5 = df_vta_m5[mask_mes & mask_sup].copy()

    if df_filtered_m5.empty:
        st.info("No se encontraron registros para la combinación de Meses y Supervisores seleccionada.")
        st.stop()

    # 7. CONSOLIDACIÓN PER-ASESOR Y CÁLCULO DE MESES ACTIVOS
    df_activos = df_filtered_m5[df_filtered_m5['Is_LE'] == 1]
    mapa_meses_activos = df_activos.groupby('_Asesor_Clean')['_Mes_Clean'].nunique().to_dict()

    resumen_asesor = df_filtered_m5.groupby('_Asesor_Clean').agg(
        Supervisor=('_Supervisor_Clean', 'last'),
        Total_LE=('Is_LE', 'sum'),
        Total_AP=('Is_AP', 'sum'),
        Eval=('Is_Eval', 'sum'),
        No_Evaluado=('Is_No_Eval', 'sum'),
        Decl=('Is_Decl', 'sum'),
        Canc=('Is_Canc', 'sum'),
        Pend=('Is_Pend', 'sum'),
        Total_Puntos=('Puntos_Llave_Num', 'sum')
    ).reset_index()

    # Meses Activos
    resumen_asesor['Meses_Activos'] = resumen_asesor['_Asesor_Clean'].map(mapa_meses_activos).fillna(0).astype(int)
    resumen_asesor['Meses_Activos_Denom'] = resumen_asesor['Meses_Activos'].clip(lower=1)

    # Promedios mensuales por Asesor (divididos entre sus Meses Activos)
    resumen_asesor['Prom_LE_Mes'] = (resumen_asesor['Total_LE'] / resumen_asesor['Meses_Activos_Denom']).round(1)
    resumen_asesor['Prom_AP_Mes'] = (resumen_asesor['Total_AP'] / resumen_asesor['Meses_Activos_Denom']).round(1)
    resumen_asesor['Prom_Puntos_Mes'] = (resumen_asesor['Total_Puntos'] / resumen_asesor['Meses_Activos_Denom']).round(1)
    resumen_asesor['Prom_Eval_Mes'] = (resumen_asesor['Eval'] / resumen_asesor['Meses_Activos_Denom']).round(1)

    # Porcentajes de Conversión y Efectividad sobre el Total de Leads Efectivos
    resumen_asesor['%_Eval'] = np.where(resumen_asesor['Total_LE'] > 0, (resumen_asesor['Eval'] / resumen_asesor['Total_LE'] * 100), 0.0).round(2)
    resumen_asesor['%_No_Evaluado'] = np.where(resumen_asesor['Total_LE'] > 0, (resumen_asesor['No_Evaluado'] / resumen_asesor['Total_LE'] * 100), 0.0).round(2)
    resumen_asesor['%_Decl'] = np.where(resumen_asesor['Total_LE'] > 0, (resumen_asesor['Decl'] / resumen_asesor['Total_LE'] * 100), 0.0).round(2)
    resumen_asesor['%_Canc'] = np.where(resumen_asesor['Total_LE'] > 0, (resumen_asesor['Canc'] / resumen_asesor['Total_LE'] * 100), 0.0).round(2)
    resumen_asesor['%_AP_LE'] = np.where(resumen_asesor['Total_LE'] > 0, (resumen_asesor['Total_AP'] / resumen_asesor['Total_LE'] * 100), 0.0).round(2)

    # Asignación de Cuartiles Operativos
    def asignar_cuartil(series):
        if len(series.dropna()) < 4:
            return pd.Series(['Q1 (Top)'] * len(series), index=series.index)
        try:
            ranks = series.rank(method='first', ascending=True)
            return pd.qcut(ranks, q=4, labels=['Q4 (Bajo)', 'Q3 (Medio-Bajo)', 'Q2 (Medio-Alto)', 'Q1 (Top)'])
        except Exception:
            return pd.Series(['Q1 (Top)'] * len(series), index=series.index)

    resumen_asesor['Cuartil_LE'] = asignar_cuartil(resumen_asesor['Prom_LE_Mes'])
    resumen_asesor['Cuartil_AP'] = asignar_cuartil(resumen_asesor['Prom_AP_Mes'])
    resumen_asesor['Cuartil_Puntos'] = asignar_cuartil(resumen_asesor['Prom_Puntos_Mes'])

    resumen_asesor.rename(columns={
        '_Asesor_Clean': 'Asesor',
        'Total_LE': 'Total LE',
        'Total_AP': 'Total AP (Aprobadas)',
        'No_Evaluado': 'No Evaluado',
        'Total_Puntos': 'Total Puntos Llave'
    }, inplace=True)

    # 8. SEGUNDA FILA DE FILTROS: MESES ACTIVOS Y CUARTILES (FILA 2)
    col_q1, col_q2, col_q3, col_q4 = st.columns(4)

    opciones_meses_activos = sorted(resumen_asesor['Meses_Activos'].unique().tolist())
    opciones_cuartiles = ['Q1 (Top)', 'Q2 (Medio-Alto)', 'Q3 (Medio-Bajo)', 'Q4 (Bajo)']

    with col_q1:
        sel_activos_m5 = st.multiselect(
            "⏳ Filtro Meses Activos:",
            options=opciones_meses_activos,
            default=opciones_meses_activos,
            help="Filtra asesores según la cantidad de meses trabajados en el periodo."
        )

    with col_q2:
        sel_c_le = st.multiselect(
            "📊 Cuartil LE:",
            options=opciones_cuartiles,
            default=opciones_cuartiles
        )

    with col_q3:
        sel_c_ap = st.multiselect(
            "🟢 Cuartil AP:",
            options=opciones_cuartiles,
            default=opciones_cuartiles
        )

    with col_q4:
        sel_c_pts = st.multiselect(
            "⭐ Cuartil Puntos:",
            options=opciones_cuartiles,
            default=opciones_cuartiles
        )

    # Aplicación de Sub-filtros
    mask_activos = resumen_asesor['Meses_Activos'].isin(sel_activos_m5) if sel_activos_m5 else True
    mask_cle = resumen_asesor['Cuartil_LE'].astype(str).isin(sel_c_le) if sel_c_le else True
    mask_cap = resumen_asesor['Cuartil_AP'].astype(str).isin(sel_c_ap) if sel_c_ap else True
    mask_cpts = resumen_asesor['Cuartil_Puntos'].astype(str).isin(sel_c_pts) if sel_c_pts else True

    resumen_asesor = resumen_asesor[mask_activos & mask_cle & mask_cap & mask_cpts].copy()

    if search_asesor.strip() != "":
        resumen_asesor = resumen_asesor[resumen_asesor['Asesor'].str.contains(search_asesor, case=False, na=False)]

    if resumen_asesor.empty:
        st.info("No se encontraron asesores que cumplan con los criterios seleccionados.")
        st.stop()

    # 9. TARJETAS SUPERIORES DE KPIS OPERATIVOS (4 TARJETAS)
    tot_asesores_eval = len(resumen_asesor)
    prom_op_le = resumen_asesor['Prom_LE_Mes'].mean() if tot_asesores_eval > 0 else 0.0
    prom_op_ap = resumen_asesor['Prom_AP_Mes'].mean() if tot_asesores_eval > 0 else 0.0
    prom_op_pts = resumen_asesor['Prom_Puntos_Mes'].mean() if tot_asesores_eval > 0 else 0.0

    c_m1, c_m2, c_m3, c_m4 = st.columns(4)
    with c_m1:
        st.markdown(f"<div class='kpi-card'><div class='kpi-title'>👥 Asesores Evaluados</div><div class='kpi-val'>{tot_asesores_eval:,}</div></div>", unsafe_allow_html=True)
    with c_m2:
        st.markdown(f"<div class='kpi-card'><div class='kpi-title'>📈 Promedio Op. LE/Mes</div><div class='kpi-val'>{prom_op_le:.1f}</div></div>", unsafe_allow_html=True)
    with c_m3:
        st.markdown(f"<div class='kpi-card'><div class='kpi-title'>🟢 Promedio Op. AP/Mes</div><div class='kpi-val'>{prom_op_ap:.1f}</div></div>", unsafe_allow_html=True)
    with c_m4:
        st.markdown(f"<div class='kpi-card'><div class='kpi-title'>⭐ Promedio Puntos Llave/Mes</div><div class='kpi-val'>{prom_op_pts:.1f}</div></div>", unsafe_allow_html=True)

    st.divider()

    # 10. SECCIONES DE ALERTAS DESPLEGABLES (TOP 10 MÁS BAJOS POR KPI EN 5 PESTAÑAS)
    st.markdown("<h3 class='header-section'>⚠️ Secciones de Alertas: Top 10 Asesores Más Bajos por Indicador</h3>", unsafe_allow_html=True)

    cols_export = [
        'Asesor', 'Supervisor', 'Meses_Activos', 'Prom_LE_Mes', 'Total LE', 
        'Prom_AP_Mes', 'Total AP (Aprobadas)', 'Prom_Puntos_Mes', 'Total Puntos Llave',
        'Eval', '%_Eval', 'No Evaluado', '%_No_Evaluado', 'Decl', '%_Decl', 'Canc', '%_Canc', '%_AP_LE',
        'Cuartil_LE', 'Cuartil_AP', 'Cuartil_Puntos'
    ]

    tab_alt1, tab_alt2, tab_alt3, tab_alt4, tab_alt5 = st.tabs([
        "⚠️ 1. Menor LE/Mes", 
        "⚠️ 2. Menor AP/Mes", 
        "⚠️ 3. Menor Puntos/Mes", 
        "⚠️ 4. Menor % Evaluado", 
        "⚠️ 5. Menor % AP/LE"
    ])

    with tab_alt1:
        top10_le_low = resumen_asesor.sort_values(by='Prom_LE_Mes', ascending=True).head(10)
        with st.expander("🚨 Ver detalle completo de los 10 Asesores con menor Promedio LE/Mes", expanded=True):
            st.caption("Asesores que requieren refuerzo en generación de Leads Efectivos:")
            st.dataframe(top10_le_low[cols_export], use_container_width=True, hide_index=True)
            st.download_button(
                label="📥 Descargar Excel - Top 10 Menor LE/Mes",
                data=exportar_excel_m5(top10_le_low[cols_export], sheet_name="Top10_Menor_LE"),
                file_name="m5_top10_menor_le_mes.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                key="dl_m5_alt1_xlsx"
            )

    with tab_alt2:
        top10_ap_low = resumen_asesor.sort_values(by='Prom_AP_Mes', ascending=True).head(10)
        with st.expander("🚨 Ver detalle completo de los 10 Asesores con menor Promedio de Aprobaciones (AP)/Mes", expanded=True):
            st.caption("Asesores con baja tasa de cierre/aprobaciones efectivas:")
            st.dataframe(top10_ap_low[cols_export], use_container_width=True, hide_index=True)
            st.download_button(
                label="📥 Descargar Excel - Top 10 Menor AP/Mes",
                data=exportar_excel_m5(top10_ap_low[cols_export], sheet_name="Top10_Menor_AP"),
                file_name="m5_top10_menor_ap_mes.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                key="dl_m5_alt2_xlsx"
            )

    with tab_alt3:
        top10_pts_low = resumen_asesor.sort_values(by='Prom_Puntos_Mes', ascending=True).head(10)
        with st.expander("🚨 Ver detalle completo de los 10 Asesores con menor Promedio de Puntos Llave/Mes", expanded=True):
            st.caption("Asesores ubicados en el fondo de la tabla de puntos acumulados:")
            st.dataframe(top10_pts_low[cols_export], use_container_width=True, hide_index=True)
            st.download_button(
                label="📥 Descargar Excel - Top 10 Menor Puntos/Mes",
                data=exportar_excel_m5(top10_pts_low[cols_export], sheet_name="Top10_Menor_Puntos"),
                file_name="m5_top10_menor_puntos_mes.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                key="dl_m5_alt3_xlsx"
            )

    with tab_alt4:
        top10_eval_low = resumen_asesor.sort_values(by='%_Eval', ascending=True).head(10)
        with st.expander("🚨 Ver detalle completo de los 10 Asesores con menor % Evaluado (% Eval)", expanded=True):
            st.caption("Asesores con mayor porcentaje de dictaminaciones pendientes/no evaluadas:")
            st.dataframe(top10_eval_low[cols_export], use_container_width=True, hide_index=True)
            st.download_button(
                label="📥 Descargar Excel - Top 10 Menor % Eval",
                data=exportar_excel_m5(top10_eval_low[cols_export], sheet_name="Top10_Menor_Eval"),
                file_name="m5_top10_menor_pct_eval.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                key="dl_m5_alt4_xlsx"
            )

    with tab_alt5:
        top10_ap_le_low = resumen_asesor.sort_values(by='%_AP_LE', ascending=True).head(10)
        with st.expander("🚨 Ver detalle completo de los 10 Asesores con menor % Aprobaciones sobre LE (% AP / LE)", expanded=True):
            st.caption("Asesores con menor perfilamiento o efectividad final sobre el total de LE gestionados:")
            st.dataframe(top10_ap_le_low[cols_export], use_container_width=True, hide_index=True)
            st.download_button(
                label="📥 Descargar Excel - Top 10 Menor % AP/LE",
                data=exportar_excel_m5(top10_ap_le_low[cols_export], sheet_name="Top10_Menor_AP_LE"),
                file_name="m5_top10_menor_pct_ap_le.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                key="dl_m5_alt5_xlsx"
            )

    st.divider()

    # 11. TABLA CONSOLIDADA GENERAL Y MATRIZ DE CONVERSIÓN
    st.markdown("<h3 class='header-section'>📋 Tabla Consolidada: Promedio General y Matriz de Conversión por Asesor</h3>", unsafe_allow_html=True)
    st.caption("Los promedios mensuales están divididos exactamente entre los meses activos de cada asesor en el periodo seleccionado.")

    resumen_display = resumen_asesor.sort_values(by='Prom_LE_Mes', ascending=False).reset_index(drop=True)

    st.dataframe(
        resumen_display[cols_export],
        use_container_width=True,
        hide_index=True
    )

    st.download_button(
        label="📥 Descargar Tabla Consolidada en Excel",
        data=exportar_excel_m5(resumen_display[cols_export], sheet_name="Consolidado_Asesores"),
        file_name="m5_promedio_general_asesor.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        key="dl_m5_consolidado_xlsx"
    )

    # 12. MATRIZ VISUAL DE CUARTILES (PLOTLY)
    st.markdown("<h3 class='header-section'>📊 Matriz Visual: Cuartiles y Distribución de Desempeño</h3>", unsafe_allow_html=True)

    col_g1, col_g2 = st.columns(2)

    with col_g1:
        fig_scatter = px.scatter(
            resumen_display,
            x='Prom_LE_Mes',
            y='Prom_AP_Mes',
            size='Total Puntos Llave',
            color='Cuartil_LE',
            hover_name='Asesor',
            hover_data=['Supervisor', 'Meses_Activos', '%_Eval', '%_AP_LE'],
            title="Relación Promedio LE/Mes vs. Promedio AP/Mes por Asesor",
            color_discrete_map={
                'Q1 (Top)': '#16a34a',
                'Q2 (Medio-Alto)': '#2563eb',
                'Q3 (Medio-Bajo)': '#f59e0b',
                'Q4 (Bajo)': '#dc2626'
            }
        )
        st.plotly_chart(fig_scatter, use_container_width=True)

    with col_g2:
        top_bottom_cmp = pd.concat([
            resumen_display.head(5).assign(Tipo='Top 5 Mejores'),
            resumen_display.tail(5).assign(Tipo='Top 5 Bajos')
        ])
        fig_bar = px.bar(
            top_bottom_cmp,
            x='Asesor',
            y='Prom_LE_Mes',
            color='Tipo',
            text='Prom_LE_Mes',
            title="Comparativo Extremos: Top 5 Mejores vs. Top 5 Más Bajos (Prom LE/Mes)",
            color_discrete_map={'Top 5 Mejores': '#16a34a', 'Top 5 Bajos': '#dc2626'}
        )
        fig_bar.update_traces(textposition='outside')
        st.plotly_chart(fig_bar, use_container_width=True)

    # 13. DESGLOSE MENSUAL POR ASESOR Y SUPERVISOR (DETALLE + RESUMEN)
    st.divider()
    st.markdown("<h3 class='header-section'>🗓️ Desglose Mensual por Asesor y Supervisor (Detalle + Resumen)</h3>", unsafe_allow_html=True)
    st.caption(
        "Detalle mes a mes de cada asesor según los filtros activos del Módulo 5, "
        "con su fila de resumen por asesor y consolidado general al final."
    )

    asesores_filtrados_set = set(resumen_display['Asesor'].astype(str).str.strip().unique())

    df_m5_mensual_base = df_vta_m5[
        df_vta_m5['_Mes_Clean'].isin(sel_meses_m5) &
        (df_vta_m5['_Supervisor_Clean'].isin(sel_sup_m5) if sel_sup_m5 else True) &
        (df_vta_m5['_Asesor_Clean'].astype(str).str.strip().isin(asesores_filtrados_set))
    ].copy()

    if search_asesor.strip() != "":
        df_m5_mensual_base = df_m5_mensual_base[
            df_m5_mensual_base['_Asesor_Clean'].str.contains(search_asesor, case=False, na=False)
        ]

    if df_m5_mensual_base.empty:
        st.info("No hay registros mensuales para mostrar con los filtros seleccionados.")
    else:
        resumen_mensual = df_m5_mensual_base.groupby(['_Asesor_Clean', '_Mes_Clean'], as_index=False).agg(
            Supervisor=('_Supervisor_Clean', 'last'),
            Total_LE=('Is_LE', 'sum'),
            Total_AP=('Is_AP', 'sum'),
            Eval=('Is_Eval', 'sum'),
            No_Evaluado=('Is_No_Eval', 'sum'),
            Decl=('Is_Decl', 'sum'),
            Canc=('Is_Canc', 'sum'),
            Pend=('Is_Pend', 'sum'),
            Total_Puntos=('Puntos_Llave_Num', 'sum')
        )

        resumen_mensual['%_Eval'] = np.where(
            resumen_mensual['Total_LE'] > 0,
            (resumen_mensual['Eval'] / resumen_mensual['Total_LE'] * 100),
            0.0
        ).round(2)
        resumen_mensual['%_No_Evaluado'] = np.where(
            resumen_mensual['Total_LE'] > 0,
            (resumen_mensual['No_Evaluado'] / resumen_mensual['Total_LE'] * 100),
            0.0
        ).round(2)
        resumen_mensual['%_Decl'] = np.where(
            resumen_mensual['Total_LE'] > 0,
            (resumen_mensual['Decl'] / resumen_mensual['Total_LE'] * 100),
            0.0
        ).round(2)
        resumen_mensual['%_Canc'] = np.where(
            resumen_mensual['Total_LE'] > 0,
            (resumen_mensual['Canc'] / resumen_mensual['Total_LE'] * 100),
            0.0
        ).round(2)
        resumen_mensual['%_AP_LE'] = np.where(
            resumen_mensual['Total_LE'] > 0,
            (resumen_mensual['Total_AP'] / resumen_mensual['Total_LE'] * 100),
            0.0
        ).round(2)

        resumen_mensual.rename(columns={
            '_Asesor_Clean': 'Asesor',
            '_Mes_Clean': 'Mes',
            'Total_LE': 'Total LE',
            'Total_AP': 'Total AP (Aprobadas)',
            'No_Evaluado': 'No Evaluado',
            'Total_Puntos': 'Total Puntos Llave'
        }, inplace=True)

        resumen_mensual['_sort_mes'] = resumen_mensual['Mes'].apply(get_sort_key)
        resumen_mensual = resumen_mensual.sort_values(['Asesor', '_sort_mes']).reset_index(drop=True)

        cols_m5_mensual = [
            'Mes', 'Asesor', 'Supervisor', 'Total LE', 'Total AP (Aprobadas)', 'Total Puntos Llave',
            'Eval', '%_Eval', 'No Evaluado', '%_No_Evaluado', 'Decl', '%_Decl',
            'Canc', '%_Canc', 'Pend', '%_AP_LE'
        ]

        bloques_m5_mensual = []
        for agt_nom, grp_agt in resumen_mensual.groupby('Asesor', sort=False):
            n_m = max(1, len(grp_agt))
            tot_le_a = grp_agt['Total LE'].sum()
            tot_ap_a = grp_agt['Total AP (Aprobadas)'].sum()
            tot_pts_a = grp_agt['Total Puntos Llave'].sum()
            eval_a = grp_agt['Eval'].sum()
            no_ev_a = grp_agt['No Evaluado'].sum()
            decl_a = grp_agt['Decl'].sum()
            canc_a = grp_agt['Canc'].sum()
            pend_a = grp_agt['Pend'].sum()

            fila_res_agt = pd.DataFrame([{
                'Mes': f"RESUMEN ({n_m}m | Prom LE: {tot_le_a / n_m:.1f} | Prom AP: {tot_ap_a / n_m:.1f})",
                'Asesor': agt_nom,
                'Supervisor': grp_agt['Supervisor'].iloc[-1],
                'Total LE': tot_le_a,
                'Total AP (Aprobadas)': tot_ap_a,
                'Total Puntos Llave': tot_pts_a,
                'Eval': eval_a,
                '%_Eval': round((eval_a / tot_le_a * 100), 2) if tot_le_a > 0 else 0.0,
                'No Evaluado': no_ev_a,
                '%_No_Evaluado': round((no_ev_a / tot_le_a * 100), 2) if tot_le_a > 0 else 0.0,
                'Decl': decl_a,
                '%_Decl': round((decl_a / tot_le_a * 100), 2) if tot_le_a > 0 else 0.0,
                'Canc': canc_a,
                '%_Canc': round((canc_a / tot_le_a * 100), 2) if tot_le_a > 0 else 0.0,
                'Pend': pend_a,
                '%_AP_LE': round((tot_ap_a / tot_le_a * 100), 2) if tot_le_a > 0 else 0.0,
                '_tipo': 'RESUMEN'
            }])

            grp_det_view = grp_agt[cols_m5_mensual].copy()
            grp_det_view['_tipo'] = 'MES'

            bloques_m5_mensual.append(grp_det_view)
            bloques_m5_mensual.append(fila_res_agt)

        tot_le_g = resumen_mensual['Total LE'].sum()
        tot_ap_g = resumen_mensual['Total AP (Aprobadas)'].sum()
        tot_pts_g = resumen_mensual['Total Puntos Llave'].sum()
        eval_g = resumen_mensual['Eval'].sum()
        no_ev_g = resumen_mensual['No Evaluado'].sum()
        decl_g = resumen_mensual['Decl'].sum()
        canc_g = resumen_mensual['Canc'].sum()
        pend_g = resumen_mensual['Pend'].sum()

        fila_total_g = pd.DataFrame([{
            'Mes': 'TOTAL GENERAL',
            'Asesor': f"{resumen_mensual['Asesor'].nunique()} Asesor(es)",
            'Supervisor': '-',
            'Total LE': tot_le_g,
            'Total AP (Aprobadas)': tot_ap_g,
            'Total Puntos Llave': tot_pts_g,
            'Eval': eval_g,
            '%_Eval': round((eval_g / tot_le_g * 100), 2) if tot_le_g > 0 else 0.0,
            'No Evaluado': no_ev_g,
            '%_No_Evaluado': round((no_ev_g / tot_le_g * 100), 2) if tot_le_g > 0 else 0.0,
            'Decl': decl_g,
            '%_Decl': round((decl_g / tot_le_g * 100), 2) if tot_le_g > 0 else 0.0,
            'Canc': canc_g,
            '%_Canc': round((canc_g / tot_le_g * 100), 2) if tot_le_g > 0 else 0.0,
            'Pend': pend_g,
            '%_AP_LE': round((tot_ap_g / tot_le_g * 100), 2) if tot_le_g > 0 else 0.0,
            '_tipo': 'TOTAL'
        }])

        df_m5_mensual_full = pd.concat(bloques_m5_mensual + [fila_total_g], ignore_index=True)
        df_m5_mensual_view = df_m5_mensual_full[cols_m5_mensual].copy()
        tipos_fila_m5 = df_m5_mensual_full['_tipo'].tolist()

        def style_m5_mensual(df_st):
            estilos = pd.DataFrame("", index=df_st.index, columns=df_st.columns)
            for idx, tipo_f in enumerate(tipos_fila_m5):
                if tipo_f == 'TOTAL':
                    estilos.loc[idx, :] = "font-weight: bold; background-color: #e2e8f0; color: #0f172a;"
                elif tipo_f == 'RESUMEN':
                    estilos.loc[idx, :] = "font-weight: bold; background-color: #eff6ff; color: #1e3a8a;"
                else:
                    if df_st.loc[idx, 'Total AP (Aprobadas)'] > 0:
                        estilos.loc[idx, 'Total AP (Aprobadas)'] = "background-color: #dcfce7; color: #15803d; font-weight: bold;"
                    if df_st.loc[idx, '%_No_Evaluado'] > 75.0:
                        estilos.loc[idx, '%_No_Evaluado'] = "background-color: #fee2e2; color: #b91c1c;"
            return estilos

        st.dataframe(
            df_m5_mensual_view.style.format({
                'Total LE': '{:,.0f}',
                'Total AP (Aprobadas)': '{:,.0f}',
                'Total Puntos Llave': '{:,.1f}',
                'Eval': '{:,.0f}',
                '%_Eval': '{:.2f}%',
                'No Evaluado': '{:,.0f}',
                '%_No_Evaluado': '{:.2f}%',
                'Decl': '{:,.0f}',
                '%_Decl': '{:.2f}%',
                'Canc': '{:,.0f}',
                '%_Canc': '{:.2f}%',
                'Pend': '{:,.0f}',
                '%_AP_LE': '{:.2f}%'
            }).apply(style_m5_mensual, axis=None),
            use_container_width=True,
            hide_index=True,
            height=520
        )

        st.download_button(
            label="📥 Descargar Desglose Mensual en Excel",
            data=exportar_excel_m5(
                df_m5_mensual_view,
                sheet_name="Desglose_Mensual",
                tipos_fila=tipos_fila_m5
            ),
            file_name="m5_desglose_mensual_asesores.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            key="dl_m5_desglose_mensual_xlsx"
        )
# -------------------------------------------------------------
# -------------------------------------------------------------
        # TABLA ADICIONAL M5: RESUMEN MENSUAL CONSOLIDADO Y PROMEDIOS
        # (Dependiente de los filtros superiores y del Desglose Mensual)
        # -------------------------------------------------------------
        st.markdown("<h4 class='header-section'>📌 Consolidado por Mes (Totales LE / AP y Promedios del Periodo Filtrado)</h4>", unsafe_allow_html=True)
        st.caption(
            "Calculado sobre los mismos datos filtrados de la tabla Desglose Mensual. "
            "Los promedios por mes se dividen entre la cantidad de asesores activos en ese mes."
        )

        resumen_mes_m5 = resumen_mensual.groupby('Mes', as_index=False).agg(
            Asesores_Activos=('Asesor', 'nunique'),
            Total_LE=('Total LE', 'sum'),
            Total_AP=('Total AP (Aprobadas)', 'sum'),
            Total_Puntos=('Total Puntos Llave', 'sum'),
            Eval=('Eval', 'sum'),
            No_Evaluado=('No Evaluado', 'sum'),
            Decl=('Decl', 'sum'),
            Canc=('Canc', 'sum'),
            Pend=('Pend', 'sum')
        )

        resumen_mes_m5['_sort_mes'] = resumen_mes_m5['Mes'].apply(get_sort_key)
        resumen_mes_m5 = resumen_mes_m5.sort_values('_sort_mes').reset_index(drop=True)

        denom_asesores_mes = resumen_mes_m5['Asesores_Activos'].clip(lower=1)
        resumen_mes_m5['Prom_LE_Mes'] = (resumen_mes_m5['Total_LE'] / denom_asesores_mes).round(1)
        resumen_mes_m5['Prom_AP_Mes'] = (resumen_mes_m5['Total_AP'] / denom_asesores_mes).round(1)
        resumen_mes_m5['Prom_Puntos_Mes'] = (resumen_mes_m5['Total_Puntos'] / denom_asesores_mes).round(1)
        resumen_mes_m5['%_AP_LE'] = np.where(
            resumen_mes_m5['Total_LE'] > 0,
            (resumen_mes_m5['Total_AP'] / resumen_mes_m5['Total_LE'] * 100),
            0.0
        ).round(2)

        resumen_mes_m5.rename(columns={
            'Asesores_Activos': 'Asesores Activos',
            'Total_LE': 'Total LE',
            'Total_AP': 'Total AP (Aprobadas)',
            'Total_Puntos': 'Total Puntos Llave',
            'Prom_LE_Mes': 'Prom. LE / Asesor',
            'Prom_AP_Mes': 'Prom. AP / Asesor',
            'Prom_Puntos_Mes': 'Prom. Puntos / Asesor'
        }, inplace=True)

        for col_req, default_val in [
            ('Asesores Activos', 0),
            ('Total LE', 0),
            ('Prom. LE / Asesor', 0.0),
            ('Total AP (Aprobadas)', 0),
            ('Prom. AP / Asesor', 0.0),
            ('%_AP_LE', 0.0),
            ('Total Puntos Llave', 0.0),
            ('Prom. Puntos / Asesor', 0.0),
            ('Eval', 0),
            ('No Evaluado', 0),
            ('Decl', 0),
            ('Canc', 0),
            ('Pend', 0),
        ]:
            if col_req not in resumen_mes_m5.columns:
                resumen_mes_m5[col_req] = default_val

        cols_res_mes_m5 = [
            'Mes', 'Asesores Activos',
            'Total LE', 'Prom. LE / Asesor',
            'Total AP (Aprobadas)', 'Prom. AP / Asesor',
            '%_AP_LE',
            'Total Puntos Llave', 'Prom. Puntos / Asesor',
            'Eval', 'No Evaluado', 'Decl', 'Canc', 'Pend'
        ]

        n_meses_visibles = max(1, len(resumen_mes_m5))
        tot_asesores_unicos_m5 = resumen_mensual['Asesor'].nunique()
        fila_total_mes_m5 = pd.DataFrame([{
            'Mes': 'TOTAL GENERAL',
            'Asesores Activos': tot_asesores_unicos_m5,
            'Total LE': tot_le_g,
            'Prom. LE / Asesor': round(tot_le_g / n_meses_visibles, 1),
            'Total AP (Aprobadas)': tot_ap_g,
            'Prom. AP / Asesor': round(tot_ap_g / n_meses_visibles, 1),
            '%_AP_LE': round((tot_ap_g / tot_le_g * 100), 2) if tot_le_g > 0 else 0.0,
            'Total Puntos Llave': tot_pts_g,
            'Prom. Puntos / Asesor': round(tot_pts_g / n_meses_visibles, 1),
            'Eval': eval_g,
            'No Evaluado': no_ev_g,
            'Decl': decl_g,
            'Canc': canc_g,
            'Pend': pend_g,
            '_tipo': 'TOTAL'
        }])

        df_mes_view = resumen_mes_m5[cols_res_mes_m5].copy()
        df_mes_view['_tipo'] = 'MES'
        df_mes_full = pd.concat([df_mes_view, fila_total_mes_m5[cols_res_mes_m5 + ['_tipo']]], ignore_index=True)
        tipos_fila_mes_m5 = df_mes_full['_tipo'].tolist()
        df_mes_final = df_mes_full[cols_res_mes_m5].copy()

        def style_m5_resumen_mes(df_st):
            estilos = pd.DataFrame("", index=df_st.index, columns=df_st.columns)
            for idx, tipo_f in enumerate(tipos_fila_mes_m5):
                if tipo_f == 'TOTAL':
                    estilos.loc[idx, :] = "font-weight: bold; background-color: #e2e8f0; color: #0f172a;"
                elif df_st.loc[idx, 'Total AP (Aprobadas)'] > 0:
                    estilos.loc[idx, 'Total AP (Aprobadas)'] = "background-color: #dcfce7; color: #15803d; font-weight: bold;"
            return estilos

        st.dataframe(
            df_mes_final.style.format({
                'Asesores Activos': '{:,.0f}',
                'Total LE': '{:,.0f}',
                'Prom. LE / Asesor': '{:,.1f}',
                'Total AP (Aprobadas)': '{:,.0f}',
                'Prom. AP / Asesor': '{:,.1f}',
                '%_AP_LE': '{:.2f}%',
                'Total Puntos Llave': '{:,.1f}',
                'Prom. Puntos / Asesor': '{:,.1f}',
                'Eval': '{:,.0f}',
                'No Evaluado': '{:,.0f}',
                'Decl': '{:,.0f}',
                'Canc': '{:,.0f}',
                'Pend': '{:,.0f}'
            }).apply(style_m5_resumen_mes, axis=None),
            use_container_width=True,
            hide_index=True
        )

        st.download_button(
            label="📥 Descargar Consolidado por Mes en Excel",
            data=exportar_excel_m5(
                df_mes_final,
                sheet_name="Consolidado_Por_Mes",
                tipos_fila=tipos_fila_mes_m5
            ),
            file_name="m5_consolidado_por_mes.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            key="dl_m5_consolidado_mes_xlsx"
        )
# =========================================================================
# ⏱️ MÓDULO 6: REAL TIME PRODUCTIVIDAD
# =========================================================================
elif "6." in opcion_hoja or "Real Time" in opcion_hoja:
  st.header("⏱️ Módulo 6: Real Time Productividad")
  st.caption(
      "Monitoreo en tiempo real de avance horario, cumplimiento de leads,"
      " productividad SPH y asistencia de operación."
  )

  # -------------------------------------------------------------------------
  # DICCIONARIO AUXILIAR PARA MAPEO DE MESES EN TEXTO A NÚMERO
  # -------------------------------------------------------------------------
  MESES_DICT = {
      "ENERO": 1, "FEBRERO": 2, "MARZO": 3, "ABRIL": 4,
      "MAYO": 5, "JUNIO": 6, "JULIO": 7, "AGOSTO": 8,
      "SEPTIEMBRE": 9, "OCTUBRE": 10, "NOVIEMBRE": 11, "DICIEMBRE": 12,
      "ENE": 1, "FEB": 2, "MAR": 3, "ABR": 4,
      "MAY": 5, "JUN": 6, "JUL": 7, "AGO": 8,
      "SEP": 9, "OCT": 10, "NOV": 11, "DIC": 12,
      "JANUARY": 1, "FEBRUARY": 2, "MARCH": 3, "APRIL": 4,
      "MAY": 5, "JUNE": 6, "JULY": 7, "AUGUST": 8,
      "SEPTEMBER": 9, "OCTOBER": 10, "NOVEMBER": 11, "DECEMBER": 12,
  }

  def render_pila_bar(pct):
    p = max(0.0, min(float(pct), 1.0)) * 100.0
    color = "#22c55e" if p >= 100 else ("#f59e0b" if p >= 70 else "#ef4444")
    return f"""<div style="background-color:#e5e7eb; border-radius:4px; height:8px; width:100%; margin-top:6px; overflow:hidden;">
            <div style="background-color:{color}; width:{p:.1f}%; height:100%;"></div>
        </div>"""

  # -------------------------------------------------------------------------
  # PARSER INTEGRAL DE FECHA PARA MALLA DÍA (COLUMNA N + RESPALDO BB/BC/BD)
  # -------------------------------------------------------------------------
  def to_int_safe(val):
    if pd.isna(val) or val is None:
      return None
    s = str(val).strip().split(".")[0].strip()
    return int(s) if s.isdigit() else None

  def to_month_safe(val):
    if pd.isna(val) or val is None:
      return None
    s = str(val).strip().upper()
    for orig, dest in [("Á", "A"), ("É", "E"), ("Í", "I"), ("Ó", "O"), ("Ú", "U")]:
      s = s.replace(orig, dest)
    s_clean = s.split(".")[0].strip()
    if s_clean.isdigit():
      m = int(s_clean)
      return m if 1 <= m <= 12 else None
    return MESES_DICT.get(s, None)

  def extraer_fecha_columna_n_malla(df):
    """Extrae el 100% de las fechas de la Columna N (índice 13) de Malla Día sin invertir mes/día."""
    if df.empty:
      return pd.Series(None, index=df.index)

    cols = list(df.columns)
    col_n = next((c for c in cols if str(c).strip().upper() in ["FECHA", "F_MALLA", "FECHA_MALLA"]), None)
    if col_n is None and len(cols) > 13:
      col_n = cols[13]  # Columna N (índice 13)

    col_bb = next((c for c in cols if str(c).strip().upper() in ["DAY", "DIA", "DÍA", "BB"]), cols[53] if len(cols) > 53 else None)
    col_bc = next((c for c in cols if str(c).strip().upper() in ["MES", "MONTH", "BC"]), cols[54] if len(cols) > 54 else None)
    col_bd = next((c for c in cols if str(c).strip().upper() in ["YEAR", "AÑO", "ANIO", "BD"]), cols[55] if len(cols) > 55 else None)

    # Detectar formato de barras (MM/DD/YYYY vs DD/MM/YYYY) evaluando toda la Columna N
    usar_dayfirst = False
    if col_n is not None:
      muestras = df[col_n].dropna().astype(str).str.strip()
      p1_gt_12 = False
      p2_gt_12 = False
      for s in muestras:
        m_slash = re.match(r"^(\d{1,2})[/-](\d{1,2})[/-](\d{2,4})", s)
        if m_slash:
          p1, p2 = int(m_slash.group(1)), int(m_slash.group(2))
          if p1 > 12:
            p1_gt_12 = True
          if p2 > 12:
            p2_gt_12 = True
      if p1_gt_12 and not p2_gt_12:
        usar_dayfirst = True
      elif p2_gt_12 and not p1_gt_12:
        usar_dayfirst = False

    anio_default = date.today().year

    def _parse_single_row(row):
      val = row[col_n] if col_n is not None else None
      if pd.notna(val) and val is not None:
        if isinstance(val, datetime):
          return val.date()
        if isinstance(val, date):
          return val

        s = str(val).strip()
        if s not in ["", "0", "0.0", "nan", "NaN", "None", "NaT"]:
          # 1. Formato ISO YYYY-MM-DD
          m_iso = re.match(r"^(\d{4})-(\d{1,2})-(\d{1,2})", s)
          if m_iso:
            try:
              return date(int(m_iso.group(1)), int(m_iso.group(2)), int(m_iso.group(3)))
            except Exception:
              pass

          # 2. Formato con barras o guiones numéricos (MM/DD/YYYY o DD/MM/YYYY)
          m_num = re.match(r"^(\d{1,2})[/-](\d{1,2})[/-](\d{2,4})", s)
          if m_num:
            p1, p2, y_raw = int(m_num.group(1)), int(m_num.group(2)), int(m_num.group(3))
            if y_raw < 100:
              y_raw += 2000
            d_val, m_val = (p1, p2) if usar_dayfirst else (p2, p1)
            if m_val > 12 and d_val <= 12:
              d_val, m_val = m_val, d_val
            try:
              return date(y_raw, m_val, d_val)
            except Exception:
              pass

          # 3. Formato texto español (ej. 01-dic, 15-nov-2026) como en Módulo 1
          m_txt = re.search(r"(\d{1,2})[-/\s]([a-zA-ZáéíóúÁÉÍÓÚ]{3,})(?:[-/\s](\d{2,4}))?", s.lower())
          if m_txt:
            d_val = int(m_txt.group(1))
            mes_k = m_txt.group(2).upper()[:3]
            for orig, dest in [("Á", "A"), ("É", "E"), ("Í", "I"), ("Ó", "O"), ("Ú", "U")]:
              mes_k = mes_k.replace(orig, dest)
            m_val = MESES_DICT.get(mes_k)
            y_val = int(m_txt.group(3)) if m_txt.group(3) else anio_default
            if y_val < 100:
              y_val += 2000
            if m_val:
              try:
                return date(y_val, m_val, d_val)
              except Exception:
                pass

          # 4. Serial numérico de Excel
          try:
            num_serial = float(s)
            if 35000 <= num_serial <= 65000:
              return (pd.to_datetime("1899-12-30") + pd.to_timedelta(int(num_serial), unit="D")).date()
          except Exception:
            pass

          # 5. Fallback general pandas
          dt_fb = pd.to_datetime(s, errors="coerce", dayfirst=usar_dayfirst)
          if pd.notna(dt_fb) and 2000 <= dt_fb.year <= 2100:
            return dt_fb.date()

      # Respaldo con Columnas BB (Day), BC (Mes), BD (Year) si Columna N está vacía
      if col_bb and col_bc and col_bd:
        d_b = to_int_safe(row[col_bb])
        m_b = to_month_safe(row[col_bc])
        y_b = to_int_safe(row[col_bd])
        if d_b and m_b and y_b and 1 <= d_b <= 31 and 1 <= m_b <= 12 and 2000 <= y_b <= 2100:
          try:
            return date(y_b, m_b, d_b)
          except Exception:
            pass

      return None

    return df.apply(_parse_single_row, axis=1)

  def es_flag_activo_malla(val):
    if pd.isna(val) or val is None:
      return 0
    s = str(val).strip().upper()
    if s in ["1", "1.0", "TRUE", "PROG", "PROGRAMADO", "LOG", "LOGUEADO", "SI", "YES", "AUSENTE"]:
      return 1
    try:
      return 1 if float(s) == 1.0 else 0
    except Exception:
      return 0

  def clasificar_novedad_col_p(val):
    """Clasifica el estado de la Columna P de Malla Día en novedades de asistencia."""
    if pd.isna(val) or val is None:
      return "SIN_NOVEDAD"
    s = str(val).strip().upper()
    for orig, dest in [("Á", "A"), ("É", "E"), ("Í", "I"), ("Ó", "O"), ("Ú", "U")]:
      s = s.replace(orig, dest)
    s = " ".join(s.split())

    if not s or s in ["NAN", "NONE", "NULL", "-", "0", "0.0"]:
      return "SIN_NOVEDAD"
    if "INCAP" in s:
      return "INCAPACIDADES"
    if "VACAC" in s:
      return "VACACIONES"
    if "RENUNC" in s:
      return "RENUNCIAS"
    if any(k in s for k in ["RETIR", "BAJA", "DESPID", "TERMINAC"]):
      return "RETIROS"
    # Estados operativos normales o descanso programado no se cuentan como novedad de ausencia
    if any(k in s for k in [
        "PROGRAMAD", "LOGUEAD", "PRESENTE", "TURNO", "ACTIV", "TRABAJ",
        "DESCANSO", "LIBRE", "FESTIVO", "OFF", "CAPACIT", "ENTRENAM"
    ]) or s in ["LOG", "PROG", "OK"]:
      return "SIN_NOVEDAD"
    return "OTROS"

  def obtener_llave_supervisor(nombre_raw, lista_oficial_ventas):
    if (
        pd.isna(nombre_raw)
        or not nombre_raw
        or str(nombre_raw).strip().upper() in ["NAN", "NONE", "SIN SUPERVISOR", "-", "0"]
    ):
      return "SIN SUPERVISOR"

    s_raw = str(nombre_raw).strip().upper()
    for orig, dest in [("Á", "A"), ("É", "E"), ("Í", "I"), ("Ó", "O"), ("Ú", "U"), ("Ñ", "N")]:
      s_raw = s_raw.replace(orig, dest)

    tokens_raw = set(w for w in s_raw.split() if len(w) > 1)
    if not tokens_raw:
      return "SIN SUPERVISOR"

    best_match = None
    max_coincidencias = 0
    for v_sup in lista_oficial_ventas:
      if str(v_sup).strip().upper() in ["SIN SUPERVISOR", "GENERAL", "NONE", "NAN"]:
        continue
      s_v = str(v_sup).strip().upper()
      for orig, dest in [("Á", "A"), ("É", "E"), ("Í", "I"), ("Ó", "O"), ("Ú", "U"), ("Ñ", "N")]:
        s_v = s_v.replace(orig, dest)
      tokens_v = set(w for w in s_v.split() if len(w) > 1)
      coincidencias = len(tokens_raw.intersection(tokens_v))
      if coincidencias > max_coincidencias and coincidencias >= 2:
        max_coincidencias = coincidencias
        best_match = v_sup

    return best_match if best_match else "SIN SUPERVISOR"

  def get_malla_col_robust(df, letter_col, col_idx_default, keywords):
    if df.empty:
      return None
    for c in df.columns:
      if str(c).strip().upper() == letter_col.upper():
        return c
    for c in df.columns:
      c_str = str(c).strip().upper()
      if any(k.upper() in c_str for k in keywords):
        return c
    if 0 <= col_idx_default < len(df.columns):
      return df.columns[col_idx_default]
    return None

  # -------------------------------------------------------------------------
  # PREPARACIÓN DE MALLA DÍA (df_malla) Y VENTAS (df_ventas)
  # -------------------------------------------------------------------------
  df_malla_rt = df_malla.copy() if not df_malla.empty else pd.DataFrame()
  if not df_malla_rt.empty:
    df_malla_rt["FECHA_MALLA_N"] = extraer_fecha_columna_n_malla(df_malla_rt)

    # Columna P (índice 15): Estado
    col_p_estado = next(
        (c for c in df_malla_rt.columns if str(c).strip().upper() in ["ESTADO", "ESTADO_DIA", "STATUS"]),
        df_malla_rt.columns[15] if len(df_malla_rt.columns) > 15 else None,
    )
    df_malla_rt["NOVEDAD_COL_P"] = (
        df_malla_rt[col_p_estado].apply(clasificar_novedad_col_p)
        if col_p_estado is not None
        else "SIN_NOVEDAD"
    )

    # Columnas Programado (AS / 44), Logueado (AT / 45), Ausente (AU / 46)
    col_as_prog = next(
        (c for c in df_malla_rt.columns if str(c).strip().lower() in ["programado", "prog"]),
        df_malla_rt.columns[44] if len(df_malla_rt.columns) > 44 else None,
    )
    col_at_log = next(
        (c for c in df_malla_rt.columns if str(c).strip().lower() in ["logueado", "log"]),
        df_malla_rt.columns[45] if len(df_malla_rt.columns) > 45 else None,
    )
    col_au_aus = next(
        (c for c in df_malla_rt.columns if str(c).strip().lower() in ["ausente", "aus"]),
        df_malla_rt.columns[46] if len(df_malla_rt.columns) > 46 else None,
    )

    df_malla_rt["IS_PROG"] = (
        df_malla_rt[col_as_prog].apply(es_flag_activo_malla)
        if col_as_prog is not None
        else 1
    )
    df_malla_rt["IS_LOG"] = (
        df_malla_rt[col_at_log].apply(es_flag_activo_malla)
        if col_at_log is not None
        else 0
    )
    df_malla_rt["IS_AUS"] = (
        df_malla_rt[col_au_aus].apply(es_flag_activo_malla)
        if col_au_aus is not None
        else 0
    )

    # Última columna / Supervisor2
    col_sup2_malla = next(
        (c for c in df_malla_rt.columns if str(c).strip().upper() in ["SUPERVISOR2", "SUPERVISOR 2"]),
        df_malla_rt.columns[-1],
    )
    df_malla_rt["SUPERVISOR2_CLEAN"] = (
        df_malla_rt[col_sup2_malla].fillna("SIN SUPERVISOR").astype(str).str.strip()
    )
    df_malla_rt["SUPERVISOR2_CLEAN"] = df_malla_rt["SUPERVISOR2_CLEAN"].replace(
        ["", "nan", "None", "NAN", "NONE", "-", "0"], "SIN SUPERVISOR"
    )

    col_agt_malla = next(
        (c for c in df_malla_rt.columns if str(c).strip().upper() in ["AGENTE", "ASESOR", "NOMBRE", "NOMBRE_AGENTE"]),
        None,
    )
    df_malla_rt["AGENTE_MALLA_CLEAN"] = (
        df_malla_rt[col_agt_malla].fillna("").astype(str).str.strip()
        if col_agt_malla is not None
        else ""
    )

  df_vta_rt = df_ventas.copy() if not df_ventas.empty else pd.DataFrame()
  if not df_vta_rt.empty:
    col_asesor = next(
        (
            c for c in df_vta_rt.columns
            if str(c).strip().upper() in [
                "AGENTE", "ASESOR", "NOMBRE_ASESOR", "NOM_ASESOR",
                "ASESOR_NOMBRE", "EJECUTIVO", "ASESORES",
            ]
        ),
        None,
    )
    if not col_asesor:
      for c in df_vta_rt.columns:
        c_upper = str(c).strip().upper()
        if "ASESOR" in c_upper or "AGENTE" in c_upper or "EJECUTIVO" in c_upper:
          col_asesor = c
          break
    df_vta_rt["agente"] = (
        df_vta_rt[col_asesor].astype(str).str.strip() if col_asesor else "SIN ASESOR"
    )
    df_vta_rt["asesor"] = df_vta_rt["agente"]
    df_vta_rt["AGT_KEY"] = df_vta_rt["agente"].str.upper()

    col_sup = next(
        (
            c for c in df_vta_rt.columns
            if str(c).strip().upper() in [
                "SUPERVISOR", "SUPERVISOR_NOMBRE", "NOM_SUPERVISOR",
                "SUPERVISOR NOMBRE", "SUP", "SUPERVISORES", "NOMBRE_SUPERVISOR",
            ]
        ),
        None,
    )
    if not col_sup:
      for c in df_vta_rt.columns:
        if "SUPERV" in str(c).strip().upper():
          col_sup = c
          break

    col_malla_sup = get_malla_col_robust(
        df_distribucion, "G", 6, ["SUPERVISOR", "SUP", "NOM_SUPERVISOR"]
    )
    col_malla_agt = get_malla_col_robust(
        df_distribucion, "C", 2, ["AGENTE", "ASESOR", "NOMBRE", "NOMBRE_AGENTE"]
    )

    map_agt_sup = {}
    if not df_distribucion.empty and col_malla_sup is not None and col_malla_agt is not None:
      df_d_map = df_distribucion.dropna(subset=[col_malla_sup, col_malla_agt]).copy()
      df_d_map["SUP_STR"] = df_d_map[col_malla_sup].astype(str).str.strip()
      df_d_map["AGT_KEY"] = df_d_map[col_malla_agt].astype(str).str.strip().str.upper()
      map_agt_sup = dict(zip(df_d_map["AGT_KEY"], df_d_map["SUP_STR"]))

    raw_sup = (
        df_vta_rt[col_sup].astype(str).str.strip()
        if col_sup
        else pd.Series("SIN SUPERVISOR", index=df_vta_rt.index)
    )
    mapped_sup = df_vta_rt["AGT_KEY"].map(map_agt_sup)

    df_vta_rt["Supervisor"] = np.where(mapped_sup.notna(), mapped_sup, raw_sup)
    df_vta_rt["Supervisor"] = df_vta_rt["Supervisor"].replace(
        ["", "nan", "None", "NAN", "NONE", "-", "0"], "SIN SUPERVISOR"
    )
    df_vta_rt["SUP_CLEAN"] = df_vta_rt["Supervisor"].astype(str).str.strip().str.upper()

    # Exactamente la misma lógica del Módulo 1 para ESTADO y F_VTA
    if "ESTADO" not in df_vta_rt.columns:
      col_c_has_le = len(df_vta_rt.columns) > 2 and (
          df_vta_rt.iloc[:, 2].astype(str).str.strip().str.upper() == "LEAD EFECTIVO"
      ).any()
      col_est_idx = (
          2 if col_c_has_le else next(
              (i for i, c in enumerate(df_vta_rt.columns) if str(c).strip().upper() in ["ESTADO", "ESTADO LEAD", "ESTADO_LEAD", "STATUS"]),
              7,
          )
      )
      df_vta_rt["ESTADO"] = df_vta_rt.iloc[:, col_est_idx].astype(str).str.strip().str.upper()
    else:
      df_vta_rt["ESTADO"] = df_vta_rt["ESTADO"].astype(str).str.strip().str.upper()

    def map_estado_cat_rt(val):
      s = str(val).strip().upper()
      if s == "LEAD EFECTIVO":
        return "LEAD EFECTIVO"
      elif s == "LEAD NO CAPTURADO":
        return "NO CAPTURADO"
      elif s == "LEAD NO CONDICIONES":
        return "NO CONDICIONES"
      return "OTROS"

    df_vta_rt["ESTADO_CAT"] = df_vta_rt["ESTADO"].apply(map_estado_cat_rt)

    if "F_VTA" in df_vta_rt.columns:
      df_vta_rt["F_VTA_DATE"] = pd.to_datetime(df_vta_rt["F_VTA"], errors="coerce").dt.date
      df_vta_rt["F_VTA_DT"] = pd.to_datetime(df_vta_rt["F_VTA"], errors="coerce")
    else:
      col_fvta = next(
          (i for i, c in enumerate(df_vta_rt.columns) if str(c).strip().upper() in ["FECHA VENTA", "F_VTA", "FECHA_VENTA", "FECHA VTA"]),
          4,
      )
      df_vta_rt["F_VTA_DT"] = pd.to_datetime(df_vta_rt.iloc[:, col_fvta], errors="coerce")
      df_vta_rt["F_VTA_DATE"] = df_vta_rt["F_VTA_DT"].dt.date

    col_hora = next(
        (
            c for c in df_vta_rt.columns
            if str(c).strip().upper() in [
                "HORA", "HORA VENTA", "HORA_VENTA", "H_VTA", "HORA_VTA",
                "TIME", "HORA_REGISTRO", "HORA REGISTRO", "HORA_GESTION", "HORA GESTION",
            ]
        ),
        None,
    )

    def parse_hour_value(val):
      if pd.isna(val) or val is None or val == "":
        return -1
      if hasattr(val, "hour"):
        return val.hour
      s = str(val).strip().upper().replace(".", "")
      if not s or s in ["NAN", "NONE", "NULL", "-", "NAT"]:
        return -1
      if "AM" in s or "PM" in s:
        for fmt in ("%I:%M %p", "%I:%M:%S %p", "%I %p", "%I:%M%p", "%I:%M:%S%p"):
          try:
            return datetime.strptime(s, fmt).hour
          except Exception:
            pass
      if ":" in s:
        try:
          h = int(s.split(":")[0])
          if 0 <= h <= 23:
            return h
        except Exception:
          pass
      try:
        h_int = int(float(s))
        if 0 <= h_int <= 23:
          return h_int
      except Exception:
        pass
      return -1

    raw_hours = (
        df_vta_rt[col_hora].apply(parse_hour_value)
        if col_hora
        else pd.Series(-1, index=df_vta_rt.index)
    )
    dt_hours = (
        df_vta_rt["F_VTA_DT"].dt.hour.fillna(-1).astype(int)
        if "F_VTA_DT" in df_vta_rt.columns
        else pd.Series(-1, index=df_vta_rt.index)
    )
    df_vta_rt["F_VTA_HOUR"] = [
        rh if rh >= 0 else dh for rh, dh in zip(raw_hours, dt_hours)
    ]
  else:
    df_vta_rt = pd.DataFrame(
        columns=[
            "Supervisor", "SUP_CLEAN", "agente", "asesor",
            "ESTADO_CAT", "ESTADO", "F_VTA_DT", "F_VTA_DATE", "F_VTA_HOUR",
        ]
    )

  sups_ventas_unicos = []
  if not df_vta_rt.empty and "Supervisor" in df_vta_rt.columns:
    sups_ventas_unicos = sorted([
        s for s in df_vta_rt["Supervisor"].dropna().astype(str).str.strip().unique()
        if s and s.upper() not in ["NAN", "NONE", "-", "SIN SUPERVISOR"]
    ])

  if not sups_ventas_unicos:
    sups_ventas_unicos = [
        "Cristian giovani rojas martinez",
        "Daniel Antonio Rangel Garcia",
        "Juan david matheus heredia",
        "Juan esteban ruiz pinilla",
        "Yeferson yonaiker faraco ron",
    ]

  # -------------------------------------------------------------------------
  # 1. FILTROS Y CONTROLES MANUALES EN LA BARRA LATERAL IZQUIERDA
  # -------------------------------------------------------------------------
  st.sidebar.header("⏱️ Control Manual Real Time")

  rt_meta_dia_le = st.sidebar.number_input(
      "Meta día LE", min_value=0, value=242, step=10, key="rt_meta_dia_le"
  )
  rt_meta_le_asesor = st.sidebar.number_input(
      "Meta LE del día Asesor",
      min_value=0.0, value=4.0, step=0.10, format="%.2f", key="rt_meta_le_asesor"
  )

  usar_malla_auto = st.sidebar.checkbox(
      "Sincronizar Asistencia con Malla Día", value=True, key="rt_sync_malla_auto"
  )
  rt_asesores_prog = st.sidebar.number_input(
      "Asesores programados (Manual)", min_value=0, value=50, step=1, key="rt_asesores_prog"
  )
  rt_asesores_asisten = st.sidebar.number_input(
      "Asisten (Manual)", min_value=0, value=48, step=1, key="rt_asesores_asisten"
  )
  rt_ausencias = st.sidebar.number_input(
      "Ausencias (Manual)", min_value=0, value=2, step=1, key="rt_ausencias"
  )
  rt_incapacidades = st.sidebar.number_input(
      "Incapacidades (+ Manual)", min_value=0, value=0, step=1, key="rt_incapacidades"
  )
  rt_vacaciones = st.sidebar.number_input(
      "Vacaciones (+ Manual)", min_value=0, value=0, step=1, key="rt_vacaciones"
  )
  rt_renuncias = st.sidebar.number_input(
      "Renuncias (+ Manual)", min_value=0, value=0, step=1, key="rt_renuncias"
  )
  rt_retiros = st.sidebar.number_input(
      "Retiros (+ Manual)", min_value=0, value=0, step=1, key="rt_retiros"
  )
  rt_otros_aus = st.sidebar.number_input(
      "Otros (+ Manual)", min_value=0, value=0, step=1, key="rt_otros_aus"
  )

  rt_sph_esperado = st.sidebar.number_input(
      "SPH Esperado", min_value=0.0, value=4.0, step=0.05, format="%.2f", key="rt_sph_esperado"
  )

  # -------------------------------------------------------------------------
  # 1.1 CONFIGURACIÓN MANUAL DE ASESORES POR SUPERVISOR EN EL SIDEBAR
  # -------------------------------------------------------------------------
  st.sidebar.subheader("🧑‍💼 Asesores por Supervisor")
  prog_por_sup = {}
  asist_por_sup = {}

  with st.sidebar.expander("📝 Ajuste Manual Programados / Asisten", expanded=True):
    for sup in sups_ventas_unicos:
      st.markdown(f"**{sup}**")
      c_prog, c_asist = st.columns(2)
      def_p = 10
      def_a = 9 if ("pinilla" in sup.lower() or "faraco" in sup.lower()) else 10

      p_val = c_prog.number_input(
          "Prog",
          min_value=0,
          value=int(st.session_state.get(f"rt_man_p_{sup}", def_p)),
          key=f"rt_man_p_{sup}",
      )
      a_val = c_asist.number_input(
          "Asist",
          min_value=0,
          value=int(st.session_state.get(f"rt_man_a_{sup}", def_a)),
          key=f"rt_man_a_{sup}",
      )
      prog_por_sup[sup] = p_val
      asist_por_sup[sup] = a_val

  st.sidebar.subheader("⏰ Configuración de Horario Especial")
  hora_ingreso_custom = st.sidebar.time_input(
      "Hora Ingreso Operación",
      value=datetime.strptime("09:00", "%H:%M").time(),
      key="rt_h_ingreso",
  )
  hora_salida_custom = st.sidebar.time_input(
      "Hora Salida Operación",
      value=datetime.strptime("19:00", "%H:%M").time(),
      key="rt_h_salida",
  )

  # -------------------------------------------------------------------------
  # 4.1 FILTROS DE VISTA GENERAL (VENTAS + MALLA DÍA + VISTA SUPERIOR)
  # -------------------------------------------------------------------------
  st.markdown("##### 🎛️ Filtros de la Vista Real Time (Día, Supervisor y Asesor)")

  fechas_unicas_rt = set()
  if not df_vta_rt.empty and "F_VTA_DATE" in df_vta_rt.columns:
    fechas_unicas_rt.update([f for f in df_vta_rt["F_VTA_DATE"].dropna().unique() if isinstance(f, date)])
  if not df_malla_rt.empty and "FECHA_MALLA_N" in df_malla_rt.columns:
    fechas_unicas_rt.update([f for f in df_malla_rt["FECHA_MALLA_N"].dropna().unique() if isinstance(f, date)])

  hoy = date.today()
  fechas_unicas_rt.add(hoy)
  fechas_rt_disp = sorted(list(fechas_unicas_rt))

  default_idx_fecha = (
      fechas_rt_disp.index(hoy)
      if hoy in fechas_rt_disp
      else len(fechas_rt_disp) - 1
  )

  col_f_rt1, col_f_rt2, col_f_rt3 = st.columns(3)

  with col_f_rt1:
    fecha_sel_rt = st.selectbox(
        "📅 Seleccione Fecha del Día:",
        options=fechas_rt_disp,
        format_func=lambda d: d.strftime("%Y-%m-%d (%A)"),
        index=default_idx_fecha,
        key="rt_fecha_dia_sel",
    )

  df_vta_dia_rt = (
      df_vta_rt[df_vta_rt["F_VTA_DATE"] == fecha_sel_rt].copy()
      if not df_vta_rt.empty
      else pd.DataFrame(columns=df_vta_rt.columns)
  )
  df_malla_dia_rt = (
      df_malla_rt[df_malla_rt["FECHA_MALLA_N"] == fecha_sel_rt].copy()
      if not df_malla_rt.empty and "FECHA_MALLA_N" in df_malla_rt.columns
      else pd.DataFrame()
  )

  sups_rt_disp = ["Todos"] + sups_ventas_unicos

  with col_f_rt2:
    sup_sel_rt = st.selectbox(
        "Supervisor:", options=sups_rt_disp, index=0, key="rt_sup_sel"
    )

  if sup_sel_rt != "Todos":
    if not df_vta_dia_rt.empty:
      df_vta_dia_rt = df_vta_dia_rt[
          df_vta_dia_rt["SUP_CLEAN"] == sup_sel_rt.strip().upper()
      ]
    if not df_malla_dia_rt.empty and "SUPERVISOR2_CLEAN" in df_malla_dia_rt.columns:
      mask_sup_malla = (
          df_malla_dia_rt["SUPERVISOR2_CLEAN"].str.upper() == sup_sel_rt.strip().upper()
      ) | (
          df_malla_dia_rt["SUPERVISOR2_CLEAN"].apply(
              lambda x: obtener_llave_supervisor(x, [sup_sel_rt]) != "SIN SUPERVISOR"
          )
      )
      df_malla_dia_rt = df_malla_dia_rt[mask_sup_malla]

  agts_rt_set = set()
  if not df_vta_dia_rt.empty and "agente" in df_vta_dia_rt.columns:
    agts_rt_set.update(
        df_vta_dia_rt["agente"].dropna().astype(str).str.strip().unique()
    )

  agts_rt_disp = ["Todos"] + sorted([
      a for a in agts_rt_set
      if a and a.upper() not in ["NAN", "NONE", "-", "SIN ASESOR"]
  ])

  with col_f_rt3:
    asesor_sel_rt = st.selectbox(
        "Asesor:", options=agts_rt_disp, index=0, key="rt_asesor_sel"
    )

  if asesor_sel_rt != "Todos":
    if not df_vta_dia_rt.empty:
      df_vta_dia_rt = df_vta_dia_rt[
          df_vta_dia_rt["agente"].astype(str).str.strip() == asesor_sel_rt
      ]
    if not df_malla_dia_rt.empty and "AGENTE_MALLA_CLEAN" in df_malla_dia_rt.columns:
      df_malla_dia_rt = df_malla_dia_rt[
          df_malla_dia_rt["AGENTE_MALLA_CLEAN"].str.upper() == asesor_sel_rt.strip().upper()
      ]

  st.markdown("---")

  # -------------------------------------------------------------------------
  # 5. 👥 ASISTENCIA DEL DÍA (MALLA DÍA + COLUMNA P ESTADO + AJUSTE MANUAL)
  # -------------------------------------------------------------------------
  if usar_malla_auto and not df_malla_dia_rt.empty:
    calc_prog = int(df_malla_dia_rt["IS_PROG"].sum())
    calc_asisten = int(df_malla_dia_rt["IS_LOG"].sum())
    aus_col_malla = int(df_malla_dia_rt["IS_AUS"].sum())
    aus_diff_malla = max(0, calc_prog - calc_asisten)
    calc_ausencias = aus_col_malla if aus_col_malla > 0 else aus_diff_malla

    nov_p = df_malla_dia_rt["NOVEDAD_COL_P"]
    calc_incap = int((nov_p == "INCAPACIDADES").sum()) + int(rt_incapacidades)
    calc_vacac = int((nov_p == "VACACIONES").sum()) + int(rt_vacaciones)
    calc_renun = int((nov_p == "RENUNCIAS").sum()) + int(rt_renuncias)
    calc_retir = int((nov_p == "RETIROS").sum()) + int(rt_retiros)
    calc_otros = int((nov_p == "OTROS").sum()) + int(rt_otros_aus)
  else:
    sum_p_sup = sum(prog_por_sup.values())
    sum_a_sup = sum(asist_por_sup.values())

    calc_prog = rt_asesores_prog if not usar_malla_auto else (sum_p_sup if sum_p_sup > 0 else rt_asesores_prog)
    calc_asisten = rt_asesores_asisten if not usar_malla_auto else (sum_a_sup if sum_a_sup > 0 else rt_asesores_asisten)
    calc_ausencias = rt_ausencias if not usar_malla_auto else max(0, calc_prog - calc_asisten)

    calc_incap = int(rt_incapacidades)
    calc_vacac = int(rt_vacaciones)
    calc_renun = int(rt_renuncias)
    calc_retir = int(rt_retiros)
    calc_otros = int(rt_otros_aus)

  # Fórmula solicitada: Ausencias / Programados en % con 1 decimal
  pct_ausentismo_rt = (
      (calc_ausencias / calc_prog * 100.0) if calc_prog > 0 else 0.0
  )

  st.subheader("👥 Asistencia del Día")

  col_as1, col_as2 = st.columns([3, 1])

  with col_as1:
    st.markdown(
        f"""
        <div style="display: flex; gap: 8px; flex-wrap: wrap;">
            <div class="kpi-card" style="flex: 1; min-width: 110px; text-align: center;">
                <div class="kpi-title">PROGRAMADOS</div>
                <div class="kpi-value">{calc_prog}</div>
            </div>
            <div class="kpi-card" style="flex: 1; min-width: 110px; text-align: center; border-left: 4px solid #22c55e;">
                <div class="kpi-title">ASISTENCIAS</div>
                <div class="kpi-value" style="color:#15803d;">{calc_asisten}</div>
            </div>
            <div class="kpi-card" style="flex: 1; min-width: 110px; text-align: center; border-left: 4px solid #ef4444;">
                <div class="kpi-title">AUSENCIAS</div>
                <div class="kpi-value" style="color:#b91c1c;">{calc_ausencias}</div>
            </div>
            <div class="kpi-card" style="flex: 1; min-width: 110px; text-align: center;">
                <div class="kpi-title">INCAPACIDADES</div>
                <div class="kpi-value">{calc_incap}</div>
            </div>
            <div class="kpi-card" style="flex: 1; min-width: 110px; text-align: center;">
                <div class="kpi-title">VACACIONES</div>
                <div class="kpi-value">{calc_vacac}</div>
            </div>
            <div class="kpi-card" style="flex: 1; min-width: 110px; text-align: center;">
                <div class="kpi-title">RENUNCIAS</div>
                <div class="kpi-value">{calc_renun}</div>
            </div>
            <div class="kpi-card" style="flex: 1; min-width: 110px; text-align: center;">
                <div class="kpi-title">RETIROS</div>
                <div class="kpi-value">{calc_retir}</div>
            </div>
            <div class="kpi-card" style="flex: 1; min-width: 110px; text-align: center;">
                <div class="kpi-title">OTROS</div>
                <div class="kpi-value">{calc_otros}</div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

  with col_as2:
    badg_aus = (
        "kpi-badge-danger" if pct_ausentismo_rt > 5.0 else "kpi-badge-success"
    )
    st.markdown(
        f"""
        <div class="kpi-card" style="text-align: center; padding: 16px 10px;">
            <div class="kpi-title">% AUSENTISMO OPERATIVO</div>
            <div class="kpi-value"><span class="{badg_aus}">{pct_ausentismo_rt:.1f}%</span></div>
            <div class="kpi-subtext">Fórmula: Ausencias / Programados</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

  st.divider()

  # -------------------------------------------------------------------------
  # 6. TARJETAS DE INDICADORES REAL TIME (ALINEADAS CON MÓDULO 1 Y ASISTENCIAS)
  # -------------------------------------------------------------------------
  st.subheader("📊 Métricas de Cumplimiento Real Time")

  # Leads Efectivos del Día idéntico a columna LE del Módulo 1
  le_real_dia = (
      float((df_vta_dia_rt["ESTADO"] == "LEAD EFECTIVO").sum())
      if not df_vta_dia_rt.empty
      else 0.0
  )
  tramites_real_dia = (
      float(len(df_vta_dia_rt)) if not df_vta_dia_rt.empty else 0.0
  )

  pct_cumpl_dia = (
      (le_real_dia / rt_meta_dia_le * 100.0) if rt_meta_dia_le > 0 else 0.0
  )

  hora_actual_now = datetime.now().hour
  if fecha_sel_rt == date.today():
    hora_corte_actual = max(9, min(hora_actual_now, 18))
  else:
    hora_corte_actual = 18

  dow_sel = fecha_sel_rt.weekday()
  if dow_sel <= 3:
    pesos_base = {
        9: 0.03, 10: 0.12, 11: 0.14, 12: 0.10, 13: 0.10,
        14: 0.10, 15: 0.10, 16: 0.12, 17: 0.14, 18: 0.05,
    }
  elif dow_sel == 4:
    pesos_base = {
        9: 0.0355, 10: 0.1255, 11: 0.1455, 12: 0.1055, 13: 0.1055,
        14: 0.1055, 15: 0.1055, 16: 0.1255, 17: 0.1455,
    }
  else:
    pesos_base = {10: 0.25, 11: 0.25, 12: 0.25, 13: 0.25}

  meta_acum_corte = sum([
      pesos_base.get(h, 0.0) * rt_meta_dia_le
      for h in pesos_base
      if h <= hora_corte_actual
  ])
  le_acum_corte = (
      float(
          (
              df_vta_dia_rt[
                  (df_vta_dia_rt["ESTADO"] == "LEAD EFECTIVO")
                  & (df_vta_dia_rt["F_VTA_HOUR"] <= hora_corte_actual)
              ]["ESTADO"]
          ).count()
      )
      if not df_vta_dia_rt.empty
      else 0.0
  )

  gap_corte = le_acum_corte - meta_acum_corte
  pct_cumpl_corte = (
      (le_acum_corte / meta_acum_corte * 100.0) if meta_acum_corte > 0 else 0.0
  )

  # Productividad media SPH = Leads Efectivos del Día / Asistencias (de Asistencia del Día)
  sph_real_dia = (le_real_dia / calc_asisten) if calc_asisten > 0 else 0.0
  desv_sph = sph_real_dia - rt_sph_esperado

  col_agt_kpi = "agente"
  if not df_vta_dia_rt.empty and col_agt_kpi in df_vta_dia_rt.columns:
    agts_grouped = (
        df_vta_dia_rt[df_vta_dia_rt["ESTADO"] == "LEAD EFECTIVO"]
        .groupby(col_agt_kpi)
        .size()
        .reset_index(name="LE")
    )
    if "Supervisor" in df_vta_dia_rt.columns:
      agts_sups = (
          df_vta_dia_rt.groupby(col_agt_kpi)["Supervisor"].last().reset_index()
      )
      agts_grouped = pd.merge(
          agts_grouped, agts_sups, on=col_agt_kpi, how="left"
      )
    else:
      agts_grouped["Supervisor"] = "-"
  else:
    agts_grouped = pd.DataFrame(columns=[col_agt_kpi, "LE", "Supervisor"])

  todos_agts_lista = sorted([
      a for a in agts_rt_set
      if a and a.upper() not in ["NAN", "NONE", "-", "SIN ASESOR"]
  ])
  agts_con_venta = (
      set(agts_grouped[col_agt_kpi].unique())
      if not agts_grouped.empty
      else set()
  )
  agts_en_ceros = [a for a in todos_agts_lista if a not in agts_con_venta]

  df_ceros = pd.DataFrame(
      {col_agt_kpi: agts_en_ceros, "LE": 0, "Supervisor": "-"}
  )
  agts_full_eval = pd.concat([agts_grouped, df_ceros], ignore_index=True)
  agts_full_eval["% Cumpl"] = (
      (agts_full_eval["LE"] / rt_meta_le_asesor * 100.0)
      if rt_meta_le_asesor > 0
      else 0.0
  )

  num_cumplen = int((agts_full_eval["% Cumpl"] >= 100.0).sum())
  num_mas_50 = int(
      ((agts_full_eval["% Cumpl"] >= 50.0) & (agts_full_eval["% Cumpl"] < 100.0)).sum()
  )
  num_menos_50 = int(
      ((agts_full_eval["% Cumpl"] < 50.0) & (agts_full_eval["LE"] > 0)).sum()
  )
  num_ceros = int((agts_full_eval["LE"] == 0).sum())

  col_kr1, col_kr2, col_kr3, col_kr4 = st.columns(4)

  with col_kr1:
    badg_le = (
        "kpi-badge-danger"
        if pct_cumpl_dia < 80.0
        else ("kpi-badge-warning" if pct_cumpl_dia < 100.0 else "kpi-badge-success")
    )
    st.markdown(
        f"""<div class="kpi-card">
            <div class="kpi-title">Leads Efectivos del Día</div>
            <div class="kpi-value">{int(le_real_dia):,}</div>
            <div class="kpi-subtext">Meta Día: <b>{int(rt_meta_dia_le):,}</b></div>
            <div class="kpi-subtext">Cumplimiento Día: <span class="{badg_le}">{pct_cumpl_dia:.1f}%</span></div>
            {render_pila_bar(pct_cumpl_dia / 100.0)}
        </div>""",
        unsafe_allow_html=True,
    )

  with col_kr2:
    badg_gap = "kpi-badge-danger" if gap_corte < 0 else "kpi-badge-success"
    badg_corte = (
        "kpi-badge-danger"
        if pct_cumpl_corte < 80.0
        else ("kpi-badge-warning" if pct_cumpl_corte < 100.0 else "kpi-badge-success")
    )
    st.markdown(
        f"""<div class="kpi-card">
            <div class="kpi-title">Cumplimiento al Corte ({hora_corte_actual}:00)</div>
            <div class="kpi-value"><span class="{badg_gap}">{int(gap_corte):+,} GAP</span></div>
            <div class="kpi-subtext">Esperado al Corte: <b>{int(meta_acum_corte):,} LE</b></div>
            <div class="kpi-subtext">Cumpl. al Corte: <span class="{badg_corte}">{pct_cumpl_corte:.1f}%</span></div>
            {render_pila_bar(pct_cumpl_corte / 100.0)}
        </div>""",
        unsafe_allow_html=True,
    )

  with col_kr3:
    badg_sph = "kpi-badge-danger" if desv_sph < 0 else "kpi-badge-success"
    st.markdown(
        f"""<div class="kpi-card">
            <div class="kpi-title">Productividad SPH / Media</div>
            <div class="kpi-value">{sph_real_dia:.2f}</div>
            <div class="kpi-subtext">SPH Esperado: <b>{rt_sph_esperado:.2f}</b> (LE / {calc_asisten} Asist.)</div>
            <div class="kpi-subtext">Desviación: <span class="{badg_sph}">{desv_sph:+.2f} SPH</span></div>
        </div>""",
        unsafe_allow_html=True,
    )

  with col_kr4:
    st.markdown(
        f"""<div class="table-card">
            <div class="table-card-row"><span>En Cumplimiento (≥100%):</span> <b style="color:#22c55e;">{num_cumplen}</b></div>
            <div class="table-card-row"><span>Avance (>50%):</span> <b style="color:#f59e0b;">{num_mas_50}</b></div>
            <div class="table-card-row"><span>Bajo (<50%):</span> <b style="color:#ef4444;">{num_menos_50}</b></div>
            <div class="table-card-row"><span>En Ceros (0 LE):</span> <b style="color:#991b1b;">{num_ceros}</b></div>
        </div>""",
        unsafe_allow_html=True,
    )

  with st.expander("🔍 Ver detalle de Asesores en Ceros (0 LE)", expanded=False):
    df_ceros_view = agts_full_eval[agts_full_eval["LE"] == 0][
        [col_agt_kpi, "Supervisor", "LE"]
    ].reset_index(drop=True)
    df_ceros_view.columns = ["Asesor", "Supervisor", "LE Efectivos"]
    st.dataframe(df_ceros_view, use_container_width=True, hide_index=True)

  st.divider()

  # -------------------------------------------------------------------------
  # 7. CUADRO REAL TIME X HORAS (CAMPAÑA GENERAL - SIN AJUSTES)
  # -------------------------------------------------------------------------
  st.subheader("📋 Cuadro Real Time x Horas")

  horas_ordenadas = sorted(list(pesos_base.keys()))
  if not df_vta_dia_rt.empty and "F_VTA_HOUR" in df_vta_dia_rt.columns:
    horas_reales = set(
        df_vta_dia_rt[df_vta_dia_rt["F_VTA_HOUR"] >= 0]["F_VTA_HOUR"].unique()
    )
    if horas_reales:
      horas_ordenadas = sorted(list(set(horas_ordenadas).union(horas_reales)))

  rows_rt_horas = []
  for h in horas_ordenadas:
    hora_str = f"{h if h <= 12 else h-12}:00 {'a.m.' if h < 12 else 'p.m.'}"
    peso_h = pesos_base.get(h, 0.0)
    meta_le_h = peso_h * rt_meta_dia_le

    sub_h = (
        df_vta_dia_rt[df_vta_dia_rt["F_VTA_HOUR"] == h]
        if not df_vta_dia_rt.empty
        else pd.DataFrame()
    )

    tram_h = float(len(sub_h))
    if not sub_h.empty:
      le_h = float((sub_h["ESTADO_CAT"] == "LEAD EFECTIVO").sum())
      no_cap_h = float((sub_h["ESTADO_CAT"] == "NO CAPTURADO").sum())
      no_cond_h = float((sub_h["ESTADO_CAT"] == "NO CONDICIONES").sum())
      otros_h = float((sub_h["ESTADO_CAT"] == "OTROS").sum())
    else:
      le_h = no_cap_h = no_cond_h = otros_h = 0.0

    pct_le_h = (le_h / tram_h) if tram_h > 0 else 0.0
    pct_cumpl_le_h = (le_h / meta_le_h) if meta_le_h > 0 else 0.0
    sph_h = (le_h / calc_asisten) if calc_asisten > 0 else 0.0

    rows_rt_horas.append({
        "Hora": hora_str,
        "Peso": peso_h,
        "Meta LE Hora": meta_le_h,
        "Trámites": tram_h,
        "LE": le_h,
        "No Cap": no_cap_h,
        "No Cond": no_cond_h,
        "Otros": otros_h,
        "% LE": pct_le_h,
        "% Cumpl Hora": pct_cumpl_le_h,
        "SPH": sph_h,
    })

  df_rt_horas = pd.DataFrame(rows_rt_horas)

  if not df_rt_horas.empty:
    tot_h = df_rt_horas.sum(numeric_only=True).to_dict()
    tot_h["Hora"] = "TOTAL"
    tot_h["Peso"] = sum(pesos_base.values())
    tot_h["Meta LE Hora"] = rt_meta_dia_le
    tot_h["% LE"] = (
        (tot_h["LE"] / tot_h["Trámites"]) if tot_h.get("Trámites", 0) > 0 else 0.0
    )
    tot_h["% Cumpl Hora"] = (
        (tot_h["LE"] / rt_meta_dia_le) if rt_meta_dia_le > 0 else 0.0
    )
    tot_h["SPH"] = (tot_h["LE"] / calc_asisten) if calc_asisten > 0 else 0.0

    df_rt_horas_full = pd.concat(
        [df_rt_horas, pd.DataFrame([tot_h])], ignore_index=True
    )

    format_rt_h = {
        "Peso": "{:.1%}",
        "Meta LE Hora": "{:,.1f}",
        "Trámites": "{:,.0f}",
        "LE": "{:,.0f}",
        "No Cap": "{:,.0f}",
        "No Cond": "{:,.0f}",
        "Otros": "{:,.0f}",
        "% LE": "{:.1%}",
        "% Cumpl Hora": "{:.1%}",
        "SPH": "{:.2f}",
    }

    def aplicar_condicionales_rt_horas(df_input):
      styles = pd.DataFrame("", index=df_input.index, columns=df_input.columns)
      for idx, row in df_input.iterrows():
        if row["Hora"] == "TOTAL":
          styles.loc[idx, :] = (
              "font-weight: bold; background-color: #f0f2f6; text-align:"
              " center !important;"
          )
          continue
        for col in df_input.columns:
          cell_style = "text-align: center !important;"
          val = row[col]
          if isinstance(val, (int, float, np.number)):
            if col == "LE":
              cell_style += " background-color: #eff6ff; color: #1d4ed8; font-weight: bold;"
            elif col == "% Cumpl Hora":
              if val >= 1.0:
                cell_style += " background-color: #dcfce7; color: #15803d; font-weight: bold;"
              elif val >= 0.7:
                cell_style += " background-color: #fef3c7; color: #b45309;"
              else:
                cell_style += " background-color: #fee2e2; color: #b91c1c;"
            elif col == "SPH":
              if val >= rt_sph_esperado:
                cell_style += " background-color: #dcfce7; color: #15803d; font-weight: bold;"
              else:
                cell_style += " background-color: #fee2e2; color: #b91c1c;"
          styles.loc[idx, col] = cell_style
      return styles

    styler_rt_h = (
        df_rt_horas_full.style.format(format_rt_h)
        .set_properties(**{"text-align": "center !important", "font-size": "12.5px"})
        .apply(aplicar_condicionales_rt_horas, axis=None)
    )

    st.dataframe(styler_rt_h, use_container_width=True, hide_index=True)

  st.divider()

  # -------------------------------------------------------------------------
  # 8. ANÁLISIS POR SUPERVISOR
  # -------------------------------------------------------------------------
  supervisores_tabla = (
      [sup_sel_rt]
      if sup_sel_rt != "Todos"
      else (sups_ventas_unicos + ["SIN SUPERVISOR"])
  )
  meta_dia_por_sup = {s: 0.0 for s in supervisores_tabla}

  for s in supervisores_tabla:
    p_s = prog_por_sup.get(s, 0)
    a_s = asist_por_sup.get(s, 0)
    if calc_asisten > 0 and a_s > 0:
      meta_dia_por_sup[s] = (a_s / calc_asisten) * rt_meta_dia_le
    elif calc_prog > 0 and p_s > 0:
      meta_dia_por_sup[s] = (p_s / calc_prog) * rt_meta_dia_le
    else:
      meta_dia_por_sup[s] = 0.0

# -------------------------------------------------------------------------
  # 8.2 TABLA 1: RESUMEN GENERAL DEL DÍA POR SUPERVISOR
  # -------------------------------------------------------------------------
  st.subheader("🧑‍💼 Resumen General del Día por Supervisor")

  def _norm_txt_sup(val):
    s = str(val).strip().upper()
    for orig, dest in [("Á", "A"), ("É", "E"), ("Í", "I"), ("Ó", "O"), ("Ú", "U"), ("Ñ", "N")]:
      s = s.replace(orig, dest)
    return " ".join(s.split())

  # 1. Tomar Programados y Asistencias de Malla Día igual que en Control Directo Malla Día por Supervisor2
  df_asig_sup = pd.DataFrame(columns=["Supervisor", "Programados", "Asistencias"])
  df_malla_para_sup = df_malla_dia_rt.copy()

  # Si el filtro superior no tiene malla para esa fecha, usar la fecha seleccionada en Control Directo Malla Día
  if df_malla_para_sup.empty and not df_malla_rt.empty and "FECHA_MALLA_N" in df_malla_rt.columns:
    op_malla_indep = st.session_state.get("rt_malla_fecha_sup2_indep")
    if op_malla_indep:
      try:
        f_indep = datetime.strptime(str(op_malla_indep)[:10], "%Y-%m-%d").date()
        df_malla_para_sup = df_malla_rt[df_malla_rt["FECHA_MALLA_N"] == f_indep].copy()
      except Exception:
        pass

  if not df_malla_para_sup.empty and "SUPERVISOR2_CLEAN" in df_malla_para_sup.columns:
    df_malla_valid_sup = df_malla_para_sup[
        ~df_malla_para_sup["SUPERVISOR2_CLEAN"].str.upper().isin(
            ["SIN SUPERVISOR", "NAN", "NONE", "-", "0", ""]
        )
    ].copy()

    if not df_malla_valid_sup.empty:
      df_asig_sup = (
          df_malla_valid_sup.groupby("SUPERVISOR2_CLEAN", as_index=False)
          .agg(
              Programados=("IS_PROG", "sum"),
              Asistencias=("IS_LOG", "sum"),
          )
          .rename(columns={"SUPERVISOR2_CLEAN": "Supervisor"})
      )
      # Dejar únicamente los supervisores con asignación
      df_asig_sup = df_asig_sup[
          (df_asig_sup["Programados"] > 0) | (df_asig_sup["Asistencias"] > 0)
      ].sort_values(by="Supervisor").reset_index(drop=True)

  if not df_asig_sup.empty:
    tot_prog_asig = int(df_asig_sup["Programados"].sum())
    tot_asist_asig = int(df_asig_sup["Asistencias"].sum())
    lista_sups_asignados = df_asig_sup["Supervisor"].tolist()

    # 2. Construir mapa Agente -> Supervisor2 desde Malla Día para rescatar trámites que vengan como SIN SUPERVISOR en Ventas
    map_agt_to_sup2 = {}
    if "AGENTE_MALLA_CLEAN" in df_malla_valid_sup.columns:
      for _, r_m in df_malla_valid_sup.iterrows():
        agt_m = _norm_txt_sup(r_m["AGENTE_MALLA_CLEAN"])
        sup_m = str(r_m["SUPERVISOR2_CLEAN"]).strip()
        if agt_m and agt_m not in ["NAN", "NONE", "-", "0"]:
          map_agt_to_sup2[agt_m] = sup_m

    def _resolver_supervisor_fila_vta(row_v):
      # Prioridad 1: cruce directo por nombre de Agente contra Malla Día (Supervisor2)
      agt_v = _norm_txt_sup(row_v.get("agente", ""))
      if agt_v in map_agt_to_sup2:
        return map_agt_to_sup2[agt_v]
      if agt_v and map_agt_to_sup2:
        tokens_a = set(w for w in agt_v.split() if len(w) > 1)
        if len(tokens_a) >= 2:
          best_s = None
          best_c = 0
          for agt_k, sup_v in map_agt_to_sup2.items():
            c_tok = len(tokens_a.intersection(set(w for w in agt_k.split() if len(w) > 1)))
            if c_tok > best_c and c_tok >= 2:
              best_c = c_tok
              best_s = sup_v
          if best_s:
            return best_s

      # Prioridad 2: cruce por columna Supervisor de Ventas contra Supervisores asignados en Malla Día
      sup_v_raw = str(row_v.get("Supervisor", "")).strip()
      sup_v_norm = _norm_txt_sup(sup_v_raw)
      for s_asig in lista_sups_asignados:
        if _norm_txt_sup(s_asig) == sup_v_norm:
          return s_asig
      llave_tok = obtener_llave_supervisor(sup_v_raw, lista_sups_asignados)
      if llave_tok != "SIN SUPERVISOR":
        return llave_tok

      return "NO_ASIGNADO"

    df_vta_sup_eval = df_vta_dia_rt.copy()
    if not df_vta_sup_eval.empty:
      df_vta_sup_eval["SUP_ASIG_MALLA"] = df_vta_sup_eval.apply(_resolver_supervisor_fila_vta, axis=1)

    rows_sup_gen = []
    for _, r_sup in df_asig_sup.iterrows():
      sup = str(r_sup["Supervisor"]).strip()
      prog_sup_d = int(r_sup["Programados"])
      asist_sup_d = int(r_sup["Asistencias"])

      sub_sup = (
          df_vta_sup_eval[df_vta_sup_eval["SUP_ASIG_MALLA"] == sup]
          if not df_vta_sup_eval.empty
          else pd.DataFrame()
      )

      tram_g = float(len(sub_sup))
      if not sub_sup.empty:
        le_g = float((sub_sup["ESTADO_CAT"] == "LEAD EFECTIVO").sum())
        no_cap_g = float((sub_sup["ESTADO_CAT"] == "NO CAPTURADO").sum())
        no_cond_g = float((sub_sup["ESTADO_CAT"] == "NO CONDICIONES").sum())
        otros_g = float((sub_sup["ESTADO_CAT"] == "OTROS").sum())
      else:
        le_g = no_cap_g = no_cond_g = otros_g = 0.0

      if tot_asist_asig > 0 and asist_sup_d > 0:
        meta_sup_d = (asist_sup_d / tot_asist_asig) * rt_meta_dia_le
      elif tot_prog_asig > 0 and prog_sup_d > 0:
        meta_sup_d = (prog_sup_d / tot_prog_asig) * rt_meta_dia_le
      else:
        meta_sup_d = 0.0

      pct_le_g = (le_g / tram_g) if tram_g > 0 else 0.0
      pct_cumpl_g = (le_g / meta_sup_d) if meta_sup_d > 0 else 0.0
      sph_g = (le_g / asist_sup_d) if asist_sup_d > 0 else 0.0

      rows_sup_gen.append({
          "Supervisor": sup,
          "Asesores Programados": prog_sup_d,
          "Asesores Asisten": asist_sup_d,
          "Meta Día LE": meta_sup_d,
          "Trámites": tram_g,
          "LE": le_g,
          "No Cap": no_cap_g,
          "No Cond": no_cond_g,
          "Otros": otros_g,
          "% LE": pct_le_g,
          "% Cumpl Día": pct_cumpl_g,
          "SPH": sph_g,
      })

    df_sup_gen = pd.DataFrame(rows_sup_gen)

    tot_prog_g = int(df_sup_gen["Asesores Programados"].sum())
    tot_asist_g = int(df_sup_gen["Asesores Asisten"].sum())
    tot_meta_g = float(df_sup_gen["Meta Día LE"].sum())
    tot_tram_g = float(df_sup_gen["Trámites"].sum())
    tot_le_g = float(df_sup_gen["LE"].sum())
    tot_nocap_g = float(df_sup_gen["No Cap"].sum())
    tot_nocond_g = float(df_sup_gen["No Cond"].sum())
    tot_otros_g = float(df_sup_gen["Otros"].sum())

    tot_sup_g = {
        "Supervisor": "TOTAL GENERAL",
        "Asesores Programados": tot_prog_g,
        "Asesores Asisten": tot_asist_g,
        "Meta Día LE": tot_meta_g,
        "Trámites": tot_tram_g,
        "LE": tot_le_g,
        "No Cap": tot_nocap_g,
        "No Cond": tot_nocond_g,
        "Otros": tot_otros_g,
        "% LE": (tot_le_g / tot_tram_g) if tot_tram_g > 0 else 0.0,
        "% Cumpl Día": (tot_le_g / tot_meta_g) if tot_meta_g > 0 else 0.0,
        "SPH": (tot_le_g / tot_asist_g) if tot_asist_g > 0 else 0.0,
    }

    df_sup_gen_full = pd.concat(
        [df_sup_gen, pd.DataFrame([tot_sup_g])], ignore_index=True
    )

    format_sup_gen = {
        "Asesores Programados": "{:,.0f}",
        "Asesores Asisten": "{:,.0f}",
        "Meta Día LE": "{:,.1f}",
        "Trámites": "{:,.0f}",
        "LE": "{:,.0f}",
        "No Cap": "{:,.0f}",
        "No Cond": "{:,.0f}",
        "Otros": "{:,.0f}",
        "% LE": "{:.1%}",
        "% Cumpl Día": "{:.1%}",
        "SPH": "{:.2f}",
    }

    def aplicar_condicionales_sup_gen(df_input):
      styles = pd.DataFrame("", index=df_input.index, columns=df_input.columns)
      for idx, row in df_input.iterrows():
        if row["Supervisor"] == "TOTAL GENERAL":
          styles.loc[idx, :] = (
              "font-weight: bold; background-color: #f0f2f6; text-align:"
              " center !important;"
          )
          continue
        for col in df_input.columns:
          cell_style = "text-align: center !important;"
          val = row[col]
          if isinstance(val, (int, float, np.number)):
            if col == "LE":
              cell_style += " background-color: #eff6ff; color: #1d4ed8; font-weight: bold;"
            elif col == "% Cumpl Día":
              if val >= 1.0:
                cell_style += " background-color: #dcfce7; color: #15803d; font-weight: bold;"
              elif val >= 0.7:
                cell_style += " background-color: #fef3c7; color: #b45309;"
              else:
                cell_style += " background-color: #fee2e2; color: #b91c1c;"
            elif col == "SPH":
              if val >= rt_sph_esperado:
                cell_style += " background-color: #dcfce7; color: #15803d; font-weight: bold;"
              else:
                cell_style += " background-color: #fee2e2; color: #b91c1c;"
          styles.loc[idx, col] = cell_style
      return styles

    styler_sup_gen = (
        df_sup_gen_full.style.format(format_sup_gen)
        .set_properties(**{"text-align": "center !important", "font-size": "13px"})
        .apply(aplicar_condicionales_sup_gen, axis=None)
    )

    st.dataframe(styler_sup_gen, use_container_width=True, hide_index=True)
  else:
    st.info("No hay supervisores con asignación en Malla Día para la fecha seleccionada.")
  # -------------------------------------------------------------------------
  # 8.3 TABLA 2: RESUMEN REAL TIME POR HORA Y SUPERVISOR (SIN AJUSTES)
  # -------------------------------------------------------------------------
  st.subheader("⏰ Resumen Real Time por Hora y Supervisor")

  col_f_sup_sub1, _ = st.columns([2, 2])
  with col_f_sup_sub1:
    sup_filtro_tabla = st.selectbox(
        "🔍 Filtrar Tabla Horaria por Supervisor:",
        options=["Todos"] + supervisores_tabla,
        index=0,
        key="rt_sup_filtro_tabla_horaria",
    )

  sups_eval_horaria = (
      supervisores_tabla if sup_filtro_tabla == "Todos" else [sup_filtro_tabla]
  )

  rows_rt_sup = []
  for sup in sups_eval_horaria:
    sup_clean_key = sup.strip().upper()
    if sup == "GENERAL":
      sub_sup_vta = df_vta_dia_rt.copy()
    else:
      sub_sup_vta = (
          df_vta_dia_rt[df_vta_dia_rt["SUP_CLEAN"] == sup_clean_key]
          if not df_vta_dia_rt.empty
          else pd.DataFrame()
      )

    meta_sup_d = meta_dia_por_sup.get(sup, 0.0)
    asist_sup_d = asist_por_sup.get(sup, 0)

    for h in horas_ordenadas:
      hora_str = f"{h if h <= 12 else h-12}:00 {'a.m.' if h < 12 else 'p.m.'}"
      peso_h = pesos_base.get(h, 0.0)
      meta_le_sup_h = peso_h * meta_sup_d

      sub_sup_h = (
          sub_sup_vta[sub_sup_vta["F_VTA_HOUR"] == h]
          if not sub_sup_vta.empty
          else pd.DataFrame()
      )

      tram_s = float(len(sub_sup_h))
      if not sub_sup_h.empty:
        le_s = float((sub_sup_h["ESTADO_CAT"] == "LEAD EFECTIVO").sum())
        no_cap_s = float((sub_sup_h["ESTADO_CAT"] == "NO CAPTURADO").sum())
        no_cond_s = float((sub_sup_h["ESTADO_CAT"] == "NO CONDICIONES").sum())
        otros_s = float((sub_sup_h["ESTADO_CAT"] == "OTROS").sum())
      else:
        le_s = no_cap_s = no_cond_s = otros_s = 0.0

      pct_le_s = (le_s / tram_s) if tram_s > 0 else 0.0
      pct_cumpl_sup_h = (le_s / meta_le_sup_h) if meta_le_sup_h > 0 else 0.0
      sph_s = (le_s / asist_sup_d) if asist_sup_d > 0 else 0.0

      rows_rt_sup.append({
          "Supervisor": sup,
          "Hora": hora_str,
          "Meta LE Sup Hora": meta_le_sup_h,
          "Trámites": tram_s,
          "LE": le_s,
          "No Cap": no_cap_s,
          "No Cond": no_cond_s,
          "Otros": otros_s,
          "% LE": pct_le_s,
          "% Cumpl Hora": pct_cumpl_sup_h,
          "SPH": sph_s,
      })

  df_rt_sup = pd.DataFrame(rows_rt_sup)

  if not df_rt_sup.empty:
    tot_sup_rt = df_rt_sup.sum(numeric_only=True).to_dict()
    tot_sup_rt["Supervisor"] = "TOTAL GENERAL"
    tot_sup_rt["Hora"] = "TOTAL"

    meta_total_tabla = sum([meta_dia_por_sup.get(s, 0) for s in sups_eval_horaria])
    asist_total_tabla = sum([asist_por_sup.get(s, 0) for s in sups_eval_horaria])

    tot_sup_rt["Meta LE Sup Hora"] = meta_total_tabla
    tot_sup_rt["% LE"] = (
        (tot_sup_rt["LE"] / tot_sup_rt["Trámites"])
        if tot_sup_rt.get("Trámites", 0) > 0
        else 0.0
    )
    tot_sup_rt["% Cumpl Hora"] = (
        (tot_sup_rt["LE"] / meta_total_tabla) if meta_total_tabla > 0 else 0.0
    )
    tot_sup_rt["SPH"] = (
        (tot_sup_rt["LE"] / asist_total_tabla) if asist_total_tabla > 0 else 0.0
    )

    df_rt_sup_full = pd.concat(
        [df_rt_sup, pd.DataFrame([tot_sup_rt])], ignore_index=True
    )

    format_rt_sup = {
        "Meta LE Sup Hora": "{:,.1f}",
        "Trámites": "{:,.0f}",
        "LE": "{:,.0f}",
        "No Cap": "{:,.0f}",
        "No Cond": "{:,.0f}",
        "Otros": "{:,.0f}",
        "% LE": "{:.1%}",
        "% Cumpl Hora": "{:.1%}",
        "SPH": "{:.2f}",
    }

    def aplicar_condicionales_rt_sup(df_input):
      styles = pd.DataFrame("", index=df_input.index, columns=df_input.columns)
      for idx, row in df_input.iterrows():
        if row["Supervisor"] == "TOTAL GENERAL":
          styles.loc[idx, :] = (
              "font-weight: bold; background-color: #f0f2f6; text-align:"
              " center !important;"
          )
          continue
        for col in df_input.columns:
          cell_style = "text-align: center !important;"
          val = row[col]
          if isinstance(val, (int, float, np.number)):
            if col == "LE":
              cell_style += " background-color: #eff6ff; color: #1d4ed8; font-weight: bold;"
            elif col == "% Cumpl Hora":
              if val >= 1.0:
                cell_style += " background-color: #dcfce7; color: #15803d; font-weight: bold;"
              elif val >= 0.7:
                cell_style += " background-color: #fef3c7; color: #b45309;"
              else:
                cell_style += " background-color: #fee2e2; color: #b91c1c;"
            elif col == "SPH":
              if val >= rt_sph_esperado:
                cell_style += " background-color: #dcfce7; color: #15803d; font-weight: bold;"
              else:
                cell_style += " background-color: #fee2e2; color: #b91c1c;"
          styles.loc[idx, col] = cell_style
      return styles

    styler_rt_sup = (
        df_rt_sup_full.style.format(format_rt_sup)
        .set_properties(**{"text-align": "center !important", "font-size": "12px"})
        .apply(aplicar_condicionales_rt_sup, axis=None)
    )

    st.dataframe(
        styler_rt_sup, use_container_width=True, height=500, hide_index=True
    )

  st.divider()

  # -------------------------------------------------------------------------
  # 8.4 📋 CONTROL DIRECTO MALLA DÍA POR SUPERVISOR2 (FILTRO INDEPENDIENTE)
  # -------------------------------------------------------------------------
  st.subheader("📋 Control Directo Malla Día por Supervisor2")
  st.caption(
      "Cruce directo sobre Malla Día usando Columna N (Fecha) y última columna (Supervisor2), con filtro de fecha independiente."
  )

  if not df_malla_rt.empty and "FECHA_MALLA_N" in df_malla_rt.columns:
    fechas_unicas_malla = sorted([
        f for f in df_malla_rt["FECHA_MALLA_N"].dropna().unique()
        if isinstance(f, date) and 2000 <= f.year <= 2100
    ])

    if fechas_unicas_malla:
      opciones_fecha_map = {
          f"{f.strftime('%Y-%m-%d')} ({pd.to_datetime(f).strftime('%A')})": f
          for f in fechas_unicas_malla
      }
      lista_opciones_f = list(opciones_fecha_map.keys())

      # Seleccionar por defecto hoy si existe, si no la fecha más reciente <= hoy
      if date.today() in fechas_unicas_malla:
        idx_def_malla = fechas_unicas_malla.index(date.today())
      else:
        fechas_pasadas_m = [f for f in fechas_unicas_malla if f <= date.today()]
        idx_def_malla = (
            fechas_unicas_malla.index(fechas_pasadas_m[-1])
            if fechas_pasadas_m
            else len(fechas_unicas_malla) - 1
        )

      col_f1, _ = st.columns([2, 2])
      with col_f1:
        opcion_sel = st.selectbox(
            "📅 Fecha Exclusiva Malla Día:",
            options=lista_opciones_f,
            index=idx_def_malla,
            key="rt_malla_fecha_sup2_indep",
        )

      fecha_sel_dt = opciones_fecha_map[opcion_sel]
      df_calc_m = df_malla_rt[df_malla_rt["FECHA_MALLA_N"] == fecha_sel_dt].copy()

      if not df_calc_m.empty and "SUPERVISOR2_CLEAN" in df_calc_m.columns:
        resumen_sup2 = df_calc_m.groupby("SUPERVISOR2_CLEAN", as_index=False).agg(
            Programados=("IS_PROG", "sum"),
            Asistencias=("IS_LOG", "sum"),
            Ausencias_Col=("IS_AUS", "sum"),
        ).rename(columns={"SUPERVISOR2_CLEAN": "Supervisor2"})

        # Misma regla de Ausencias que en 👥 Asistencia del Día y Módulo 1 (sin negativos)
        aus_diff_s2 = (resumen_sup2["Programados"] - resumen_sup2["Asistencias"]).clip(lower=0)
        resumen_sup2["Ausencias"] = np.where(
            resumen_sup2["Ausencias_Col"] > 0,
            resumen_sup2["Ausencias_Col"],
            aus_diff_s2,
        )
        resumen_sup2 = resumen_sup2.drop(columns=["Ausencias_Col"])

        # Fórmula solicitada: Ausencias / Programados en % con 1 decimal
        resumen_sup2["% Ausentismo"] = np.where(
            resumen_sup2["Programados"] > 0,
            resumen_sup2["Ausencias"] / resumen_sup2["Programados"],
            0.0,
        )

        resumen_sup2 = resumen_sup2.sort_values(by="Supervisor2").reset_index(drop=True)

        tot_p = int(resumen_sup2["Programados"].sum())
        tot_a = int(resumen_sup2["Asistencias"].sum())
        tot_aus = int(resumen_sup2["Ausencias"].sum())
        tot_pct = (tot_aus / tot_p) if tot_p > 0 else 0.0

        df_tot = pd.DataFrame([{
            "Supervisor2": "TOTAL GENERAL",
            "Programados": tot_p,
            "Asistencias": tot_a,
            "Ausencias": tot_aus,
            "% Ausentismo": tot_pct,
        }])

        df_final_sup2 = pd.concat([resumen_sup2, df_tot], ignore_index=True)

        format_dict_s2 = {
            "Programados": "{:,.0f}",
            "Asistencias": "{:,.0f}",
            "Ausencias": "{:,.0f}",
            "% Ausentismo": "{:.1%}",
        }

        def aplicar_estilos_s2(df_in):
          styles = pd.DataFrame("", index=df_in.index, columns=df_in.columns)
          for idx, row in df_in.iterrows():
            if row["Supervisor2"] == "TOTAL GENERAL":
              styles.loc[idx, :] = (
                  "font-weight: bold; background-color: #f0f2f6; text-align:"
                  " center !important;"
              )
              continue
            for col in df_in.columns:
              cell_style = "text-align: center !important;"
              val = row[col]
              if col == "% Ausentismo" and isinstance(val, (int, float, np.number)):
                if val > 0.05:
                  cell_style += " background-color: #fee2e2; color: #b91c1c; font-weight: bold;"
                else:
                  cell_style += " background-color: #dcfce7; color: #15803d; font-weight: bold;"
              styles.loc[idx, col] = cell_style
          return styles

        styler_s2 = (
            df_final_sup2.style.format(format_dict_s2)
            .set_properties(**{"text-align": "center !important", "font-size": "13px"})
            .apply(aplicar_estilos_s2, axis=None)
        )

        st.dataframe(styler_s2, use_container_width=True, hide_index=True)
      else:
        st.info(
            f"Sin registros cargados en Malla Día para la fecha seleccionada ({fecha_sel_dt.strftime('%Y-%m-%d')})."
        )
    else:
      st.warning("No se encontraron fechas válidas en la Columna N de Malla Día.")
  else:
    st.error("No se encontró información cargada en 'malla_día.parquet'.")
