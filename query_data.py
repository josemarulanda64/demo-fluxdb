import json
import config
from influxdb_client_3 import InfluxDBClient3

def main():
    print("Iniciando conexión a InfluxDB para consultar datos...")
    
    # Inicializamos el cliente de versión 3
    client = InfluxDBClient3(
        host=config.INFLUXDB_HOST,
        token=config.INFLUXDB_TOKEN,
        org=config.INFLUXDB_ORG,
        database=config.INFLUXDB_DATABASE
    )
    
    # Escribiremos una consulta SQL estándar. En InfluxDB 3 usamos SQL!
    query = """
        SELECT *
        FROM \"measure\"
        ORDER BY time DESC
        LIMIT 5
    """
    
    try:
        # Ejecutamos la consulta. Retorna una tabla de formato Apache Arrow (PyArrow)
        table = client.query(query=query, language="sql")
        
        # PyArrow permite convertir los datos fácilmente a una lista de diccionarios
        # table.to_pylist() devuelve lista de diccionarios
        results = table.to_pylist()
        
        # Para que los objetos 'datetime' de pyarrow no fallen al convertir a JSON, pasamos default=str
        json_output = json.dumps(results, indent=4, default=str)
        
        print("\n--- Resultados en formato JSON ---")
        print(json_output)
        
    except Exception as e:
        print(f"Error consultando los datos: {e}")

if __name__ == "__main__":
    main()
