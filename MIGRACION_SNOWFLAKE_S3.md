# Migración de DuckDB a Snowflake y Amazon S3

Esta guía parte de la implementación de Coffee Shop con seis lotes CSV,
Bronze en DuckDB y un build de dbt después de cada lote. Power BI Desktop ya
lee Gold de producción en Snowflake. El
[README del generador](coffee-data-generator/README.md#contrato-de-las-fuentes)
define el contrato de los datos.

```text
Generador → S3 (CSV originales) → COPY INTO → Snowflake Bronze
          → dbt Silver → snapshots y Gold → Power BI
```

## 1. Preparar AWS y Snowflake

- [x] **Definir los destinos por entorno.** Todo usa `COFFEE_SHOP`. El target
  `dev` lee y escribe en `DEV` por defecto. Airflow en `prueba` carga Bronze
  en `DEV_AIRFLOW_TEST` y ejecuta el mismo target con ese esquema. CI lee
  Bronze y clona las snapshots de `DEV_AIRFLOW_TEST`, y escribe en un esquema
  transitorio propio por ejecución. En producción, Airflow carga `BRONZE` y
  dbt escribe en `SILVER` (incluidas las snapshots) y `GOLD`.
- [x] **Crear el bucket y usar el prefijo `raw/`.** La ruta acordada es
  `s3://coffee-shop-bucket-angel/raw/batch_001/orders.csv`. Se comparte la
  ubicación de los archivos originales. El entorno determina el destino en
  Snowflake. Se confirmó que `LIST` funciona para `batch_001`.
- [x] **Publicar los seis lotes.** Los 30 CSV se cargaron desde S3 y sus conteos
  se conciliaron con los archivos locales. Para nuevas entregas, publicar los
  cinco CSV del lote, incluidos los que tengan solo encabezado, y conservar sus
  claves como inmutables. Una nueva simulación necesita sus propios archivos y
  un destino limpio porque el generador reutiliza IDs y nombres de lote.
  El manifiesto del generador sirve para auditar el ejercicio y es opcional
  para la publicación. [Escrituras condicionales en S3](https://docs.aws.amazon.com/AmazonS3/latest/userguide/conditional-writes.html)
- [x] **Configurar `STORAGE INTEGRATION` y la confianza en AWS.**
  [`02_storage_integration.sql`](warehouse/02_storage_integration.sql) usa
  `IF NOT EXISTS` y limita `STORAGE_ALLOWED_LOCATIONS` a `raw/`. La política de
  confianza usa `STORAGE_AWS_IAM_USER_ARN` y `STORAGE_AWS_EXTERNAL_ID`. La
  organización de AWS requirió una excepción en su RCP para que ese principal
  pudiera asumir `snowflake-s3-role`. Snowflake pudo listar el primer lote
  después del ajuste. La política IAM de lectura mostrada durante el setup cubría
  todo el bucket. `raw/` es el límite configurado en la integración. [Configuración de Snowflake para S3](https://docs.snowflake.com/en/user-guide/data-load-s3-config-storage-integration)
- [x] **Escribir el aprovisionamiento inicial en SQL.** `01_setup.sql` define
  un warehouse `XSMALL` con auto-suspensión y auto-reanudación, la base
  `COFFEE_SHOP`, los esquemas y los permisos iniciales de `DBT_ROLE`.
  El script usa `"usuario"` como marcador para la asignación del rol.
- [x] **Versionar los permisos de ejecución.**
  [`07_runtime_grants.sql`](warehouse/07_runtime_grants.sql) completa los permisos
  de Airflow, dbt y Power BI después de aprovisionar el stage y las tablas Bronze.
  El administrador ejecuta el script. Airflow y dbt utilizan `DBT_ROLE` en la
  configuración actual, por lo que ambos comparten los permisos de ese rol.

  | Operación | Permisos de Snowflake |
  | --- | --- |
  | Airflow (`LIST` y `COPY INTO`) | `USAGE` en warehouse, base, esquemas requeridos, stage externo y formato `CSV_FMT`, e `INSERT` en las cinco tablas de `DEV_AIRFLOW_TEST` y las cinco de `BRONZE`. El permiso en la integración se concede en [`02_storage_integration.sql`](warehouse/02_storage_integration.sql). |
  | dbt (`dev` y `prod`) | `USAGE` en warehouse, base y esquemas requeridos, `SELECT` en las fuentes Bronze, `CREATE TABLE` y `CREATE VIEW` en los esquemas de salida y control de las relaciones que dbt mantiene. |
  | CI (`COFFEE_DBT_CI_ROLE`) | `USAGE` en warehouse, base y esquema de prueba, `SELECT` en las cinco fuentes y las dos snapshots de referencia, y `CREATE SCHEMA` en la base. [Grants de CI](warehouse/06_ci_role.sql) |
  | Power BI (`COFFEE_POWERBI_ROLE`) | `USAGE` en warehouse, base y `GOLD`, y `SELECT` en las tablas actuales y futuras de `GOLD`. Las tablas que dbt recrea heredan el permiso del esquema. El refresco desde Gold en Power BI Desktop ya se verificó. [Reporte](powerbi/README.md) |

  Un grant es una autorización sobre un objeto para un rol. Por ejemplo,
  `GRANT SELECT ON TABLE ORDERS TO ROLE DBT_ROLE` permite a dbt leer
  `ORDERS`. Para cargar filas con `COPY INTO`, Airflow necesita el permiso
  `INSERT` en la tabla de destino.

- [x] **Comprobar los grants de Power BI en producción.** Snowflake muestra
  el `SELECT` de `COFFEE_POWERBI_ROLE` en las seis tablas Gold y en las tablas
  futuras del esquema.
- [ ] **Ensayar el aprovisionamiento de los permisos desde cero.** Aplicar el
  script, ejecutar un build de Gold y verificar el refresco con el rol lector.
  En la cuenta actual ya se aplicó `USAGE` sobre el stage y `CSV_FMT`.
  En un esquema temporal, las tareas de Airflow listaron los cinco archivos de
  `batch_001` y cargaron sus 17.442 filas con solo `DBT_ROLE`, con los roles
  secundarios desactivados. El esquema se eliminó al terminar.
  [Privilegios de Snowflake](https://docs.snowflake.com/en/user-guide/security-access-control-privileges)
- [x] **Crear el stage externo y asociar el formato CSV.**
  [`03_stage_and_formats.sql`](warehouse/03_stage_and_formats.sql) apunta
  `COFFEE_SHOP.BRONZE.COFFEE_SHOP_RAW_STAGE` al prefijo común `raw/` y le
  asocia `CSV_FMT`. Airflow usa ese stage para listar y cargar los lotes en
  los dos entornos.

### Qué tomar de Zomato

| Archivo de referencia | Adaptación para Coffee Shop |
| --- | --- |
| [`01_setup.sql`](https://github.com/darshilparmar/zomato-ai-data-engineering-end-to-end-project/blob/main/snowflake/01_setup.sql) | Usar la secuencia de creación de warehouse, base, esquemas y roles. Ajustar los esquemas y limitar los permisos al destino de cada rol. |
| [`02_storage_integration.sql`](https://github.com/darshilparmar/zomato-ai-data-engineering-end-to-end-project/blob/main/snowflake/02_storage_integration.sql) y [`aws/iam/`](https://github.com/darshilparmar/zomato-ai-data-engineering-end-to-end-project/tree/main/aws/iam) | Reusar la secuencia de configuración y confianza. Adaptar el bucket, los prefijos y el ARN a este proyecto. |
| [`03_stage_and_formats.sql`](https://github.com/darshilparmar/zomato-ai-data-engineering-end-to-end-project/blob/main/snowflake/03_stage_and_formats.sql) | Crear stage y file format. Coffee Shop distingue el campo vacío y el texto `NULL` del marcador de nulo `\N`, y exige validar el número de columnas. |
| [`04_raw_tables.sql`](https://github.com/darshilparmar/zomato-ai-data-engineering-end-to-end-project/blob/main/snowflake/04_raw_tables.sql) | Crear las cinco tablas de Coffee Shop con todas las columnas de origen como `VARCHAR` y las cuatro columnas de ingesta. Evitar reemplazar tablas Bronze pobladas. |
| [`05_copy_into.sql`](https://github.com/darshilparmar/zomato-ai-data-engineering-end-to-end-project/blob/main/snowflake/05_copy_into.sql) | Cargar por archivo y lote, proyectar la metadata y abortar si falla el parseo. Validar los conteos antes de ejecutar dbt. |

Airflow orquesta la carga y dbt, GitHub Actions valida los cambios y Power BI
consume Gold.

## 2. Sustituir la ingesta de `warehouse/`

- [x] **Escribir el DDL de las cinco tablas Bronze.**
  [`04_bronze_tables.sql`](warehouse/04_bronze_tables.sql) admite `DEV`,
  `DEV_AIRFLOW_TEST` y `BRONZE`. Usa `DEV` por defecto y permite elegir otro
  esquema con `COFFEE_BRONZE_SCHEMA` en la misma sesión. El script concede
  `SELECT` a `DBT_ROLE` sobre las cinco tablas del esquema seleccionado.
  Las columnas de origen siguen el orden de
  [`CSV_COLUMNS`](coffee-data-generator/batches.py), usan `VARCHAR` y conservan
  `source_record_id`, `batch_id` y `delivered_at`. Las cuatro columnas de
  ingesta son `NOT NULL`, con `TIMESTAMP_LTZ` para `_ingested_at`.
- [ ] **Ensayar el aprovisionamiento completo de Airflow en un destino limpio.**
  Ejecutar el DDL para `DEV_AIRFLOW_TEST` y `BRONZE` y verificar los permisos
  que usan las conexiones del DAG.
- [x] **Ejecutar la carga y dbt con Airflow.** El
  [DAG](airflow/dags/orchestrate.py) recibe lote y entorno, carga los cinco
  archivos exactos y ejecuta las transformaciones.
- [x] Retirar los scripts de DuckDB y su dependencia de `pyproject.toml` y
  `uv.lock`.
- [x] **Definir el formato CSV.** `CSV_FMT` usa UTF-8, coma, una línea de
  encabezado, comillas dobles y campos multilínea. Define
  `ESCAPE_UNENCLOSED_FIELD = NONE`, `NULL_IF = ('\\N')`,
  `EMPTY_FIELD_AS_NULL = FALSE` y `TRIM_SPACE = FALSE`. Usa `COMPRESSION = AUTO`
  y confía en los valores por defecto para el delimitador de registro LF y
  `ESCAPE = NONE`. `ERROR_ON_COLUMN_COUNT_MISMATCH = FALSE` deja la validación
  del ancho fuera de la carga. [Opciones de `CREATE FILE FORMAT`](https://docs.snowflake.com/en/sql-reference/sql/create-file-format)
- [ ] **Probar el parseo en Snowflake.** Comprobar que el formato distingue `\N`, campo
  vacío y texto `NULL`, y conserva comillas duplicadas, comas entrecomilladas,
  saltos de línea, barras invertidas, acentos y espacios. [Opciones de `CREATE FILE FORMAT`](https://docs.snowflake.com/en/sql-reference/sql/create-file-format)
- [x] **Comprobar que el lote contiene los cinco archivos exactos.** Airflow
  lista el prefijo del lote y exige los CSV de `orders`, `customers`, `products`,
  `order_items` y `payments` directamente en ese prefijo. Cada archivo se carga
  con `ON_ERROR = 'ABORT_STATEMENT'`. Los errores de negocio del generador,
  como emails inválidos o cantidades negativas, deben quedar en Bronze.
  El encabezado y el ancho se pueden comprobar al preparar los archivos.
  El `COPY` con transformación ignora `ERROR_ON_COLUMN_COUNT_MISMATCH`.
  [Referencia de `COPY INTO`](https://docs.snowflake.com/en/sql-reference/sql/copy-into-table)

La revisión local comprobó los encabezados, el ancho, el `batch_id` de origen y
los conteos del manifiesto en los 30 CSV `raw` de los seis lotes (93 656 filas).
En Snowflake se conciliaron los conteos de los seis lotes de producción. En el
ensayo aislado se compararon fila por fila los CSV de los dos primeros lotes con
Bronze. El conjunto local revisado no contiene archivos de solo encabezado.

### Carga por lote desde `raw/`

El generador escribe archivos como `raw/batch_001/orders.csv`, con las cinco
entidades juntas en el lote. El stage apunta a `raw/`. Airflow elige un archivo
exacto por entidad con `FILES = ('batch_001/orders.csv')` y la ruta relativa al
stage. [`05_copy_into.sql`](warehouse/05_copy_into.sql) contiene el ejemplo
manual para `batch_001` en `DEV`.

Cada `COPY` debe listar las columnas destino y proyectar los campos de origen
seguidos por la metadata técnica. El CSV aporta 12 campos para `customers` y
`products`, 8 para `orders` y 9 para `order_items` y `payments`. El DAG usa
el mismo parámetro de lote para `_batch_id` y para la ruta de `FILES`.
[Selección de archivos en `COPY INTO`](https://docs.snowflake.com/en/sql-reference/sql/copy-into-table)

### Metadata del `COPY INTO`

| Columna Bronze | Fuente en Snowflake y significado |
| --- | --- |
| `_batch_id` (`VARCHAR`) | Lote seleccionado por el ejecutor. Para este flujo, cada carga representa una entrega y debe coincidir con el `batch_id` del CSV. Los reintentos conservan el mismo `_batch_id`. |
| `_source_file` (`VARCHAR`) | `METADATA$FILENAME`. Comprobar la ruta que devuelve Snowflake y usar una representación coherente al reconciliar con la clave S3. |
| `_source_row_number` (`NUMBER(38,0)`) | `METADATA$FILE_ROW_NUMBER`. Usarlo para trazabilidad y desempates, comprobando cómo numera Snowflake el primer registro con `SKIP_HEADER = 1`. |
| `_ingested_at` (`TIMESTAMP_LTZ`) | `METADATA$START_SCAN_TIME`, instante técnico de escaneo. `delivered_at` sigue siendo la hora local de la entrega original. |

Ejemplo para `orders` en un lote de producción. Las cinco cargas necesitan su
propia lista explícita de columnas.

```sql
copy into COFFEE_SHOP.BRONZE.ORDERS (
    order_id, customer_id, ordered_at, item_count, subtotal,
    source_record_id, batch_id, delivered_at,
    _batch_id, _source_file, _source_row_number, _ingested_at
)
from (
    select s.$1, s.$2, s.$3, s.$4, s.$5, s.$6, s.$7, s.$8,
           'batch_001', metadata$filename, metadata$file_row_number,
           metadata$start_scan_time
    from @COFFEE_SHOP.BRONZE.COFFEE_SHOP_RAW_STAGE s
)
files = ('batch_001/orders.csv')
on_error = 'ABORT_STATEMENT'
force = false
purge = false;
```

El ejemplo supone que la URL del stage termina en `/raw/`, que el stage tiene
asociado el formato CSV y que la carga se ejecuta con el rol y warehouse del
entorno. [Metadata de archivos en stages](https://docs.snowflake.com/en/user-guide/querying-metadata) · [Transformaciones durante la carga](https://docs.snowflake.com/en/user-guide/data-load-transform)

Para verificar la forma de la ruta y la numeración de filas antes de insertar,
consulta el mismo archivo en el stage con el warehouse de carga activo.

```sql
select metadata$filename, metadata$file_row_number, metadata$start_scan_time,
       s.$1 as order_id, s.$7 as batch_id
from @COFFEE_SHOP.BRONZE.COFFEE_SHOP_RAW_STAGE/batch_001/orders.csv s
limit 5;
```

### Reintentos y orden de los lotes

- [x] Procesar un lote a la vez. El DAG valida los cinco archivos antes de
  iniciar los `COPY`. Silver, las snapshots y Gold quedan bloqueados si cualquiera
  de las cargas falla. El manifiesto del generador se usa para auditoría manual.
- [x] Registrar cada `COPY` en el log de su tarea en Airflow. El resultado
  incluye archivo, tabla destino, ID de consulta, estado, filas leídas, filas
  cargadas y errores. Si Snowflake aborta la consulta, la tarea registra el error
  y falla. Airflow también registra el estado de cada build de dbt.
- [x] Para recuperar un lote interrumpido, vuelve a lanzar el DAG con el mismo
  `batch_id` y entorno. Los `COPY` con `FORCE = FALSE` omiten los archivos que
  Snowflake reconoce como ya cargados. El DAG acepta un `LOAD_SKIPPED` cuando
  Snowflake confirma que el archivo se cargó antes. Una omisión sin esa
  confirmación bloquea dbt. Para investigarla, consulta el historial de carga
  y verifica si el archivo está en Bronze. Reserva la recarga forzada para una
  reconstrucción deliberada sobre un destino limpio. [Opciones de carga y archivos antiguos](https://docs.snowflake.com/en/sql-reference/sql/copy-into-table#copy-options-copyoptions)

## 3. Adaptar dbt y el SQL

- [x] Adaptar [`profiles.example.yml`](coffee_shop/profiles.example.yml) a
  Snowflake. Los tres targets usan autenticación por clave privada. El target
  `dev` tiene `DEV` como esquema predeterminado y Airflow en prueba lo configura
  como `DEV_AIRFLOW_TEST` con `COFFEE_DBT_SCHEMA`. CI y producción conservan
  sus variables de credenciales por entorno.
- [x] Verificar con `dbt parse` el enrutamiento de
  [`_sources.yml`](coffee_shop/models/bronze/_sources.yml). Bronze se resuelve
  a `target.schema` en `dev`, a `DEV_AIRFLOW_TEST` por defecto en `ci` y a
  `BRONZE` en `prod`. El parse también confirmó los esquemas de salida de dbt.

| Archivo o área | Cambio o comprobación |
| --- | --- |
| [`init_cap.sql`](coffee_shop/macros/init_cap.sql) y [`silver_products.sql`](coffee_shop/models/silver/silver_products.sql) | Sustituir la macro DuckDB por la función nativa. Para conservar la semántica actual, usar `initcap(regexp_replace(trim(category), '[[:space:]]+', ' '), ' ')`. `INITCAP` ya baja a minúsculas el resto de cada palabra y, con el segundo argumento, solo usa el espacio como separador. Sin ese argumento también separa por signos como guiones. Validar `Cold Drinks`, espacios repetidos y un valor con guion. Retirar la macro al retirar DuckDB. [Snowflake `INITCAP`](https://docs.snowflake.com/en/sql-reference/functions/initcap) |
| [`generate_schema_name.sql`](coffee_shop/macros/generate_schema_name.sql) | Se puede conservar. Si se quiere reducir código, dbt trae `generate_schema_name_for_env`, al que se puede delegar desde un `generate_schema_name` del proyecto tras verificar los tres targets. El macro incorporado aplica el esquema personalizado solo para el target `prod`. [Esquemas personalizados en dbt](https://docs.getdbt.com/docs/build/custom-schemas) |
| [`silver_customers.sql`](coffee_shop/models/silver/silver_customers.sql) | Cambiar `regexp_full_match` a `regexp_like` con un patrón equivalente, por ejemplo `$$[^@\s]+@[^@\s]+\.[^@\s]+$$`. Snowflake ancla `REGEXP_LIKE` a toda la cadena. Para el teléfono, `regexp_replace(trim(phone), '[[:space:]().-]', '')` reemplaza todas las coincidencias por defecto. Eliminar el cuarto argumento `'g'`, que en Snowflake corresponde a la posición numérica. Conservar el `coalesce(..., false)` del correo. [Regex en Snowflake](https://docs.snowflake.com/en/sql-reference/functions-regexp) · [`REGEXP_REPLACE`](https://docs.snowflake.com/en/sql-reference/functions/regexp_replace) |
| Los cinco modelos [Silver](coffee_shop/models/silver/) | Usar `TIMESTAMP_NTZ` explícito para `ordered_at`, `paid_at`, `delivered_at` y `source_updated_at`, que representan hora de Ciudad de México sin offset. Mantener tipos `DATE`, `BOOLEAN` y `DECIMAL(12,2)` según el contrato. Verificar los casts y conservar el tratamiento de nulos. Snowflake admite los `EXCLUDE (duplicate_rank)` y `QUALIFY` actuales. Para los rankings por fecha descendente, comprobar el orden de nulos y declararlo explícitamente donde afecte la selección. [Tipos temporales](https://docs.snowflake.com/en/sql-reference/data-types-datetime) · [`SELECT … EXCLUDE`](https://docs.snowflake.com/en/sql-reference/sql/select) |
| [`dim_date.sql`](coffee_shop/models/gold/dimensions/dim_date.sql) | Mantener `dbt.date_spine` si compila y ejecuta con el motor fijado. Cambiar `make_date(...)` a `date_from_parts(...)` y `isodow(...)` a `dayofweekiso(...)`. Si el macro falla con la versión elegida, se puede generar el calendario con `TABLE(GENERATOR(ROWCOUNT => 365))` y `ROW_NUMBER() OVER (ORDER BY SEQ4()) - 1` como desplazamiento para `DATEADD`. Verificar 365 fechas únicas del 1 de enero al 31 de diciembre de 2025, con lunes = 1 y domingo = 7. [Construcción de fechas](https://docs.snowflake.com/en/sql-reference/functions/date_from_parts) · [Funciones ISO](https://docs.snowflake.com/en/sql-reference/functions/year) · [`GENERATOR`](https://docs.snowflake.com/en/sql-reference/functions/generator) |
| [Snapshots](coffee_shop/snapshots/) y dimensiones Gold | Mantener las snapshots YAML con `strategy: timestamp`, `updated_at: source_updated_at` y sus IDs de negocio como `unique_key`. Probar el tipo y valor de `dbt_valid_from` y `dbt_valid_to`, una sola versión abierta por ID y las uniones de ventas a intervalos `[inicio, fin)`. Mantener `dbt_utils.generate_surrogate_key` y verificar el paquete fijado en `package-lock.yml` y la correspondencia de claves entre hechos y dimensiones. [Snapshots de dbt](https://docs.getdbt.com/docs/build/snapshots) |
| [Pruebas](coffee_shop/tests/), hechos y mart | Ejecutar las pruebas genéricas y singulares. Comparar grano, IDs, importes, fechas y nulos con la ejecución base de DuckDB. Incluir pagos tardíos, ventas anónimas, líneas con cantidad corregida e importes exactos. Verificar los meses de primera compra y actividad en el mart de cohortes. |

Las tablas actuales Silver y Gold se reconstruyen con dbt en cada lote. La
migración puede mantener ese comportamiento, mientras Bronze acumula entregas.
Si luego se hacen incrementales los hechos, habrá que diseñar la clave y la
selección de nuevos registros teniendo en cuenta entregas tardías y reintentos.

## 4. Cambiar GitHub Actions y Power BI

- [x] Configurar [`ci.yml`](.github/workflows/ci.yml) para validar dbt en
  Snowflake con un esquema aislado por ejecución y los datos de prueba de
  Airflow. El workflow usa credenciales en PR del mismo repositorio y en
  ejecuciones manuales. El comando de pruebas está en el
  [README del generador](coffee-data-generator/README.md#ejecutar-el-generador).
- [x] **Confirmar CI en GitHub Actions.** La ejecución del 30 de diciembre de
  2026 para el commit `cfa1183` de `add-airflow` completó el paso de build y
  pruebas de dbt en Snowflake y publicó `dbt-ci-results`.
  [Ejecución de CI](https://github.com/fouler44/coffee-shop-pipeline/actions/runs/52821632933)
- [x] Ejecutar la carga de producción desde el DAG de Airflow, con un lote a
  la vez. Los seis lotes ya están cargados en `COFFEE_SHOP.BRONZE`.
- [ ] Retirar la publicación automática de `.duckdb` y Parquet al cortar a
  Snowflake. Guardar, según lo que emita la versión de dbt elegida, los artefactos
  de diagnóstico (`manifest.json`, `run_results.json`) y los resultados de carga
  que permitan investigar un despliegue. Mantener una copia del último artefacto
  de DuckDB y del `.pbix` anterior para poder volver al reporte previo durante el
  corte. [Artefactos de dbt](https://docs.getdbt.com/docs/deploy/artifacts)
- [x] Migrar [`coffee-shop-powerbi.pbix`](powerbi/coffee-shop-powerbi.pbix) al
  conector de Snowflake en modo **Importar**. Las seis consultas leen
  `dim_customers`, `dim_date`, `dim_products`, `fct_order_items`, `fct_payments`
  y `mart_customer_first_month` de `COFFEE_SHOP.GOLD`. Power Query convierte los
  nombres de columnas a minúsculas y conserva las consultas originales del
  modelo. Se confirmó el refresco en Power BI Desktop y la coincidencia de
  las cifras de ventas de enero de 2025 (4.057 pedidos e importe de 509.648).
  El [README de Power BI](powerbi/README.md) documenta cómo actualizar el reporte.
- [ ] Si se publica en Power BI Service, configurar sus credenciales y verificar
  el refresco después de que Airflow termine el build de Gold.
  [Conexión desde Power BI Service](https://learn.microsoft.com/en-us/power-bi/connect-data/service-connect-snowflake)
- [x] Actualizar el [README principal](README.md), el
  [README de dbt](coffee_shop/README.md) y [`AGENTS.md`](AGENTS.md) con el
  aprovisionamiento actual, los perfiles y la ejecución por lotes.
- [x] Documentar en esta guía la publicación, la recuperación y la consulta de
  los resultados de carga en Airflow.

## 5. Criterios para dar por terminado el corte

- [ ] Usar los mismos CSV `raw` para comparar con la última ejecución DuckDB.
  Usar `reference` únicamente para auditar. Comparar resultados de negocio
  ordenados por clave y revisar por separado la metadata técnica que depende
  de la ejecución, como `_ingested_at`.
- [x] **Recuperar un lote interrumpido.** En un esquema aislado se construyó
  `batch_001` y se interrumpió `batch_002` después de cargar 3.531 pedidos y
  156 clientes. dbt quedó bloqueado hasta el reintento. Al recuperar el lote,
  las 13.789 filas coincidieron con los CSV y el manifiesto local. La repetición
  conservó las filas físicas, sus timestamps de ingesta y las snapshots
  completas (1.802 versiones de clientes y 41 de productos). Se eliminó el
  esquema, el DAG temporal y sus corridas.
- [ ] Probar en Snowflake un archivo de solo encabezado y caracterizar cómo el
  formato procesa un registro con un campo faltante y otro con un campo extra.
- [x] Se reprodujeron `batch_001` a `batch_006` en un destino limpio, con
  `dbt build` entre lotes. La reconstrucción parte de snapshots vacías y lee
  los CSV de S3 en orden, de modo que Silver expone cada versión intermedia
  antes de cargar el siguiente lote.
- [x] Confirmar el refresco de Power BI Desktop desde Gold de producción y
  contrastar las cifras de ventas de enero con la ejecución de los mismos CSV.
- [x] Contrastar las páginas de Productos y Clientes de Power BI con la
  ejecución de los mismos CSV.
- [ ] Confirmar el aislamiento de roles antes de retirar la publicación
  anterior.

Los ejemplos de esta guía se deben validar en una cuenta Snowflake conectada
al bucket durante la implementación.
