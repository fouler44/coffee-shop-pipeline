USE ROLE ACCOUNTADMIN;
USE WAREHOUSE COFFEE_SHOP_WH;

COPY INTO COFFEE_SHOP.DEV.ORDERS (
    order_id, customer_id, ordered_at, item_count, subtotal,
    source_record_id, batch_id, delivered_at,
    _batch_id, _source_file, _source_row_number, _ingested_at
)
FROM (
    SELECT s.$1, s.$2, s.$3, s.$4, s.$5, s.$6, s.$7, s.$8,
        'batch_001', METADATA$FILENAME, METADATA$FILE_ROW_NUMBER,
        METADATA$START_SCAN_TIME
    FROM @COFFEE_SHOP.BRONZE.COFFEE_SHOP_RAW_STAGE s
)
FILES = ('batch_001/orders.csv')
ON_ERROR = 'ABORT_STATEMENT'
FORCE = FALSE;


USE ROLE ACCOUNTADMIN;
USE WAREHOUSE COFFEE_SHOP_WH;

COPY INTO COFFEE_SHOP.DEV.CUSTOMERS (
    customer_id, first_name, last_name, email, phone,
    birth_date, registered_at, marketing_opt_in, source_updated_at,
    source_record_id, batch_id, delivered_at,
    _batch_id, _source_file, _source_row_number, _ingested_at
)
FROM (
    SELECT s.$1, s.$2, s.$3, s.$4, s.$5, s.$6,
           s.$7, s.$8, s.$9, s.$10, s.$11, s.$12,
           'batch_001', METADATA$FILENAME, METADATA$FILE_ROW_NUMBER,
           METADATA$START_SCAN_TIME
    FROM @COFFEE_SHOP.BRONZE.COFFEE_SHOP_RAW_STAGE s
)
FILES = ('batch_001/customers.csv')
ON_ERROR = 'ABORT_STATEMENT'
FORCE = FALSE;

COPY INTO COFFEE_SHOP.DEV.PRODUCTS (
    product_id, sku, name, category, size, price,
    sales_weight, active, source_updated_at,
    source_record_id, batch_id, delivered_at,
    _batch_id, _source_file, _source_row_number, _ingested_at
)
FROM (
    SELECT s.$1, s.$2, s.$3, s.$4, s.$5, s.$6,
           s.$7, s.$8, s.$9, s.$10, s.$11, s.$12,
           'batch_001', METADATA$FILENAME, METADATA$FILE_ROW_NUMBER,
           METADATA$START_SCAN_TIME
    FROM @COFFEE_SHOP.BRONZE.COFFEE_SHOP_RAW_STAGE s
)
FILES = ('batch_001/products.csv')
ON_ERROR = 'ABORT_STATEMENT'
FORCE = FALSE;

COPY INTO COFFEE_SHOP.DEV.ORDER_ITEMS (
    order_item_id, order_id, product_id, quantity, unit_price, line_total,
    source_record_id, batch_id, delivered_at,
    _batch_id, _source_file, _source_row_number, _ingested_at
)
FROM (
    SELECT s.$1, s.$2, s.$3, s.$4, s.$5, s.$6, s.$7, s.$8, s.$9,
           'batch_001', METADATA$FILENAME, METADATA$FILE_ROW_NUMBER,
           METADATA$START_SCAN_TIME
    FROM @COFFEE_SHOP.BRONZE.COFFEE_SHOP_RAW_STAGE s
)
FILES = ('batch_001/order_items.csv')
ON_ERROR = 'ABORT_STATEMENT'
FORCE = FALSE;

COPY INTO COFFEE_SHOP.DEV.PAYMENTS (
    payment_id, order_id, payment_method, amount, status, paid_at,
    source_record_id, batch_id, delivered_at,
    _batch_id, _source_file, _source_row_number, _ingested_at
)
FROM (
    SELECT s.$1, s.$2, s.$3, s.$4, s.$5, s.$6, s.$7, s.$8, s.$9,
           'batch_001', METADATA$FILENAME, METADATA$FILE_ROW_NUMBER,
           METADATA$START_SCAN_TIME
    FROM @COFFEE_SHOP.BRONZE.COFFEE_SHOP_RAW_STAGE s
)
FILES = ('batch_001/payments.csv')
ON_ERROR = 'ABORT_STATEMENT'
FORCE = FALSE;