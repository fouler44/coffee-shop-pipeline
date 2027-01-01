import logging

import pendulum

from airflow.providers.common.sql.hooks.handlers import fetch_all_handler
from airflow.providers.snowflake.hooks.snowflake import SnowflakeHook
from airflow.sdk import Param, dag, get_current_context, task

logger = logging.getLogger(__name__)

STAGE = "@COFFEE_SHOP.BRONZE.COFFEE_SHOP_RAW_STAGE"

ENTORNOS = {
    "prueba": {
        "conexion": "coffee_shop_snowflake",
        "esquema_bronze": "COFFEE_SHOP.DEV_AIRFLOW_TEST",
        "target_dbt": "dev",
    },
    "prod": {
        "conexion": "coffee_shop_snowflake_prod",
        "esquema_bronze": "COFFEE_SHOP.BRONZE",
        "target_dbt": "prod",
    },
}

# Las columnas de origen siguen el orden del CSV, antes de la metadata de ingesta.
COLUMNAS_ENTIDAD = {
    "orders": ("order_id", "customer_id", "ordered_at", "item_count", "subtotal"),
    "customers": (
        "customer_id", "first_name", "last_name", "email", "phone",
        "birth_date", "registered_at", "marketing_opt_in", "source_updated_at",
    ),
    "products": (
        "product_id", "sku", "name", "category", "size", "price",
        "sales_weight", "active", "source_updated_at",
    ),
    "order_items": ("order_item_id", "order_id", "product_id", "quantity", "unit_price", "line_total"),
    "payments": ("payment_id", "order_id", "payment_method", "amount", "status", "paid_at"),
}
COLUMNAS_COMUNES = ("source_record_id", "batch_id", "delivered_at")


def configuracion_entorno():
    entorno = get_current_context()["params"]["entorno"]
    return ENTORNOS[entorno]


@dag(
    params={
        "batch_id": Param("batch_001", type="string", pattern=r"^batch_[0-9]{3}$"),
        "entorno": Param("prueba", type="string", enum=["prueba", "prod"]),
    },
    max_active_runs=1,
    start_date=pendulum.datetime(2025, 1, 1, tz="America/Mexico_City"),
    schedule="@daily",
)
def orchestrate():

    @task
    def listar_archivos():
        batch_id = get_current_context()["params"]["batch_id"]
        config = configuracion_entorno()
        hook = SnowflakeHook(snowflake_conn_id=config["conexion"])
        archivos = hook.get_records(f"LIST {STAGE}/{batch_id}/")

        esperados = {f"{entidad}.csv" for entidad in COLUMNAS_ENTIDAD}
        encontrados = {nombre.partition(f"/{batch_id}/")[2] for nombre, *_ in archivos}
        faltantes = esperados - encontrados
        if faltantes:
            nombres_faltantes = ", ".join(sorted(faltantes))
            raise FileNotFoundError(
                f"El lote {batch_id} está incompleto. Faltan: {nombres_faltantes}"
            )

        logger.info("Lote %s validado: %s", batch_id, ", ".join(sorted(esperados)))

    @task
    def cargar_archivo(entidad):
        batch_id = get_current_context()["params"]["batch_id"]
        config = configuracion_entorno()
        destino = f"{config['esquema_bronze']}.{entidad.upper()}"
        archivo = f"{batch_id}/{entidad}.csv"
        columnas = COLUMNAS_ENTIDAD[entidad] + COLUMNAS_COMUNES
        campos = ", ".join(f"s.${posicion}" for posicion in range(1, len(columnas) + 1))
        sql = f"""
            COPY INTO {destino} (
                {", ".join(columnas)},
                _batch_id, _source_file, _source_row_number, _ingested_at
            )
            FROM (
                SELECT {campos},
                    '{batch_id}', METADATA$FILENAME, METADATA$FILE_ROW_NUMBER,
                    METADATA$START_SCAN_TIME
                FROM {STAGE} s
            )
            FILES = ('{archivo}')
            ON_ERROR = 'ABORT_STATEMENT'
            FORCE = FALSE
        """

        hook = SnowflakeHook(snowflake_conn_id=config["conexion"])
        try:
            resultados = hook.run(sql, handler=fetch_all_handler, return_dictionaries=True)
        except Exception as error:
            logger.exception(
                "COPY fallido archivo=%s destino=%s query_id=%s",
                archivo, destino, getattr(error, "sfqid", None),
            )
            raise

        query_id = hook.query_ids[0]
        if resultados is None or len(resultados) != 1:
            raise RuntimeError(
                f"COPY de {archivo} a {destino} no devolvió un resultado por archivo "
                f"(query_id={query_id})"
            )

        resultado = {clave.lower(): valor for clave, valor in resultados[0].items()}
        estado = resultado["status"]
        filas_leidas = resultado.get("rows_parsed")
        filas_cargadas = resultado.get("rows_loaded")
        errores = resultado.get("errors_seen")
        ya_cargado = (
            estado == "LOAD_SKIPPED"
            and resultado.get("first_error") == "File was loaded before."
        )
        logger.info(
            "COPY archivo=%s destino=%s query_id=%s estado=%s "
            "filas_leidas=%s filas_cargadas=%s errores=%s archivo_ya_cargado=%s",
            archivo, destino, query_id, estado, filas_leidas, filas_cargadas, errores,
            ya_cargado,
        )
        if not ya_cargado and (estado != "LOADED" or errores != 0):
            raise RuntimeError(
                f"COPY de {archivo} a {destino} devolvió {estado} (query_id={query_id})"
            )

    @task.bash
    def build_silver_dbt():
        target = configuracion_entorno()["target_dbt"]
        return (
            "dbt build --select \"source:bronze\" \"path:models/silver\" \"path:snapshots\" "
            "--project-dir /opt/airflow/coffee_shop "
            "--profiles-dir /opt/airflow/coffee_shop "
            f"--target {target} --indirect-selection cautious"
        )

    @task.bash
    def build_gold_dbt():
        target = configuracion_entorno()["target_dbt"]
        return (
            "dbt build --select \"path:models/gold\" "
            "--project-dir /opt/airflow/coffee_shop "
            "--profiles-dir /opt/airflow/coffee_shop "
            f"--target {target}"
        )

    (
        listar_archivos()
        >> cargar_archivo.override(task_id="cargar_orders")("orders")
        >> cargar_archivo.override(task_id="cargar_customers")("customers")
        >> cargar_archivo.override(task_id="cargar_products")("products")
        >> cargar_archivo.override(task_id="cargar_order_items")("order_items")
        >> cargar_archivo.override(task_id="cargar_payments")("payments")
        >> build_silver_dbt()
        >> build_gold_dbt()
    )

orchestrate()
