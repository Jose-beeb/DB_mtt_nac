"""Pruebas de calidad de datos para el CSV limpio listo para Power BI."""

from __future__ import annotations

import re
from pathlib import Path

import pandas as pd

CLEAN_CSV = Path(__file__).resolve().parent.parent / "data" / "processed" / "datos_limpios_bi.csv"

EXPECTED_COLUMNS = [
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

VALID_PROVINCIAS = {
    "Orellana",
    "Pichincha",
    "El Oro",
    "Guayas",
    "Azuay",
    "Sucumbíos",
    "Manabí",
    "Tungurahua",
    "Loja",
    "Imbabura",
}


def _cargar_df() -> pd.DataFrame:
    assert CLEAN_CSV.exists(), f"No existe el archivo limpio: {CLEAN_CSV}"
    return pd.read_csv(CLEAN_CSV, encoding="utf-8-sig")


def test_archivo_y_columnas() -> None:
    df = _cargar_df()
    assert len(df) == 300
    assert list(df.columns) == EXPECTED_COLUMNS


def test_sin_duplicados_ni_nulos() -> None:
    df = _cargar_df()
    assert df["ID_Orden"].duplicated().sum() == 0
    assert df.isna().sum().sum() == 0


def test_fechas_y_geografia_ecuador() -> None:
    df = _cargar_df()
    iso_re = re.compile(r"^\d{4}-\d{2}-\d{2}$")
    assert df["Fecha_Reporte"].astype(str).map(lambda x: bool(iso_re.match(x))).all()
    assert set(df["Provincia"].unique()).issubset(VALID_PROVINCIAS)
    assert (df["Pais"] == "Ecuador").all()
    assert df["Ubicacion_Mapa"].astype(str).str.endswith(", Ecuador").all()


def test_metricas_numericas_y_catalogos() -> None:
    df = _cargar_df()
    for col in ("Horas_Parada", "Tiempo_Respuesta_Hrs", "Costo_USD"):
        assert pd.api.types.is_numeric_dtype(df[col])
        assert (df[col] >= 0).all()
    assert set(df["Tipo_Mantenimiento"].unique()).issubset({"Preventivo", "Correctivo"})
    assert set(df["Estado"].unique()).issubset({"Operativo", "En Alerta", "Fuera de Servicio"})
    assert set(df["Cumple_SLA_72h"].unique()).issubset({"Sí", "No"})
