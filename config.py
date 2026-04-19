import os
from dotenv import load_dotenv

load_dotenv()

INFLUXDB_HOST = os.getenv("INFLUXDB_HOST", "http://127.0.0.1:8181")
INFLUXDB_DATABASE = os.getenv("INFLUXDB_DATABASE", "inverter_db")
INFLUXDB_TOKEN = os.getenv("INFLUXDB_TOKEN", "my-super-secret-auth-token")
INFLUXDB_ORG = os.getenv("INFLUXDB_ORG", "my-org")
INFLUX_CLI_PATH = os.getenv("INFLUX_CLI_PATH", "influxdb3.exe")
