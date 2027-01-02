# Reporte de Power BI

El reporte lee las tablas de producción de `COFFEE_SHOP.GOLD` con el conector
de Snowflake en modo **Importar**. Tiene tres páginas.

- **Ventas** muestra el importe mensual, los pedidos, las unidades y el ticket promedio.
- **Productos** muestra los rankings por importe y unidades, y las ventas por categoría.
- **Clientes** muestra los compradores identificados y la recompra por cohorte mensual.

## Actualizar los datos

1. Espera a que Airflow termine el build de Gold en producción.
2. Abre [coffee-shop-powerbi.pbix](coffee-shop-powerbi.pbix) en Power BI Desktop
   y pulsa **Inicio → Actualizar**. La conexión usa el warehouse `COFFEE_SHOP_WH`
   y un usuario de Snowflake con el rol `COFFEE_POWERBI_ROLE`. Los permisos se
   describen en el [README de Snowflake](../warehouse/README.md#tablas-bronze-y-permisos-de-ejecución).
3. Para comprobar los datos de la simulación, filtra enero de 2025 en **Ventas**.
   El refresco validado mostró **4.057 pedidos** y **509.648 de importe**.

En Power Query, las consultas auxiliares `sf_*` leen las seis tablas Gold.
Las consultas originales convierten los nombres de las columnas a minúsculas
para conservar los nombres que usa el modelo del reporte.
