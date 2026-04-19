from influxdb_client_3 import InfluxDBClient3, Point
import config
from auth_manager import generate_new_token
from domain import InverterMeasurement

class InfluxRepository:
    def __init__(self):
        # Para InfluxDB 3.0 Core
        self._init_client(config.INFLUXDB_TOKEN)

    def _init_client(self, token):
        self.client = InfluxDBClient3(
            host=config.INFLUXDB_HOST,
            token=token,
            org=config.INFLUXDB_ORG,
            database=config.INFLUXDB_DATABASE
        )

    def write_measurement(self, measurement: InverterMeasurement):
        # Convertimos la entidad de dominio a un Point de InfluxDB
        point = (
            Point("measure")
            .tag("status", measurement.status)
            .field("power_w", float(measurement.power_w))
            .field("energy_today_kwh", float(measurement.energy_today_kwh))
            .field("energy_total_kwh", float(measurement.energy_total_kwh))
            .field("pv_voltage_v", float(measurement.pv_voltage_v))
            .field("pv_current_a", float(measurement.pv_current_a))
            .field("grid_voltage_v", float(measurement.grid_voltage_v))
            .field("grid_frequency_hz", float(measurement.grid_frequency_hz))
            .field("temperature_inverter_c", float(measurement.temperature_inverter_c))
            .field("temperature_panel_c", float(measurement.temperature_panel_c))
        )
        # Asignamos el timestamp (por default el SDK de la v3 usa ns desde epoch)
        point = point.time(measurement.timestamp)
        
        # Intentamos Escribir en InfluxDB
        try:
            self.client.write(record=point)
        except Exception as e:
            error_message = str(e).lower()
            if "401" in error_message or "unauthorized" in error_message or "unauthenticated" in error_message:
                print("\n[!] Error 401: El Token almacenado es inválido o no existe.")
                nuevo_token = generate_new_token()
                
                if nuevo_token:
                    # Actualizamos memoria de la app y reconectamos
                    config.INFLUXDB_TOKEN = nuevo_token
                    self._init_client(nuevo_token)
                    
                    # Reintento final de escritura
                    print("[*] Reintentando envío con el nuevo token...")
                    self.client.write(record=point)
                else:
                    raise Exception("Incapaz de auto-generar token mediante CLI.")
            else:
                raise e
