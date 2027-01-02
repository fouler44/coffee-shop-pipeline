# Coffee Shop Data Engineering Project

Este proyecto recorre el flujo de datos de una cafetería simulada, desde los
archivos CSV hasta un reporte en Power BI. Los seis lotes mensuales cubren de
enero a junio de 2025 e incluyen cambios de precios, duplicados y pagos tardíos
para practicar la ingesta por lotes, la limpieza y el seguimiento de cambios.

## Cómo funciona el pipeline

![Flujo de datos de Python a Power BI mediante Amazon S3 y las capas Bronze, Silver y Gold de Snowflake, con Airflow y dbt](assets/flujo-del-pipeline.png)

<sub>Icono de bucket de Amazon S3 de [AWS Labs](https://github.com/awslabs/aws-icons-for-plantuml/blob/main/dist/Storage/SimpleStorageServiceBucket.png), bajo licencia [CC BY-ND 2.0](https://creativecommons.org/licenses/by-nd/2.0/).</sub>

1. **Python y Amazon S3.** El generador crea los CSV de clientes, productos,
   pedidos, líneas de pedido y pagos. S3 guarda los archivos originales por lote.
2. **Airflow y Snowflake Bronze.** Airflow coordina el procesamiento de cada
   lote. Snowflake carga los CSV de S3 con `COPY INTO` y registra el archivo,
   el número de fila, el lote y la fecha de ingesta.
3. **dbt y Snowflake Silver.** dbt limpia los datos, aplica tipos y elimina
   duplicados. Sus snapshots conservan las versiones de clientes y productos
   mediante SCD tipo 2.
4. **dbt y Snowflake Gold.** dbt prepara las tablas para analizar ventas,
   productos y clientes.
5. **Power BI.** El reporte importa las tablas Gold de Snowflake para mostrar
   los indicadores de la cafetería.

## Estructura del repositorio

```text
coffee-shop-pipeline/
├── coffee-data-generator/  Generador de datos y pruebas
├── airflow/                DAG y configuración de Airflow
├── warehouse/              Scripts de aprovisionamiento y carga de Snowflake
├── coffee_shop/            Modelos, snapshots y pruebas de dbt
├── powerbi/                Reporte de Power BI
└── .github/workflows/      Validación de dbt en GitHub Actions
```

## Entornos de dbt

El [README de dbt](coffee_shop/README.md#entornos-de-dbt) describe los esquemas
de desarrollo, prueba, CI y producción, y explica cómo ejecutar el build local.

## Aprovisionamiento

Los scripts SQL preparan la conexión de Snowflake con S3, las tablas Bronze
y los permisos para Airflow, dbt, CI y Power BI. Consulta el
[README de aprovisionamiento](warehouse/README.md) para ver el orden de ejecución.

## Carga con Airflow

El [README de Airflow](airflow/README.md) explica cómo subir los CSV de cada lote
a S3 y lanzar el DAG `orchestrate` en prueba o producción.

## Validación con GitHub Actions

GitHub Actions valida los modelos y las pruebas de dbt en Snowflake. El
[README de dbt](coffee_shop/README.md#integración-continua) describe cuándo se
ejecuta CI y qué datos usa.

## Power BI

El reporte de Power BI Desktop analiza ventas, productos y clientes con datos
de `COFFEE_SHOP.GOLD`. Consulta el [README de Power BI](powerbi/README.md) para
abrir el reporte y actualizar sus datos.

## Datos de origen

El generador escribe los seis lotes en `data/coffee_2025_csv/`. Usa los CSV de
`raw/` para el pipeline y reserva `reference/` para validar los resultados. El
[README del generador](coffee-data-generator/README.md) reúne los comandos y las
reglas de la simulación, incluido el contrato de datos.
