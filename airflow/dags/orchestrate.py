import logging

from airflow.providers.snowflake.hooks.snowflake import SnowflakeHook
from airflow.sdk import Param, dag, get_current_context, task

logger = logging.getLogger(__name__)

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

def configuracion_entorno():
    entorno = get_current_context()["params"]["entorno"]
    return ENTORNOS[entorno]

@dag(
    schedule=None,
    params={
        "batch_id": Param("batch_001", type="string", pattern=r"^batch_[0-9]{3}$"),
        "entorno": Param("prueba", type="string", enum=["prueba", "prod"]),
    },
    max_active_runs=1
)
def orchestrate():

    @task
    def listar_archivos():
        batch_id = get_current_context()["params"]["batch_id"]
        stage_path = f"@COFFEE_SHOP.BRONZE.COFFEE_SHOP_RAW_STAGE/{batch_id}/"

        config = configuracion_entorno()

        hook = SnowflakeHook(snowflake_conn_id=config["conexion"])
        archivos = hook.get_records(f"LIST {stage_path}")

        esperados = {
        "customers.csv",
        "orders.csv",
        "order_items.csv",
        "payments.csv",
        "products.csv",
        }
        
        encontrados = {fila[0].rsplit("/", 1)[-1] for fila in archivos}
        
        faltantes = esperados - encontrados

        if faltantes:
            nombres_faltantes = ", ".join(sorted(faltantes))
            raise FileNotFoundError(
                f"El lote {batch_id} está incompleto. Faltan: {nombres_faltantes}"
            )

        logger.info("Lote %s validado: están los cinco CSV esperados", batch_id)
        
        logger.info("Lote %s: %d archivo(s)", batch_id, len(archivos))
        for nombre, tamano, _md5, modificado in archivos:
            logger.info("%s | %s bytes | modificado: %s", nombre, tamano, modificado)
            
    @task
    def cargar_orders():
        batch_id = get_current_context()["params"]["batch_id"]
        logger.info("Cargando orders del lote %s", batch_id)
        
        config = configuracion_entorno()
        hook = SnowflakeHook(snowflake_conn_id=config["conexion"])
        resultado = hook.run(f"""
            COPY INTO {config["esquema_bronze"]}.ORDERS (
                order_id, customer_id, ordered_at, item_count, subtotal,
                source_record_id, batch_id, delivered_at,
                _batch_id, _source_file, _source_row_number, _ingested_at
            )
            FROM (
                SELECT s.$1, s.$2, s.$3, s.$4, s.$5, s.$6, s.$7, s.$8,
                    '{batch_id}', METADATA$FILENAME, METADATA$FILE_ROW_NUMBER,
                    METADATA$START_SCAN_TIME
                FROM @COFFEE_SHOP.BRONZE.COFFEE_SHOP_RAW_STAGE s
            )
            FILES = ('{batch_id}/orders.csv')
            ON_ERROR = 'ABORT_STATEMENT'
            FORCE = FALSE;
        """)
        
        logger.info("Resultado del COPY de orders para %s: %s", batch_id, resultado)
        
    @task
    def cargar_customers():
        batch_id = get_current_context()["params"]["batch_id"]
        logger.info("Cargando customers del lote %s", batch_id)
        
        config = configuracion_entorno()
        hook = SnowflakeHook(snowflake_conn_id=config["conexion"])
        resultado = hook.run(f"""
            COPY INTO {config["esquema_bronze"]}.CUSTOMERS (
                customer_id, first_name, last_name, email, phone,
                birth_date, registered_at, marketing_opt_in, source_updated_at,
                source_record_id, batch_id, delivered_at,
                _batch_id, _source_file, _source_row_number, _ingested_at
            )
            FROM (
                SELECT s.$1, s.$2, s.$3, s.$4, s.$5, s.$6,
                    s.$7, s.$8, s.$9, s.$10, s.$11, s.$12,
                    '{batch_id}', METADATA$FILENAME, METADATA$FILE_ROW_NUMBER,
                    METADATA$START_SCAN_TIME
                FROM @COFFEE_SHOP.BRONZE.COFFEE_SHOP_RAW_STAGE s
            )
            FILES = ('{batch_id}/customers.csv')
            ON_ERROR = 'ABORT_STATEMENT'
            FORCE = FALSE;
        """)
        
        logger.info("Resultado del COPY de customers para %s: %s", batch_id, resultado)
        
    @task
    def cargar_products():
        batch_id = get_current_context()["params"]["batch_id"]
        logger.info("Cargando products del lote %s", batch_id)
        
        config = configuracion_entorno()
        hook = SnowflakeHook(snowflake_conn_id=config["conexion"])
        resultado = hook.run(f"""
            COPY INTO {config["esquema_bronze"]}.PRODUCTS (
                product_id, sku, name, category, size, price,
                sales_weight, active, source_updated_at,
                source_record_id, batch_id, delivered_at,
                _batch_id, _source_file, _source_row_number, _ingested_at
            )
            FROM (
                SELECT s.$1, s.$2, s.$3, s.$4, s.$5, s.$6,
                    s.$7, s.$8, s.$9, s.$10, s.$11, s.$12,
                    '{batch_id}', METADATA$FILENAME, METADATA$FILE_ROW_NUMBER,
                    METADATA$START_SCAN_TIME
                FROM @COFFEE_SHOP.BRONZE.COFFEE_SHOP_RAW_STAGE s
            )
            FILES = ('{batch_id}/products.csv')
            ON_ERROR = 'ABORT_STATEMENT'
            FORCE = FALSE;
        """)
        
        logger.info("Resultado del COPY de products para %s: %s", batch_id, resultado)
        
    @task
    def cargar_order_items():
        batch_id = get_current_context()["params"]["batch_id"]
        logger.info("Cargando order_items del lote %s", batch_id)
        
        config = configuracion_entorno()
        hook = SnowflakeHook(snowflake_conn_id=config["conexion"])
        resultado = hook.run(f"""
            COPY INTO {config["esquema_bronze"]}.ORDER_ITEMS (
                order_item_id, order_id, product_id, quantity, unit_price, line_total,
                source_record_id, batch_id, delivered_at,
                _batch_id, _source_file, _source_row_number, _ingested_at
            )
            FROM (
                SELECT s.$1, s.$2, s.$3, s.$4, s.$5, s.$6, s.$7, s.$8, s.$9,
                    '{batch_id}', METADATA$FILENAME, METADATA$FILE_ROW_NUMBER,
                    METADATA$START_SCAN_TIME
                FROM @COFFEE_SHOP.BRONZE.COFFEE_SHOP_RAW_STAGE s
            )
            FILES = ('{batch_id}/order_items.csv')
            ON_ERROR = 'ABORT_STATEMENT'
            FORCE = FALSE;
        """)
        
        logger.info("Resultado del COPY de order_items para %s: %s", batch_id, resultado)
        
    @task
    def cargar_payments():
        batch_id = get_current_context()["params"]["batch_id"]
        logger.info("Cargando payments del lote %s", batch_id)
        
        config = configuracion_entorno()
        hook = SnowflakeHook(snowflake_conn_id=config["conexion"])
        resultado = hook.run(f"""
            COPY INTO {config["esquema_bronze"]}.PAYMENTS (
                payment_id, order_id, payment_method, amount, status, paid_at,
                source_record_id, batch_id, delivered_at,
                _batch_id, _source_file, _source_row_number, _ingested_at
            )
            FROM (
                SELECT s.$1, s.$2, s.$3, s.$4, s.$5, s.$6, s.$7, s.$8, s.$9,
                    '{batch_id}', METADATA$FILENAME, METADATA$FILE_ROW_NUMBER,
                    METADATA$START_SCAN_TIME
                FROM @COFFEE_SHOP.BRONZE.COFFEE_SHOP_RAW_STAGE s
            )
            FILES = ('{batch_id}/payments.csv')
            ON_ERROR = 'ABORT_STATEMENT'
            FORCE = FALSE;
        """)

        logger.info("Resultado del COPY de payments para %s: %s", batch_id, resultado)
        
    @task.bash
    def build_silver_dbt():
        target = configuracion_entorno()["target_dbt"]
        return (
            f"dbt build --select \"source:bronze\" \"path:models/silver\" \"path:snapshots\" "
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
        >> cargar_orders()
        >> cargar_customers()
        >> cargar_products()
        >> cargar_order_items()
        >> cargar_payments()
        >> build_silver_dbt()
        >> build_gold_dbt()
    )

orchestrate()