from airflow.sdk import dag, task, get_current_context
import os
import csv

@dag(
    schedule=None,
    params={"batch_id": "batch_001"},
)
def buscar_csv():
    @task
    def buscar_archivo():
        batch_id = get_current_context()["params"]["batch_id"]
        PATH = os.path.join("/opt/airflow/data", "coffee_2025_csv", "raw", batch_id, "orders.csv")
        
        # Lógica para buscar el archivo CSV
        if not os.path.isfile(PATH):
            raise FileNotFoundError(f"No se encontró el CSV: {PATH}")
        return PATH

    @task
    def contar_filas(path):
        # Lógica para contar las filas del archivo CSV
        with open(path, encoding="utf-8", newline="") as file:
            rows = csv.reader(file)
            next(rows, None)
            return sum(1 for _ in rows)
    
    
    first = buscar_archivo()
    second = contar_filas(first)

buscar_csv()