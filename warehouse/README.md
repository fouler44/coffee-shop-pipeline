# Aprovisionamiento de Snowflake

## Infraestructura y acceso a S3

1. Ejecuta [`01_setup.sql`](01_setup.sql) para crear el warehouse, la base,
   los esquemas y `DBT_ROLE`. Sustituye el marcador `usuario` al conceder el rol.
2. Ajusta el ARN del rol y la ubicación de S3 en
   [`02_storage_integration.sql`](02_storage_integration.sql). Ejecuta el script
   y configura la confianza del rol de AWS con los valores que devuelve
   `DESC INTEGRATION`. La [guía de migración](../MIGRACION_SNOWFLAKE_S3.md#1-preparar-aws-y-snowflake)
   describe esa configuración.
3. Ejecuta [`03_stage_and_formats.sql`](03_stage_and_formats.sql) con la misma
   ubicación de S3. El script crea el stage común sobre `raw/` y el formato CSV.
   Su `LIST` final comprueba el acceso a `batch_001` una vez publicado.

## Tablas Bronze y permisos de ejecución

[`04_bronze_tables.sql`](04_bronze_tables.sql) crea las cinco tablas Bronze
en `DEV` por defecto. Para aprovisionar Airflow, ejecuta el mismo archivo una
vez por destino. Antes de cada ejecución, selecciona el esquema en la misma
sesión de Snowflake.

```sql
SET COFFEE_BRONZE_SCHEMA = 'DEV_AIRFLOW_TEST';
-- Ejecutar 04_bronze_tables.sql en esta misma sesión.

SET COFFEE_BRONZE_SCHEMA = 'BRONZE';
-- Ejecutar 04_bronze_tables.sql en esta misma sesión.
```

Si ya seleccionaste un destino en esta sesión, ejecuta
`UNSET COFFEE_BRONZE_SCHEMA;` para volver al valor predeterminado. El archivo
concede a `DBT_ROLE` el permiso de consultar las cinco tablas seleccionadas.

Después de crear el stage y las tablas Bronze de prueba y producción, ejecuta
[`07_runtime_grants.sql`](07_runtime_grants.sql) como `ACCOUNTADMIN`. Completa
los permisos de `DBT_ROLE` para que Airflow lea el stage y cargue las cinco
tablas de cada entorno, y para que dbt cree modelos y snapshots en
`DEV_AIRFLOW_TEST`. Los permisos de dbt sobre `SILVER` y `GOLD` se conceden en
`01_setup.sql`.

El mismo script concede a `COFFEE_POWERBI_ROLE` acceso de lectura a las tablas
actuales y futuras de `COFFEE_SHOP.GOLD`. Asigna ese rol al usuario de Power BI.

## Permisos de CI

[`06_ci_role.sql`](06_ci_role.sql) concede a CI acceso a las fuentes Bronze y a
las snapshots de prueba existentes. Ejecútalo después de que el primer build
de prueba haya creado esas snapshots.

## Carga manual en DEV

Para el desarrollo local, [`05_copy_into.sql`](05_copy_into.sql) muestra cómo
cargar `batch_001` desde el stage a las cinco tablas Bronze de `DEV`.
