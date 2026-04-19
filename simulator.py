import time
import random
from datetime import datetime, timezone
from domain import InverterMeasurement
from repository import InfluxRepository

class InverterSimulatorService:
    def __init__(self, repository: InfluxRepository):
        self.repository = repository
        # Valores iniciales base para la simulación
        self.energy_today_kwh = 23.5
        self.energy_total_kwh = 15432.8

    def simulate_reading(self) -> InverterMeasurement:
        # Simulamos incrementos pequeños en la energía
        self.energy_today_kwh += 0.001
        self.energy_total_kwh += 0.001

        measurement = InverterMeasurement(
            timestamp=datetime.now(timezone.utc),
            power_w=round(random.uniform(5000, 5400), 1),
            energy_today_kwh=round(self.energy_today_kwh, 3),
            energy_total_kwh=round(self.energy_total_kwh, 3),
            pv_voltage_v=round(random.uniform(370, 390), 1),
            pv_current_a=round(random.uniform(7.5, 8.5), 1),
            grid_voltage_v=round(random.uniform(118, 122), 1),
            grid_frequency_hz=round(random.uniform(59.9, 60.1), 1),
            temperature_inverter_c=round(random.uniform(40, 45), 1),
            temperature_panel_c=round(random.uniform(35, 40), 1),
            status="running"
        )
        return measurement

    def run(self):
        print("Iniciando simulador de inversor hacia InfluxDB 3.0...")
        print("Presiona Ctrl+C para detener.")
        while True:
            start_time = time.time()
            try:
                measurement = self.simulate_reading()
                self.repository.write_measurement(measurement)
                print(f"[{measurement.timestamp.strftime('%H:%M:%S')}] Dato enviado -> Potencia: {measurement.power_w} W, Temperatura Inversor: {measurement.temperature_inverter_c} C")
            except Exception as e:
                print(f"Error escribiendo en InfluxDB: {e}")
            
            # Calculamos el tiempo de ejecución para dormir solo lo necesario para que el ciclo sea de 1 segundo exacto
            elapsed = time.time() - start_time
            sleep_time = max(0.0, 1.0 - elapsed)
            time.sleep(sleep_time)
