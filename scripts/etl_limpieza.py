"""Pipeline ETL con pandas para limpiar reportes de mantenimiento de campo.

Entrada:  data/raw/reportes_campo_raw.csv
Salida:   data/processed/datos_limpios_bi.csv (UTF-8 con BOM para Power BI/Excel)
          reports/calidad_datos.json (métricas auditables de limpieza)
"""

from __future__ import annotations

import json
import re
import unicodedata
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent
RAW_CSV = BASE_DIR / "data" / "raw" / "reportes_campo_raw.csv"
CLEAN_CSV = BASE_DIR / "data" / "processed" / "datos_limpios_bi.csv"
QUALITY_JSON = BASE_DIR / "reports" / "calidad_datos.json"

MAPA_PROVINCIAS = {
    "orellana": "Orellana",
    "el coca": "Orellana",
    "coca": "Orellana",
    "pichincha": "Pichincha",
    "el oro": "El Oro",
    "guayas": "Guayas",
    "azuay": "Azuay",
    "sucumbios": "Sucumbíos",
    "manabi": "Manabí",
    "tungurahua": "Tungurahua",
    "loja": "Loja",
    "imbabura": "Imbabura",
}

MAPA_ACTIVOS = {
    "planta osmosis": "Planta Ósmosis",
    "generador electrico": "Generador Eléctrico",
    "sistema hidroneumatico": "Sistema Hidroneumático",
    "equipo critico": "Equipo Crítico",
    "tablero electrico / ups": "Tablero Eléctrico / UPS",
}

MAPA_MANTENIMIENTO = {
    "preventivo": "Preventivo",
    "correctivo": "Correctivo",
}

MAPA_ESTADO = {
    "operativo": "Operativo",
    "en alerta": "En Alerta",
    "fuera de servicio": "Fuera de Servicio",
}

ISO_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
NUMERIC_COLS = ["Horas_Parada", "Tiempo_Respuesta_Hrs", "Costo_USD"]
NULL_TOKENS = {"", "na", "n/a", "null", "none", "nan", "-"}


def _clave_texto(valor: str) -> str:
    """Normaliza espacios, mayúsculas y tildes para matching determinista."""
    limpio = " ".join(str(valor).strip().split()).lower()
    sin_tildes = "".join(
        ch for ch in unicodedata.normalize("NFD", limpio) if unicodedata.category(ch) != "Mn"
    )
    return sin_tildes


def _estandarizar_fecha(valor: str) -> tuple[str, bool]:
    texto = str(valor).strip()
    if ISO_DATE_RE.match(texto):
        return texto, False
    for fmt in ("%d/%m/%Y", "%d-%m-%Y", "%Y/%m/%d"):
        try:
            return datetime.strptime(texto, fmt).strftime("%Y-%m-%d"), True
        except ValueError:
            continue
    dt = pd.to_datetime(texto, dayfirst=True, errors="coerce")
    if pd.isna(dt):
        raise ValueError(f"Fecha no válida encontrada: {valor!r}")
    return dt.strftime("%Y-%m-%d"), True


def _limpiar_numero(valor: str) -> tuple[float | None, bool]:
    texto = str(valor).strip()
    if texto.lower() in NULL_TOKENS:
        return None, False
    tenia_coma = "," in texto
    normalizado = texto.replace(",", ".")
    numero = pd.to_numeric(normalizado, errors="coerce")
    if pd.isna(numero):
        return None, tenia_coma
    return float(numero), tenia_coma


def ejecutar_etl(raw_path: Path = RAW_CSV, clean_path: Path = CLEAN_CSV, quality_path: Path = QUALITY_JSON) -> dict:
    df = pd.read_csv(raw_path, dtype=str, keep_default_na=False)
    filas_entrada = len(df)

    # 1. Eliminar IDs duplicados conservando la primera ocurrencia
    df["ID_Orden"] = df["ID_Orden"].str.strip()
    antes_dup = len(df)
    df = df.drop_duplicates(subset=["ID_Orden"], keep="first").copy()
    duplicados_eliminados = antes_dup - len(df)

    # 2. Normalizar textos categóricos
    prov_orig = df["Provincia"].copy()
    df["Provincia"] = df["Provincia"].map(lambda v: MAPA_PROVINCIAS.get(_clave_texto(v), " ".join(v.strip().split()).title()))
    provincias_normalizadas = int((prov_orig != df["Provincia"]).sum())

    activo_orig = df["Tipo_Activo"].copy()
    df["Tipo_Activo"] = df["Tipo_Activo"].map(lambda v: MAPA_ACTIVOS.get(_clave_texto(v), " ".join(v.strip().split()).title()))
    activos_normalizados = int((activo_orig != df["Tipo_Activo"]).sum())

    mant_orig = df["Tipo_Mantenimiento"].copy()
    df["Tipo_Mantenimiento"] = df["Tipo_Mantenimiento"].map(
        lambda v: MAPA_MANTENIMIENTO.get(_clave_texto(v), " ".join(v.strip().split()).title())
    )
    mantenimientos_normalizados = int((mant_orig != df["Tipo_Mantenimiento"]).sum())

    estado_orig = df["Estado"].copy()
    df["Estado"] = df["Estado"].map(lambda v: MAPA_ESTADO.get(_clave_texto(v), " ".join(v.strip().split()).title()))
    estados_normalizados = int((estado_orig != df["Estado"]).sum())

    # 3. Estandarizar fechas a ISO YYYY-MM-DD
    fechas_res = df["Fecha_Reporte"].map(_estandarizar_fecha)
    df["Fecha_Reporte"] = fechas_res.map(lambda x: x[0])
    fechas_estandarizadas = int(fechas_res.map(lambda x: x[1]).sum())

    # 4. Convertir columnas numéricas (comas -> puntos) e imputar nulos por mediana de grupo
    decimales_corregidos = 0
    for col in NUMERIC_COLS:
        parsed = df[col].map(_limpiar_numero)
        df[col] = parsed.map(lambda x: x[0]).astype(float)
        decimales_corregidos += int(parsed.map(lambda x: x[1]).sum())

    nulos_imputados = 0
    # Horas_Parada: mediana por Tipo_Mantenimiento
    mask_parada = df["Horas_Parada"].isna()
    nulos_imputados += int(mask_parada.sum())
    df["Horas_Parada"] = df["Horas_Parada"].fillna(
        df.groupby("Tipo_Mantenimiento")["Horas_Parada"].transform("median")
    )
    df["Horas_Parada"] = df["Horas_Parada"].fillna(df["Horas_Parada"].median()).clip(lower=0.0).round(2)

    # Tiempo_Respuesta_Hrs y Costo_USD: mediana por Tipo_Activo
    for col in ("Tiempo_Respuesta_Hrs", "Costo_USD"):
        mask = df[col].isna()
        nulos_imputados += int(mask.sum())
        df[col] = df[col].fillna(df.groupby("Tipo_Activo")[col].transform("median"))
        df[col] = df[col].fillna(df[col].median()).clip(lower=0.0).round(2)

    # 5. Columnas derivadas para Power BI (mapa preciso en Ecuador + SLA)
    df["Pais"] = "Ecuador"
    df["Ubicacion_Mapa"] = df["Provincia"] + ", Ecuador"
    df["Cumple_SLA_72h"] = df["Tiempo_Respuesta_Hrs"].map(lambda h: "Sí" if h <= 72.0 else "No")

    # Orden estable por ID_Orden
    df = df.sort_values("ID_Orden").reset_index(drop=True)

    columnas_finales = [
        "ID_Orden",
        "Fecha_Reporte",
        "Provincia",
        "Pais",
        "Ubicacion_Mapa",
        "Tipo_Activo",
        "Tipo_Mantenimiento",
        "Estado",
        "Horas_Parada",
        "Tiempo_Respuesta_Hrs",
        "Cumple_SLA_72h",
        "Costo_USD",
    ]
    df = df[columnas_finales]

    clean_path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(clean_path, index=False, encoding="utf-8-sig")

    total_correcciones = (
        duplicados_eliminados
        + provincias_normalizadas
        + activos_normalizados
        + mantenimientos_normalizados
        + estados_normalizados
        + fechas_estandarizadas
        + decimales_corregidos
        + nulos_imputados
    )

    reporte = {
        "generado_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "archivo_entrada": str(raw_path),
        "archivo_salida": str(clean_path),
        "filas_entrada": filas_entrada,
        "filas_salida": int(len(df)),
        "duplicados_eliminados": int(duplicados_eliminados),
        "provincias_normalizadas": provincias_normalizadas,
        "activos_normalizados": activos_normalizados,
        "mantenimientos_normalizados": mantenimientos_normalizados,
        "estados_normalizados": estados_normalizados,
        "fechas_estandarizadas": fechas_estandarizadas,
        "decimales_corregidos": decimales_corregidos,
        "nulos_imputados": nulos_imputados,
        "total_correcciones_aplicadas": int(total_correcciones),
        "provincias_unicas": sorted(df["Provincia"].unique().tolist()),
        "rango_fechas": {
            "min": str(df["Fecha_Reporte"].min()),
            "max": str(df["Fecha_Reporte"].max()),
        },
        "cumplimiento_sla_72h_pct": round(float((df["Cumple_SLA_72h"] == "Sí").mean() * 100), 2),
    }

    quality_path.parent.mkdir(parents=True, exist_ok=True)
    quality_path.write_text(json.dumps(reporte, ensure_ascii=False, indent=2), encoding="utf-8")

    print("=== RESUMEN DE CALIDAD DE DATOS (ETL) ===")
    print(f"Filas procesadas (raw):      {filas_entrada}")
    print(f"Filas limpias exportadas:    {len(df)}")
    print(f"Duplicados eliminados:       {duplicados_eliminados}")
    print(f"Provincias normalizadas:     {provincias_normalizadas}")
    print(f"Activos normalizados:        {activos_normalizados}")
    print(f"Mantenimientos normalizados: {mantenimientos_normalizados}")
    print(f"Estados normalizados:        {estados_normalizados}")
    print(f"Fechas estandarizadas (ISO): {fechas_estandarizadas}")
    print(f"Comas decimales corregidas:  {decimales_corregidos}")
    print(f"Nulos numéricos imputados:   {nulos_imputados}")
    print(f"Total correcciones:          {total_correcciones}")
    print(f"Cumplimiento SLA (<=72 h):   {reporte['cumplimiento_sla_72h_pct']}%")
    print(f"Salida CSV:                  {clean_path}")
    print(f"Log JSON:                    {quality_path}")
    return reporte


if __name__ == "__main__":
    ejecutar_etl()
