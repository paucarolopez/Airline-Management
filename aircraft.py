class Aircraft:
    def __init__(self, callsign, aircraft_type, capacity, location=None):
        self.callsign = callsign
        self.type = aircraft_type
        self.capacity = int(capacity)
        self.location = location


def PrintAircraft(aircraft):
    print(
        "Callsign:",
        aircraft.callsign,
        "Type:",
        aircraft.type,
        "Capacity:",
        aircraft.capacity,
        "Ubicación:",
        aircraft.location,
    )


def LoadAircraft(filename):
    aircraft = []
    try:
        with open(filename, "r", encoding="utf-8") as f:
            lines = f.readlines()

        for line in lines[1:]:
            parts = line.strip().split()
            if len(parts) >= 3:
                callsign = parts[0]
                aircraft_type = parts[1]
                capacity = parts[2]
                avion = Aircraft(callsign, aircraft_type, capacity, location=None)
                aircraft.append(avion)
    except FileNotFoundError:
        print(f"No se encontró el archivo {filename}")
    return aircraft


def LoadInitialPositions(filename, fleet):
    try:
        with open(filename, "r", encoding="utf-8") as f:
            lines = f.readlines()

        for line in lines[1:]:
            parts = line.strip().split()
            if len(parts) >= 2:
                callsign = parts[0].strip().upper()
                airport = parts[1].strip().upper()
                for avion in fleet:
                    if avion.callsign.strip().upper() == callsign:
                        avion.location = airport
    except FileNotFoundError:
        print(f"No se encontró el archivo de posiciones {filename}")


if __name__ == "__main__":
    print("--- Probando módulo Aircraft ---")
    flota_prueba = LoadAircraft("Aircrafts.txt")
    LoadInitialPositions("AircraftInitialPositions_A.txt", flota_prueba)
    print(f"Aviones cargados: {len(flota_prueba)}")
    for av in flota_prueba:
        PrintAircraft(av)