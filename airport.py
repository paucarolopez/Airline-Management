class Airport:
    def __init__(self, icao, latitude, longitude, tax=0.0):
        self.icao = icao.strip().upper()
        self.latitude = float(latitude)
        self.longitude = float(longitude)
        self.tax = float(tax)


def PrintAirport(airport):
    print(
        "ICAO:",
        airport.icao,
        "Latitude:",
        airport.latitude,
        "Longitude:",
        airport.longitude,
        "Tax:",
        airport.tax,
    )


def PrintAirports(airports):
    for airport in airports:
        PrintAirport(airport)


def LoadAirports(filename):
    airports = []
    try:
        with open(filename, "r", encoding="utf-8") as f:
            lines = f.readlines()

        for line in lines[1:]:
            parts = line.strip().split()
            if len(parts) >= 3:
                icao = parts[0].strip().upper()
                latitude = float(parts[1])
                longitude = float(parts[2])
                tax = 0.0
                if len(parts) >= 4:
                    try:
                        tax = float(parts[3])
                    except ValueError:
                        tax = 0.0
                airports.append(Airport(icao, latitude, longitude, tax=tax))
    except FileNotFoundError:
        print("El archivo de aeropuertos no se encontró")
    return airports


def SaveAirports(airports, filename):
    with open(filename, "w", encoding="utf-8") as f:
        f.write("ICAO LATITUDE LONGITUDE TAX\n")
        for a in airports:
            f.write(f"{a.icao} {a.latitude} {a.longitude} {a.tax}\n")


if __name__ == "__main__":
    print("--- Probando módulo Airport ---")
    lista_prueba = LoadAirports("Airports.txt")
    print(f"Aeropuertos cargados: {len(lista_prueba)}")
    if lista_prueba:
        PrintAirport(lista_prueba[0])