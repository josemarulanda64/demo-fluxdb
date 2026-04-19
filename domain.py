from pydantic import BaseModel, Field
from datetime import datetime
from typing import Optional

class InverterMeasurement(BaseModel):
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    power_w: float
    energy_today_kwh: float
    energy_total_kwh: float
    pv_voltage_v: float
    pv_current_a: float
    grid_voltage_v: float
    grid_frequency_hz: float
    temperature_inverter_c: float
    temperature_panel_c: float
    status: str
