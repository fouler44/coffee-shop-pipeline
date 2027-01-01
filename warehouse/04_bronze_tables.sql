-- Opcional: ejecutar SET COFFEE_BRONZE_SCHEMA = 'DEV_AIRFLOW_TEST';
-- o SET COFFEE_BRONZE_SCHEMA = 'BRONZE'; antes de este archivo, en la misma sesión.
-- Sin la variable, el destino es COFFEE_SHOP.DEV.
USE ROLE ACCOUNTADMIN;
USE WAREHOUSE COFFEE_SHOP_WH;

SHOW VARIABLES LIKE 'COFFEE_BRONZE_SCHEMA';
SET COFFEE_BRONZE_TARGET = (
    SELECT 'COFFEE_SHOP.' || CASE
        WHEN schema_name IN ('DEV', 'DEV_AIRFLOW_TEST', 'BRONZE') THEN schema_name
    END
    FROM (
        SELECT COALESCE(MAX(UPPER(TRIM("value"::VARCHAR))), 'DEV') AS schema_name
        FROM TABLE(RESULT_SCAN(LAST_QUERY_ID()))
        WHERE "name" = 'COFFEE_BRONZE_SCHEMA'
    )
);
USE SCHEMA IDENTIFIER($COFFEE_BRONZE_TARGET);

CREATE TABLE IF NOT EXISTS customers (
    customer_id          VARCHAR,
    first_name           VARCHAR,
    last_name            VARCHAR,
    email                VARCHAR,
    phone                VARCHAR,
    birth_date           VARCHAR,
    registered_at        VARCHAR,
    marketing_opt_in     VARCHAR,
    source_updated_at    VARCHAR,
    source_record_id     VARCHAR,
    batch_id             VARCHAR,
    delivered_at         VARCHAR,

    -- Metadata añadida durante la carga
    _batch_id            VARCHAR NOT NULL,
    _source_file         VARCHAR NOT NULL,
    _source_row_number   NUMBER(38,0) NOT NULL,
    _ingested_at         TIMESTAMP_LTZ NOT NULL
);

CREATE TABLE IF NOT EXISTS orders (
    order_id             VARCHAR,
    customer_id          VARCHAR,
    ordered_at           VARCHAR,
    item_count           VARCHAR,
    subtotal             VARCHAR,
    source_record_id     VARCHAR,
    batch_id             VARCHAR,
    delivered_at         VARCHAR,

    -- Metadata añadida durante la carga
    _batch_id            VARCHAR NOT NULL,
    _source_file         VARCHAR NOT NULL,
    _source_row_number   NUMBER(38,0) NOT NULL,
    _ingested_at         TIMESTAMP_LTZ NOT NULL
);

CREATE TABLE IF NOT EXISTS products (
    product_id           VARCHAR,
    sku                  VARCHAR,
    name                 VARCHAR,
    category             VARCHAR,
    size                 VARCHAR,
    price                VARCHAR,
    sales_weight         VARCHAR,
    active               VARCHAR,
    source_updated_at    VARCHAR,
    source_record_id     VARCHAR,
    batch_id             VARCHAR,
    delivered_at         VARCHAR,

    -- Metadata añadida durante la carga
    _batch_id            VARCHAR NOT NULL,
    _source_file         VARCHAR NOT NULL,
    _source_row_number   NUMBER(38,0) NOT NULL,
    _ingested_at         TIMESTAMP_LTZ NOT NULL
);

CREATE TABLE IF NOT EXISTS order_items (
    order_item_id        VARCHAR,
    order_id             VARCHAR,
    product_id           VARCHAR,
    quantity             VARCHAR,
    unit_price           VARCHAR,
    line_total           VARCHAR,
    source_record_id     VARCHAR,
    batch_id             VARCHAR,
    delivered_at         VARCHAR,

    -- Metadata añadida durante la carga
    _batch_id            VARCHAR NOT NULL,
    _source_file         VARCHAR NOT NULL,
    _source_row_number   NUMBER(38,0) NOT NULL,
    _ingested_at         TIMESTAMP_LTZ NOT NULL
);

CREATE TABLE IF NOT EXISTS payments (
    payment_id           VARCHAR,
    order_id             VARCHAR,
    payment_method       VARCHAR,
    amount               VARCHAR,
    status               VARCHAR,
    paid_at              VARCHAR,
    source_record_id     VARCHAR,
    batch_id             VARCHAR,
    delivered_at         VARCHAR,
    -- Metadata añadida durante la carga
    _batch_id            VARCHAR NOT NULL,
    _source_file         VARCHAR NOT NULL,
    _source_row_number   NUMBER(38,0) NOT NULL,
    _ingested_at         TIMESTAMP_LTZ NOT NULL
);

-- dbt puede consultar las cinco fuentes Bronze del esquema seleccionado.
GRANT SELECT ON TABLE CUSTOMERS   TO ROLE DBT_ROLE;
GRANT SELECT ON TABLE PRODUCTS    TO ROLE DBT_ROLE;
GRANT SELECT ON TABLE ORDERS      TO ROLE DBT_ROLE;
GRANT SELECT ON TABLE ORDER_ITEMS TO ROLE DBT_ROLE;
GRANT SELECT ON TABLE PAYMENTS    TO ROLE DBT_ROLE;
