"""Genera un CSV crudo ('sucio') con 300 órdenes de mantenimiento simuladas.

Regla de oro: 100% datos sintéticos (cero información clínica o real).
Incluye errores típicos de campo: duplicados, comas decimales, fechas mezcladas,
nombres inconsistentes ('el coca' vs 'Orellana') y valores nulos/inválidos.
"""

from __future__ import annotations

import csv
import random
from datetime import date, timedelta
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
RAW_CSV = BASE_DIR / "data" / "raw" / "reportes_campo_raw.csv"

PROVINCIAS_PESOS = [
    ("Orellana", 0.14),
    ("Pichincha", 0.18),
    ("El Oro", 0.13),
    ("Guayas", 0.14),
    ("Azuay", 0.09),
    ("Sucumbíos", 0.08),
    ("Manabí", 0.08),
    ("Tungurahua", 0.06),
    ("Loja", 0.05),
    ("Imbabura", 0.05),
]

PROVINCIAS_SUCIAS: dict[str, list[str]] = {
    "Orellana": ["el coca", "El Coca", "orellana ", "ORELLANA", "coca"],
    "Pichincha": ["PICHINCHA", "pichincha ", " Pichincha"],
    "El Oro": ["el oro", "EL ORO", "el oro "],
    "Guayas": ["guayas ", "GUAYAS", "guayas"],
    "Azuay": ["azuay", "AZUAY "],
    "Sucumbíos": ["sucumbios", "SUCUMBIOS", "sucumbíos "],
    "Manabí": ["manabi", "MANABI", "manabí "],
    "Tungurahua": ["tungurahua", " TUNGURAHUA"],
    "Loja": ["loja ", "LOJA"],
    "Imbabura": ["imbabura", "IMBABURA "],
}

TIPOS_ACTIVO = [
    "Planta Ósmosis",
    "Generador Eléctrico",
    "Sistema Hidroneumático",
    "Equipo Crítico",
    "Tablero Eléctrico / UPS",
]

ACTIVOS_SUCIOS: dict[str, list[str]] = {
    "Planta Ósmosis": ["planta osmosis", "PLANTA ÓSMOSIS", "planta ósmosis "],
    "Generador Eléctrico": ["generador electrico", "GENERADOR ELÉCTRICO", "generador eléctrico "],
    "Sistema Hidroneumático": ["sistema hidroneumatico", "sistema hidroneumático "],
    "Equipo Crítico": ["equipo critico", "EQUIPO CRÍTICO", "equipo crítico "],
    "Tablero Eléctrico / UPS": ["tablero electrico / ups", "TABLERO ELÉCTRICO / UPS"],
}

MANTENIMIENTO_SUCIO: dict[str, list[str]] = {
    "Preventivo": ["preventivo", "PREVENTIVO", "Preventivo "],
    "Correctivo": ["correctivo", "CORRECTIVO", " Correctivo"],
}

ESTADO_SUCIO: dict[str, list[str]] = {
    "Operativo": ["operativo", "OPERATIVO", "Operativo "],
    "En Alerta": ["en alerta", "EN ALERTA", "en  alerta"],
    "Fuera de Servicio": ["fuera de servicio", "FUERA DE SERVICIO", " fuera de servicio"],
}

COSTO_BASE: dict[str, tuple[float, float]] = {
    "Planta Ósmosis": (180.0, 950.0),
    "Generador Eléctrico": (140.0, 780.0),
    "Sistema Hidroneumático": (90.0, 480.0),
    "Equipo Crítico": (160.0, 1100.0),
    "Tablero Eléctrico / UPS": (80.0, 520.0),
}

FIELDNAMES = [
    "ID_Orden",
    "Fecha_Reporte",
    "Provincia",
    "Tipo_Activo",
    "Tipo_Mantenimiento",
    "Estado",
    "Horas_Parada",
    "Tiempo_Respuesta_Hrs",
    "Costo_USD",
]


def _pick_weighted(rng: random.Random, items: list[tuple[str, float]]) -> str:
    values = [x[0] for x in items]
    weights = [x[1] for x in items]
    return rng.choices(values, weights=weights, k=1)[0]


def _format_date_dirty(rng: random.Random, dt: date) -> str:
    roll = rng.random()
    if roll < 0.65:
        return dt.strftime("%Y-%m-%d")
    if roll < 0.85:
        return dt.strftime("%d/%m/%Y")
    return dt.strftime("%d-%m-%Y")


def _format_numeric_dirty(rng: random.Random, value: float) -> str:
    roll = rng.random()
    if roll < 0.05:
        return rng.choice(["", "N/A", "null"])
    formatted = f"{value:.2f}"
    if roll < 0.25:
        return formatted.replace(".", ",")
    return formatted


def generar_filas(n_registros: int = 300, seed: int = 42) -> list[dict[str, str]]:
    rng = random.Random(seed)
    start_date = date(2026, 1, 1)
    end_date = date(2026, 11, 30)
    total_days = (end_date - start_date).days

    filas: list[dict[str, str]] = []

    for i in range(1, n_registros + 1):
        id_orden = f"OT-2026-{i:03d}"
        fecha = start_date + timedelta(days=rng.randint(0, total_days))
        provincia = _pick_weighted(rng, PROVINCIAS_PESOS)
        tipo_activo = rng.choice(TIPOS_ACTIVO)
        tipo_mant = rng.choices(["Preventivo", "Correctivo"], weights=[0.62, 0.38], k=1)[0]
        estado = rng.choices(
            ["Operativo", "En Alerta", "Fuera de Servicio"],
            weights=[0.76, 0.15, 0.09],
            k=1,
        )[0]

        if tipo_mant == "Preventivo":
            horas_parada = round(rng.uniform(0.5, 4.0), 2)
            costo_min, costo_max = COSTO_BASE[tipo_activo]
            costo_usd = round(rng.uniform(costo_min * 0.5, costo_max * 0.7), 2)
        else:
            horas_parada = round(rng.uniform(2.0, 18.0), 2)
            costo_min, costo_max = COSTO_BASE[tipo_activo]
            costo_usd = round(rng.uniform(costo_min * 0.9, costo_max * 1.4), 2)

        if estado == "Fuera de Servicio":
            horas_parada = round(horas_parada + rng.uniform(6.0, 24.0), 2)
        elif estado == "En Alerta":
            horas_parada = round(horas_parada + rng.uniform(1.0, 6.0), 2)

        # Mayoría entre 0.5 y 18 h; ~6% superan SLA de 72 h (outliers realistas)
        if rng.random() < 0.06:
            tiempo_resp = round(rng.uniform(73.0, 84.0), 2)
        else:
            tiempo_resp = round(rng.uniform(0.5, 18.0), 2)

        # Inyectar suciedad realista de campo
        prov_out = rng.choice(PROVINCIAS_SUCIAS[provincia]) if rng.random() < 0.22 else provincia
        activo_out = rng.choice(ACTIVOS_SUCIOS[tipo_activo]) if rng.random() < 0.18 else tipo_activo
        mant_out = rng.choice(MANTENIMIENTO_SUCIO[tipo_mant]) if rng.random() < 0.15 else tipo_mant
        estado_out = rng.choice(ESTADO_SUCIO[estado]) if rng.random() < 0.15 else estado

        filas.append(
            {
                "ID_Orden": id_orden,
                "Fecha_Reporte": _format_date_dirty(rng, fecha),
                "Provincia": prov_out,
                "Tipo_Activo": activo_out,
                "Tipo_Mantenimiento": mant_out,
                "Estado": estado_out,
                "Horas_Parada": _format_numeric_dirty(rng, horas_parada),
                "Tiempo_Respuesta_Hrs": _format_numeric_dirty(rng, tiempo_resp),
                "Costo_USD": _format_numeric_dirty(rng, costo_usd),
            }
        )

    # Agregar 3 filas duplicadas intencionales (total 303 filas crudas)
    for idx in (12, 87, 214):
        filas.append(dict(filas[idx]))

    return filas


def main() -> None:
    RAW_CSV.parent.mkdir(parents=True, exist_ok=True)
    filas = generar_filas(n_registros=300, seed=42)
    with RAW_CSV.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDNAMES)
        writer.writeheader()
        writer.writerows(filas)
    print(f"Archivo crudo generado: {RAW_CSV} ({len(filas)} filas, incluye 3 duplicados).")


if __name__ == "__main__":
    main()
