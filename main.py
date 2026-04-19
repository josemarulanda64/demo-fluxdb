from repository import InfluxRepository
from simulator import InverterSimulatorService

def main():
    print("Inicializando dependencias de arquitectura en capas...")
    
    # Capa de Repositorio (Infraestructura)
    repository = InfluxRepository()
    
    # Capa de Servicio (Lógica de Aplicación/Dominio)
    simulator_service = InverterSimulatorService(repository)
    
    # Ejecución
    try:
        simulator_service.run()
    except KeyboardInterrupt:
        print("\nSimulador detenido por el usuario.")

if __name__ == "__main__":
    main()
