# Reporte de Power BI

Abre [coffee-shop-powerbi.pbix](coffee-shop-powerbi.pbix) en Power BI Desktop.
El reporte lee las tablas de producción de `COFFEE_SHOP.GOLD` con el conector
de Snowflake en modo **Importar** y tiene tres páginas:

- **Ventas** muestra el importe mensual, los pedidos, las unidades y el ticket promedio.
- **Productos** muestra los rankings por importe y unidades, y las ventas por categoría.
- **Clientes** muestra los compradores identificados y la recompra por cohorte mensual.

## Actualizar los datos

1. Espera a que Airflow termine el build de Gold en producción.
2. Abre el `.pbix` y pulsa **Inicio → Actualizar**. Si Power BI pide credenciales,
   usa un usuario de Snowflake con el rol `COFFEE_POWERBI_ROLE`. La conexión usa
   el warehouse `COFFEE_SHOP_WH`.
3. Para comprobar los datos de la simulación, filtra enero de 2025 en **Ventas**.
   El refresco validado mostró **4.057 pedidos** y **509.648 de importe**.

En Power Query, las consultas auxiliares `sf_*` leen las seis tablas Gold.
Las consultas originales convierten los nombres de las columnas a minúsculas
para conservar los nombres que usa el modelo del reporte.

El [script de permisos](../warehouse/07_runtime_grants.sql) concede
`SELECT` sobre las tablas actuales de `COFFEE_SHOP.GOLD` y registra el mismo
permiso para las futuras. Así, las tablas que dbt vuelve a crear en ese esquema
siguen disponibles para `COFFEE_POWERBI_ROLE`. Tras aplicar el script, puedes
comprobarlo con un build de Gold seguido de un refresco en Power BI Desktop.
