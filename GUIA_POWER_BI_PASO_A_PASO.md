# Guía Paso a Paso — Tablero Ejecutivo en Power BI Desktop (~2 horas)

Objetivo: Construir **1 sola página** limpia, ejecutiva e interactiva en Power BI Desktop mientras aprendes los 4 pilares clave: **Power Query**, **Modelo Estrella (`Dim_Calendario`)**, **DAX** y **Storytelling visual**.

Archivo fuente: `C:\Proyectos\monitoreo-infraestructura-bi\data\processed\datos_limpios_bi.csv`

---

## Paso 1 — Importar y verificar tipos de datos (20 min)
*Qué aprendes: Power Query y configuración regional.*

1. Abre **Power BI Desktop**.
2. Menú **Inicio → Obtener datos → Texto/CSV**.
3. Selecciona `data\processed\datos_limpios_bi.csv`.
4. En la ventana previa verifica:
   - **Origen del archivo:** `65001: Unicode (UTF-8)` (así se ven bien `Ósmosis`, `Sucumbíos`, `Manabí`).
   - **Delimitador:** `Coma`.
5. Haz clic en **Transformar datos** (NO en Cargar todavía) para abrir Power Query.
6. Revisa el ícono de tipo junto al nombre de cada columna:
   - `ID_Orden`, `Provincia`, `Pais`, `Ubicacion_Mapa`, `Tipo_Activo`, `Tipo_Mantenimiento`, `Estado`, `Cumple_SLA_72h` → **Texto** (`ABC`).
   - `Fecha_Reporte` → **Fecha** (ícono calendario).
   - `Horas_Parada`, `Tiempo_Respuesta_Hrs`, `Costo_USD` → **Número decimal** (`1.2`).
     - *Tip si los decimales salen multiplicados por 100:* haz clic derecho en el encabezado → **Cambiar tipo → Usar configuración regional... → Número decimal / Inglés (Estados Unidos)**.
7. En Power Query, clic en **Cerrar y aplicar**.

---

## Paso 2 — Modelo Estrella + Geografía de Ecuador (15 min)
*Qué aprendes: Tabla calendario y por qué los mapas de Power BI no se equivocan.*

### 2A. Crear tabla calendario (`Dim_Calendario`)
1. En el panel izquierdo, entra a **Vista de tabla** (ícono de cuadrícula).
2. Arriba: **Herramientas de tabla → Nueva tabla**.
3. Pega esta fórmula DAX y presiona Enter:
   ```dax
   Dim_Calendario =
   ADDCOLUMNS (
       CALENDAR ( DATE ( 2026, 1, 1 ), DATE ( 2026, 12, 31 ) ),
       "Año", YEAR ( [Date] ),
       "Mes_Num", MONTH ( [Date] ),
       "Mes", FORMAT ( [Date], "mmm" )
   )
   ```
4. Selecciona la columna `Mes` → arriba **Herramientas de columna → Ordenar por columna → `Mes_Num`**. (Evita que los meses salgan ordenados alfabéticamente.)

### 2B. Crear la relación
1. En el panel izquierdo, entra a **Vista de modelo**.
2. Arrastra `Dim_Calendario[Date]` sobre `datos_limpios_bi[Fecha_Reporte]`.
3. Debe quedar una relación **`1` a `*` (uno a varios)** con flecha desde `Dim_Calendario` hacia `datos_limpios_bi`.

### 2C. Configurar geografía para el mapa
1. En la **Vista de tabla** (o Vista de modelo), selecciona `datos_limpios_bi[Ubicacion_Mapa]`.
2. Arriba: **Herramientas de columna → Categoría de datos → Lugar**.
3. Selecciona `datos_limpios_bi[Pais]` → **Categoría de datos → País**.
4. Selecciona `datos_limpios_bi[Provincia]` → **Categoría de datos → Estado o provincia**.

> *Por qué usamos `Ubicacion_Mapa` (`"El Oro, Ecuador"`):* evita que Bing/Azure Maps ubique `"El Oro"` o `"Loja"` en otro país.

---

## Paso 3 — Tabla `_Medidas` y DAX esencial (30 min)
*Qué aprendes: Medidas explícitas y contexto de filtro.*

1. En **Inicio → Especificar datos** crea una tabla vacía llamada `_Medidas` y dale a **Cargar**.
2. Selecciona `_Medidas` en el panel derecho, clic derecho → **Nueva medida** y crea una por una estas 6 medidas:

```dax
Total Órdenes =
COUNTROWS ( datos_limpios_bi )
```

```dax
% Preventivo =
DIVIDE (
    CALCULATE (
        [Total Órdenes],
        datos_limpios_bi[Tipo_Mantenimiento] = "Preventivo"
    ),
    [Total Órdenes],
    0
)
```
*(Selecciona la medida → en Herramientas de medición pon formato **Porcentaje `%`** con 1 decimal.)*

```dax
Horas Parada Total =
SUM ( datos_limpios_bi[Horas_Parada] )
```

```dax
MTTR (Hrs) =
AVERAGE ( datos_limpios_bi[Tiempo_Respuesta_Hrs] )
```

```dax
Costo Total USD =
SUM ( datos_limpios_bi[Costo_USD] )
```
*(Formato **Moneda `$`**, 0 o 2 decimales.)*

```dax
% Cumplimiento SLA 72h =
DIVIDE (
    CALCULATE (
        [Total Órdenes],
        datos_limpios_bi[Cumple_SLA_72h] = "Sí"
    ),
    [Total Órdenes],
    0
)
```
*(Formato **Porcentaje `%`**, 1 decimal.)*

3. Opcional (para dejarlo impecable): clic derecho en `Columna1` dentro de `_Medidas` → **Ocultar**.

---

## Paso 4 — Diseñar el Tablero Ejecutivo en 1 sola página (45 min)
*Qué aprendes: Jerarquía visual, interactividad y formato condicional.*

### Paleta de colores (máximo 3 colores + neutros)
- **Fondo del lienzo:** `#F8FAFC` (clic en el fondo → Formato de página → Fondo del lienzo → transparencia 0%).
- **Color principal (institucional):** `#1E3A8A` (Azul marino — Preventivo y títulos).
- **Color de alerta media:** `#D97706` (Ámbar — En Alerta / Correctivo).
- **Color de alerta crítica:** `#DC2626` (Rojo — Fuera de Servicio).

### Distribución recomendada (1280 × 720)
1. **Encabezado (arriba):**
   - Cuadro de texto: *"Monitoreo Nacional de Infraestructura Crítica — Demo (Datos Simulados)"*.
   - **2 segmentadores (Slicers)** en modo *Menú desplegable*: `Provincia` y `Tipo_Mantenimiento`.
2. **Fila de 4 tarjetas KPI (debajo del título):**
   - `Total Órdenes`
   - `% Preventivo`
   - `Horas Parada Total`
   - `MTTR (Hrs)` *(y si quieres, añade `% Cumplimiento SLA 72h` como 5ta tarjeta o subtítulo).*
3. **Izquierda (Mapa de Ecuador):**
   - Visual: **Mapa** (o **Mapa de Azure**).
   - **Ubicación:** `datos_limpios_bi[Ubicacion_Mapa]`.
   - **Tamaño de burbuja:** `[Horas Parada Total]`.
   - **Información sobre herramientas (Tooltips):** `[Total Órdenes]`, `[Costo Total USD]`, `[% Cumplimiento SLA 72h]`.
   - *Nota si el mapa no muestra puntos:* Archivo → Opciones y configuración → Opciones → Seguridad → activar **Objetos visuales de mapa y mapa coroplético**.
4. **Derecha arriba (Tendencia mensual):**
   - Visual: **Gráfico de líneas**.
   - **Eje X:** `Dim_Calendario[Mes]`.
   - **Eje Y:** `[Total Órdenes]`.
   - **Leyenda:** `datos_limpios_bi[Tipo_Mantenimiento]` (`Preventivo` en `#1E3A8A`, `Correctivo` en `#D97706`).
5. **Derecha centro (Infraestructura con mayor impacto):**
   - Visual: **Gráfico de barras agrupadas** (horizontal).
   - **Eje Y:** `datos_limpios_bi[Tipo_Activo]`.
   - **Eje X:** `[Horas Parada Total]`.
6. **Parte inferior (Tabla de Alertas Críticas):**
   - Visual: **Tabla**.
   - Columnas: `ID_Orden`, `Fecha_Reporte`, `Provincia`, `Tipo_Activo`, `Estado`, `Horas_Parada`, `Tiempo_Respuesta_Hrs`, `Costo_USD`.
   - En el panel **Filtros → Filtros de este objeto visual**, arrastra `Estado` y marca **solo** `Fuera de Servicio` y `En Alerta`.
   - Formato condicional (clic en la flecha de `Estado` → **Formato condicional → Color de fondo**):
     - *Estilo de formato:* Reglas.
     - Si el valor es `Fuera de Servicio` → fondo `#FEE2E2` (rojo suave) o `#DC2626` con texto blanco.
     - Si el valor es `En Alerta` → fondo `#FEF3C7` (ámbar suave).

---

## Paso 5 — Prueba de fuego y guardado (10 min)
1. Haz clic en **Orellana** en el segmentador o en el mapa → confirma que KPIs, barras, líneas y tabla se recalculan al instante.
2. Haz clic en **Pichincha** + **Correctivo** → confirma que el `% Preventivo` baja a `0,0%` (validación rápida de *filter context*).
3. Limpia los filtros y guarda el archivo como:
   `C:\Proyectos\monitoreo-infraestructura-bi\dashboard_monitoreo_nacional.pbix`
4. Toma 2 capturas (vista general y vista filtrada por una provincia) y guárdalas en `docs\img\vista_nacional.png` y `docs\img\vista_provincia.png`.
