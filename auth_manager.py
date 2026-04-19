import os
import subprocess
import re
from dotenv import set_key
import config

INFLUX_CLI_PATH = config.INFLUX_CLI_PATH
ENV_FILE = ".env"

def generate_new_token():
    print("[*] Intentando crear Token inicial en el CLI por orden de seguridad...")
    try:
        # Intentamos crear el token inicial. Si este no es un servidor virgen, InfluxDB no lo permitirá.
        result = subprocess.run(
            [INFLUX_CLI_PATH, "create", "token", "--admin"],
            capture_output=True,
            text=True,
            check=False
        )
        
        output = result.stdout + result.stderr
        match = re.search(r"Token:\s*([^\s]+)", output)
        
        if match:
            new_token = match.group(1)
            set_key(ENV_FILE, "INFLUXDB_TOKEN", new_token)
            os.environ["INFLUXDB_TOKEN"] = new_token
            print("[*] ¡Nuevo Token principal auto-generado y enlazado!")
            return new_token
        elif "already exists" in output.lower() or "not authenticated" in output.lower() or "unauthorized" in output.lower():
            print("\n[!!!] ALERTA DE SEGURIDAD [!!!]")
            print("El servidor InfluxDB ya posee un token de administrador configurado y está blindado.")
            print("Python no puede sobre-escribirlo (auto-generar uno nuevo) porque eso sería un fallo inmenso de seguridad (cualquiera podría hackear la DB).")
            print("→ Por favor, abre el archivo .env y restaura tu Token original que empizeza con (apiv3_...) validando que lo hayas copiado bien.")
            return None
        else:
            print(f"Salida inesperada del CLI al intentar generar: {output}")
            return None
            
    except Exception as e:
        print(f"[!] Módulo de autogeneración falló de manera estructural: {e}")
        return None
