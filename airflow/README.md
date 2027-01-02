# Carga de lotes con Airflow

El DAG [`orchestrate`](dags/orchestrate.py) valida los archivos del lote en el
stage de Snowflake, los carga en Bronze con `COPY INTO` y ejecuta dbt para
construir Silver, actualizar las snapshots y construir Gold.

## Configurar Airflow

Prepara el stage, las tablas y los permisos de ejecución con el
[README de Snowflake](../warehouse/README.md). Configura en Airflow la conexión
de Snowflake del entorno y usa el target de dbt indicado en la tabla.

| `entorno` | Conexión de Airflow | Destino Bronze | Target de dbt |
|---|---|---|---|
| `prueba` | `coffee_shop_snowflake` | `COFFEE_SHOP.DEV_AIRFLOW_TEST` | `dev` |
| `prod` | `coffee_shop_snowflake_prod` | `COFFEE_SHOP.BRONZE` | `prod` |

Para el entorno local de [Docker Compose](docker-compose.yaml), copia el
[perfil de ejemplo](../coffee_shop/profiles.example.yml) a `coffee_shop/profiles.yml`
y configura en `airflow/.env` las variables del target que vas a usar y
`FERNET_KEY` para Airflow. Adapta al equipo el montaje de la clave privada en
Compose y usa su ruta dentro del contenedor en la variable del perfil. Para
`prueba`, define `COFFEE_DBT_SCHEMA=DEV_AIRFLOW_TEST`.

Desde `airflow/`, inicia los servicios e instala las dependencias de dbt. Este
ejemplo prepara el target `dev` para `prueba`.

```powershell
docker compose up -d --build
docker compose exec airflow-worker dbt deps --project-dir /opt/airflow/coffee_shop --profiles-dir /opt/airflow/coffee_shop --target dev
```

## Preparar el lote

Sube los cinco CSV de `raw/batch_NNN/` al prefijo del mismo nombre en el bucket
configurado en el stage. Por ejemplo, copia los archivos de
`data/coffee_2025_csv/raw/batch_001/` a `raw/batch_001/` en S3. Los nombres exactos
de los archivos figuran en el [README del generador](../coffee-data-generator/README.md#archivos).

## Ejecutar el DAG

En la interfaz de Airflow, abre `orchestrate` y lanza una ejecución manual con
el ID del lote y el entorno. Por ejemplo, para cargar el primer lote en prueba,
usa estos parámetros.

```json
{
  "batch_id": "batch_001",
  "entorno": "prueba"
}
```

El DAG tiene una programación diaria con `batch_001` y `prueba` como parámetros
predeterminados. El `batch_id` de cada ejecución selecciona la carpeta en S3 y
se registra como `_batch_id` en Bronze. Se conservan `batch_id` y `delivered_at`
tal como llegan en el CSV.

Para reproducir el historial desde un destino limpio, ejecuta `batch_001` a
`batch_006` en orden en el mismo entorno. Espera a que termine el DAG de cada
lote antes de lanzar el siguiente para que las snapshots registren los cambios
de cada entrega.
