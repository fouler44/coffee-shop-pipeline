# Generador de datos

El generador crea seis lotes mensuales de datos de una cafetería, con datos
de origen para el pipeline y una referencia limpia para validar los resultados.

## Ejecutar el generador

Ejecuta estos comandos desde la raíz del proyecto con las dependencias fijadas
en `uv.lock`.

```powershell
uv sync --locked
uv run python coffee-data-generator/generate.py
uv run python -m unittest discover -s coffee-data-generator/tests -v
```

La salida predeterminada es `data/coffee_2025_csv`. Si esa carpeta ya existe,
elige una nueva con `--output`.

```powershell
uv run python coffee-data-generator/generate.py --seed 42 --output data/otra_ejecucion
```

La misma semilla, configuración y versiones de dependencias producen los mismos
datos.

## Archivos

```text
data/coffee_2025_csv/
  manifest.json
  raw/
    batch_001/ ... batch_006/
      customers.csv
      products.csv
      orders.csv
      order_items.csv
      payments.csv
  reference/
    batch_001/ ... batch_006/  (las mismas cinco tablas, correctas)
    business_changes.csv
    injected_issues.csv
```

CSV en UTF-8 sin BOM, con encabezado fijo incluso en archivos vacíos, separador
coma y salto de línea LF. Los campos con comas, comillas o saltos de línea se
encierran entre comillas dobles; las comillas internas se duplican. Los nulos se
representan con el valor reservado `\N`. Un campo vacío es texto vacío. Los
booleanos se escriben `true` y `false`, y los números usan punto decimal sin
separador de miles. Conserva los espacios de `raw/` hasta la transformación.
Las fechas usan `YYYY-MM-DD` y los timestamps usan `YYYY-MM-DDTHH:MM:SS` en hora
local de Ciudad de México sin offset UTC. `manifest.json` declara `csv_format`.

`batch_001` corresponde a enero, entregado el 1 de febrero; el último corresponde
a junio y se entrega el 1 de julio. Los periodos son [inicio, fin): incluyen el
inicio y excluyen el primer instante del mes siguiente. `manifest.json` contiene
la configuración, los periodos, las entregas y los conteos de ambas capas.

## Contrato de las fuentes

### Columnas y tipos lógicos

Los tipos siguientes son los esperados después de interpretar el CSV. `raw/`
conserva los errores intencionales. Interpreta los importes como decimales, por
ejemplo `DECIMAL(12,2)`. El archivo carece de código de moneda.

Columnas comunes a las cinco entidades:

| Columna | Tipo | Significado |
|---|---|---|
| `source_record_id` | texto | Identificador del registro de origen dentro de la entidad; se repite en duplicados |
| `batch_id` | texto | Lote de entrega del origen, de `batch_001` a `batch_006` |
| `delivered_at` | timestamp local | Fecha de entrega, no fecha del evento ni de ingesta |

| Archivo | Columnas propias y tipos |
|---|---|
| `customers.csv` | `customer_id` entero; `first_name`, `last_name`, `email`, `phone` texto; `birth_date`, `registered_at` fecha; `marketing_opt_in` booleano; `source_updated_at` timestamp local |
| `products.csv` | `product_id` entero; `sku`, `name`, `category`, `size` texto; `price` decimal; `sales_weight` entero; `active` booleano; `source_updated_at` timestamp local |
| `orders.csv` | `order_id`, `customer_id`, `item_count` entero; `ordered_at` timestamp local; `subtotal` decimal |
| `order_items.csv` | `order_item_id`, `order_id`, `product_id`, `quantity` entero; `unit_price`, `line_total` decimal |
| `payments.csv` | `payment_id`, `order_id` entero; `payment_method`, `status` texto; `amount` decimal; `paid_at` timestamp local |

- **Grano:** clientes y productos entregan un estado completo por versión; órdenes,
  artículos y pagos entregan una fila por registro, más los duplicados inyectados.
  `item_count` es la suma de unidades de la orden, no el número de líneas.
- **Nulos:** `orders.customer_id` nulo es una venta sin cliente identificado y es
  válido. `products.size` nulo indica que el tamaño no aplica al producto.
  `customers.phone` puede faltar en RAW. `marketing_opt_in` nulo es un
  error y no equivale a `false`. Las demás columnas de las cinco entidades no
  tienen nulos previstos por este generador.
- **Relaciones:** `orders.customer_id` apunta a clientes cuando no es nulo;
  `order_items.order_id` y `payments.order_id` apuntan a órdenes;
  `order_items.product_id` apunta a productos. Clientes y productos tienen varias
  versiones: su ID de negocio no es único en el histórico recibido.
- **Importes correctos:** `quantity > 0`, `line_total = quantity * unit_price`,
  `subtotal = SUM(line_total)` por orden y `amount = subtotal`. En RAW puede haber
  cantidades negativas inyectadas sin recalcular los demás importes; deben
  detectarse, no aceptarse como devoluciones.
- **Pagos:** en la simulación hay un pago por orden antes de duplicados;
  `status` es `COMPLETED` y el método normalizado pertenece a `CREDIT_CARD`,
  `DEBIT_CARD`, `CASH` o `DIGITAL_WALLET`. Un pago puede llegar en el siguiente lote.
- **Catálogo:** `sales_weight` es un peso utilizado para simular la selección de
  productos; no mide ventas observadas. Hay 36 productos y `active` es `true`.

`business_changes.csv` registra los cambios de negocio con las columnas
`table,entity_id,field,before,after,source_updated_at`. `injected_issues.csv`
registra las alteraciones con las columnas
`batch_id,table,source_record_id,kind,field,before,after,expected_batch,actual_batch`.
En ambos, `before` y `after` contienen valores JSON dentro de la celda CSV para
preservar su tipo variable: `null`, booleano, número o texto entrecomillado JSON.
Una columna no aplicable usa `\N`; se distingue del valor JSON `null` registrado
explícitamente. Estos reportes solo sirven para validación.

### Reglas de entrega e historia

- En una entrega tardía se conserva `source_record_id` y se actualizan
  `batch_id` y `delivered_at` al lote real.
- Los IDs de negocio se mantienen durante toda la simulación. Los IDs de órdenes,
  artículos y pagos no reinician cada mes. Una nueva ejecución es una nueva
  simulación, no una continuación de la anterior.
- Cada versión de cliente o producto tiene un `source_record_id` distinto y
  un `source_updated_at` independiente de `delivered_at`. Los archivos de `raw/`
  mezclan el orden de las filas.
- Los clientes existentes al 1 de enero se entregan como estado inicial en enero;
  los registrados después se entregan por primera vez en el mes de registro.
  Los cambios posteriores solo afectan `phone`, `email` y `marketing_opt_in`.
  Un cliente nuevo puede cambiar a partir del mes siguiente a su primera entrega.
- Los 36 productos aparecen inicialmente en enero. El único cambio posible del
  catálogo es una subida de `price`.
- Enero contiene solo estados iniciales, sin cambios de negocio. Desde febrero
  se permite como máximo un cambio por entidad y mes. Cada lote contiene como
  máximo una versión por cliente o producto, antes de los duplicados intencionales.
- En los siguientes lotes, los archivos de clientes y productos contienen altas
  y versiones modificadas. Una entidad ausente conserva su último estado.
- Una venta usa el precio válido en `ordered_at`. El artículo guarda ese precio
  en `unit_price`, y el subtotal y pago corresponden a esos importes históricos.

El [README de dbt](../coffee_shop/README.md#historial-de-clientes-y-productos)
explica cómo las snapshots construyen el historial a partir de estas versiones.

## Cambios y errores configurables

Desde febrero, el generador usa las tasas de la tabla para seleccionar clientes
y productos que cambian. Solo son elegibles las entidades entregadas en meses
anteriores y pertenecientes a un subconjunto fijo de la mitad de cada grupo.
Cada entidad seleccionada cambia un atributo en un instante aleatorio del mes.

Las tasas de errores se aplican a filas de la tabla correspondiente en cada batch
y se redondean al entero más próximo; una tabla pequeña puede no recibir errores.

| Parámetro CLI | Predeterminado | Efecto |
|---|---:|---|
| `--customers` | 2000 | Total de clientes |
| `--customer-change-rate` | 0.05 | Selección mensual de clientes que cambian |
| `--product-change-rate` | 0.15 | Selección mensual de productos que suben de precio |
| `--duplicate-rate` | 0.01 | Duplicados exactos en cada tabla |
| `--formatting-rate` | 0.02 | Espacios/mayúsculas en email y categoría; espacios/minúsculas en método de pago |
| `--missing-rate` | 0.02 | Teléfonos ausentes |
| `--invalid-rate` | 0.005 | Correos inválidos, consentimiento ausente y cantidades negativas |
| `--late-payment-rate` | 0.01 | Pagos de enero a mayo que llegan un batch después |

Las tasas de cambios se limitan a las entidades elegibles disponibles. Los campos
de un registro pueden recibir varias alteraciones; el reporte las enumera en el
orden aplicado. Las reglas de errores usan un generador aleatorio separado:
cambiar su tasa no modifica las ventas correctas ni los cambios de negocio.

Los pagos tardíos conservan `paid_at`, ID e importe; cambia el batch de entrega.
No se retrasa ningún pago de junio, para que al concluir los seis batches no falten
registros. Los duplicados pueden aumentar el conteo bruto, pero tras deduplicar
todos los IDs de la referencia deben estar presentes.

## Uso de la referencia

Alimenta el pipeline **solo con `raw`**. `reference` es una respuesta de control
separada, agrupada por mes del evento antes de aplicar retrasos y errores. Sus
metadatos representan la entrega prevista; los de raw representan la real.
Por ello no compares directamente los conteos de pagos de un solo mes entre ambas
capas: reconcilia por ID y considera las entregas siguientes.

Usa `injected_issues.csv` para relacionar los pagos tardíos con el lote previsto
y el real. La comparación con la referencia permite medir la cobertura de IDs y
comprobar las correcciones que se pueden aplicar a partir de `raw/`.

Las pruebas verifican reproducibilidad, entidades sin cambios, precios vigentes,
integridad de ventas y pagos, cobertura de IDs entre batches, retrasos y exportación.
