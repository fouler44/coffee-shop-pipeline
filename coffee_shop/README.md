# Coffee Shop en dbt

dbt reconstruye las tablas Silver y Gold con cada build del pipeline y conserva
el historial de clientes y productos con snapshots SCD tipo 2. Las cinco tablas
Bronze se aprovisionan y cargan por separado y dbt las declara como fuentes.

## Entornos de dbt

Todos los targets usan la base `COFFEE_SHOP` y el warehouse `COFFEE_SHOP_WH`.
La [macro de esquemas](macros/generate_schema_name.sql) define las salidas de dbt.
La [fuente Bronze](models/bronze/_sources.yml) define el esquema de lectura.

| Uso | Target | Bronze que lee dbt | Salidas de dbt |
|---|---|---|---|
| Desarrollo local | `dev` | `DEV` por defecto | El esquema del target |
| Airflow en prueba | `dev` | `DEV_AIRFLOW_TEST` | `DEV_AIRFLOW_TEST` |
| GitHub Actions | `ci` | `DEV_AIRFLOW_TEST` | Un esquema transitorio por ejecución |
| Airflow en producción | `prod` | `BRONZE` | `SILVER` (incluye snapshots) y `GOLD` |

## Configuración local

Instala la misma versión de dbt que usan GitHub Actions y Airflow.

```powershell
uv tool install --python 3.13 dbt==2.0.9
dbt --version
```

Si todavía no tienes un perfil local, copia [`profiles.example.yml`](profiles.example.yml)
a `coffee_shop/profiles.yml`. Git ignora el perfil local.

```powershell
Copy-Item coffee_shop/profiles.example.yml coffee_shop/profiles.yml
```

El target `dev` lee estas variables del entorno donde ejecutas dbt.

- `SNOWFLAKE_ACCOUNT` y `SNOWFLAKE_USER` identifican la cuenta y el usuario.
- `COFFEE_DBT_KEY_PATH` indica la ruta de la clave privada.
- `DBT_ENV_SECRET_SNOWFLAKE_KEY_PASSPHRASE` contiene la frase de la clave.
- `COFFEE_DBT_SCHEMA` permite cambiar el esquema de `dev`. Su valor
  predeterminado es `DEV`.

## Ejecutar el build local

Prepara y carga los datos Bronze en el esquema de `dev`. La
[guía de Snowflake](../warehouse/README.md#carga-manual-en-dev) enlaza a un ejemplo
de carga en `DEV`. Luego ejecuta estos comandos desde la raíz del repositorio.

```powershell
dbt deps --project-dir coffee_shop --profiles-dir coffee_shop --target dev
dbt build --project-dir coffee_shop --profiles-dir coffee_shop --target dev
```

## Historial de clientes y productos

`silver_customers` y `silver_products` deduplican por `source_record_id` y
seleccionan la versión más reciente por ID de negocio. Las snapshots usan
`source_updated_at` para detectar versiones y mantienen los intervalos
`dbt_valid_from` y `dbt_valid_to`. Gold usa esos intervalos para asociar cada venta
con las versiones vigentes en `ordered_at`.

Ejecuta el build después de cada lote para que las snapshots observen cada
versión. En prueba y producción, el [DAG de Airflow](../airflow/README.md#ejecutar-el-dag)
coordina esa secuencia.

## Integración continua

El [workflow de GitHub Actions](../.github/workflows/ci.yml) valida dbt en pull
requests del mismo repositorio hacia `main` y admite ejecuciones manuales.
Usa el target `ci` para leer las tablas Bronze de `DEV_AIRFLOW_TEST`.

Cada ejecución crea un esquema transitorio propio y clona allí las snapshots
de clientes y productos del entorno de prueba para conservar su historial.
Luego ejecuta `dbt build` para construir y probar los modelos. Al salir, el
[script de CI](../.github/scripts/dbt-ci.sh) elimina el esquema de la ejecución.
