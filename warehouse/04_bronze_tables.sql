USE ROLE ACCOUNTADMIN;
USE DATABASE COFFEE_SHOP;
USE SCHEMA DEV;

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

-- Lectura de las fuentes Bronze de desarrollo para dbt.
GRANT SELECT ON TABLE COFFEE_SHOP.DEV.CUSTOMERS   TO ROLE DBT_ROLE;
GRANT SELECT ON TABLE COFFEE_SHOP.DEV.PRODUCTS    TO ROLE DBT_ROLE;
GRANT SELECT ON TABLE COFFEE_SHOP.DEV.ORDERS      TO ROLE DBT_ROLE;
GRANT SELECT ON TABLE COFFEE_SHOP.DEV.ORDER_ITEMS TO ROLE DBT_ROLE;
GRANT SELECT ON TABLE COFFEE_SHOP.DEV.PAYMENTS    TO ROLE DBT_ROLE;