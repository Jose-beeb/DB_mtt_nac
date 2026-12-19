# Monitoreo Nacional de Infraestructura Crítica — Python + Power BI

Prototipo de analítica operativa y estratégica para el seguimiento de mantenimiento preventivo y correctivo en infraestructura crítica a nivel nacional (Ecuador).

> **Privacidad y Seguridad de la Información:** Este proyecto utiliza **datos 100% simulados (sintéticos)**. No contiene información real, clínica ni datos personales sujetos a la LOPDP.

> **Tablero interactivo en vivo:** [Abrir en Power BI](https://app.powerbi.com/view?r=eyJrIjoiNTRkNGNkMGItYWI2NC00ZmZlLWE0MDAtZmM1ZjM0ZGQ3MTgxIiwidCI6ImFhZjAxNDIwLThmMzItNDllNS1iY2VmLTc5NTM0MGMxZjk2YSJ9)

---

## 1. Problema que resuelve

En operaciones distribuidas en múltiples provincias, los reportes de mantenimiento suelen llegar en formatos inconsistentes (nombres de sedes o provincias mal escritos como `"el coca"` vs. `"Orellana"`, decimales con coma, fechas mezcladas, registros duplicados y campos nulos). Esto impide tomar decisiones rápidas sobre disponibilidad, cumplimiento de SLA y asignación de presupuesto.

Este mini-proyecto implementa un flujo reproducible de punta a punta que transforma reportes crudos de campo en un tablero ejecutivo en Power BI con enfoque de **alerta temprana** y **gestión preventiva vs. correctiva**.

---

## 2. Arquitectura del flujo

```text
data/raw/reportes_campo_raw.csv   (303 filas sucias: duplicados, comas, nulos, fechas mixtas)
        │
        ▼
scripts/etl_limpieza.py           (Python + pandas: validación, estandarización e imputación)
        ├──► data/processed/datos_limpios_bi.csv   (300 filas limpias, UTF-8 BOM + Ubicacion_Mapa + SLA 72h)
        └──► reports/calidad_datos.json            (Log auditable de calidad de datos)
        │
        ▼
tests/test_etl.py                 (pytest: 4 controles automáticos de integridad)
        │
        ▼
Power BI Desktop (.pbix)          (Modelo estrella + tabla Dim_Calendario + DAX + mapa de Ecuador)
```

---

## 3. Cómo ejecutar el pipeline localmente

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt

# 1. Generar CSV crudo simulado (300 órdenes + 3 duplicados)
.\.venv\Scripts\python.exe scripts\generar_datos_raw.py

# 2. Ejecutar ETL de limpieza y generar log de calidad
.\.venv\Scripts\python.exe scripts\etl_limpieza.py

# 3. Validar calidad con pruebas automatizadas
.\.venv\Scripts\python.exe -m pytest tests\ -v
```

---

## 4. Medidas DAX implementadas en Power BI

- `Total Órdenes = COUNTROWS(datos_limpios_bi)`
- `% Preventivo = DIVIDE(CALCULATE([Total Órdenes], datos_limpios_bi[Tipo_Mantenimiento] = "Preventivo"), [Total Órdenes], 0)`
- `Horas Parada Total = SUM(datos_limpios_bi[Horas_Parada])`
- `MTTR (Hrs) = AVERAGE(datos_limpios_bi[Tiempo_Respuesta_Hrs])`
- `Costo Total USD = SUM(datos_limpios_bi[Costo_USD])`
- `% Cumplimiento SLA 72h = DIVIDE(CALCULATE([Total Órdenes], datos_limpios_bi[Cumple_SLA_72h] = "Sí"), [Total Órdenes], 0)`

---

## 5. Capturas del tablero

*(Guarda tus 2 capturas nítidas en `docs/img/` y aparecerán aquí automáticamente)*

### Vista nacional
![Vista Nacional del Tablero](docs/img/vista_nacional.png)

### Vista filtrada por provincia
![Vista Filtrada por Provincia](docs/img/vista_provincia.png)

---

## 6. Cómo escala a monitoreo nacional

1. **Ingesta:** Reemplazar el CSV local por una API REST, formulario digital o base de datos relacional (PostgreSQL) que reciba reportes diarios de las 24 provincias.
2. **ETL automatizado:** Ejecutar `etl_limpieza.py` de forma programada (ej. GitHub Actions, cron o Azure Data Factory) manteniendo las pruebas `pytest` como puerta de calidad.
3. **Visualización:** Publicar el modelo estrella en Power BI Service con actualización programada y seguridad a nivel de fila (RLS) por provincia o coordinación zonal.

---

## 7. Guía de construcción en Power BI

Consulta [GUIA_POWER_BI_PASO_A_PASO.md](GUIA_POWER_BI_PASO_A_PASO.md) para armar el tablero en 1 sola página paso a paso.
