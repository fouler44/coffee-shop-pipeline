# Coffee Shop en dbt

El proyecto construye tablas Silver y Gold en Snowflake y conserva el historial
de clientes y productos con snapshots SCD tipo 2. Las cinco tablas Bronze
declaradas como sources se aprovisionan y cargan por separado.

Consulta el [README principal](../README.md#entornos-de-dbt) para configurar el
perfil, elegir el esquema y preparar las fuentes. Una vez que Bronze esté
cargado en `DEV`, ejecuta estos comandos desde la raíz del repositorio.

```powershell
dbt deps --project-dir coffee_shop --profiles-dir coffee_shop --target dev
dbt build --project-dir coffee_shop --profiles-dir coffee_shop --target dev
```

Para observar cada versión en las snapshots, ejecuta el build después de cada
lote. En el entorno compartido de prueba y en producción, Airflow coordina esa
secuencia.
