class Flight:
    def __init__(
        self,
        id,
        departure_airport,
        arrival_airport,
        departure_time,
        arrival_time,
        passengers,
        assigned_aircraft=None,
        assigned_aircraft_b=None,
        assigned_aircraft_c=None,
        delay_minutes=0,
    ):
        self.id = str(id).strip()
        self.departure_airport = departure_airport.strip().upper()
        self.arrival_airport = arrival_airport.strip().upper()
        self.departure_time = departure_time.strip()
        self.arrival_time = arrival_time.strip()
        self.passengers = int(passengers)
        self.assigned_aircraft = assigned_aircraft
        self.assigned_aircraft_b = assigned_aircraft_b
        self.assigned_aircraft_c = assigned_aircraft_c
        self.delay_minutes = int(delay_minutes)


def HoraSalidaEfectiva(flight):
    """Devuelve la hora de salida con el retraso aplicado en formato 'HH:MM'."""
    dep_min = TimeToMinutes(flight.departure_time) + (getattr(flight, "delay_minutes", 0) or 0)
    return MinutesToTime(dep_min)


def TimeToMinutes(time_str):
    """Convierte una cadena de hora formato 'HH:MM' a minutos totales desde las 00:00."""
    try:
        parts = time_str.strip().split(":")
        return int(parts[0]) * 60 + int(parts[1])
    except (ValueError, IndexError):
        return 0


def MinutesToTime(total_minutes):
    """Convierte minutos desde las 00:00 a formato 'HH:MM'."""
    total_minutes = int(total_minutes) % (24 * 60)
    hours = total_minutes // 60
    minutes = total_minutes % 60
    return f"{hours:02d}:{minutes:02d}"


def FlightDurationMinutes(flight, use_delayed_departure=False):
    """Calcula la duración del vuelo en minutos."""
    if use_delayed_departure:
        retraso = getattr(flight, "delay_minutes", 0) or 0
        dep = TimeToMinutes(flight.departure_time) + retraso
    else:
        dep = TimeToMinutes(flight.departure_time)
    arr = TimeToMinutes(flight.arrival_time)
    if arr < dep:
        arr += 24 * 60
    return max(0, arr - dep)


def PrintFlight(flight):
    print(
        f"Flight ID: {flight.id}, From: {flight.departure_airport} to {flight.arrival_airport}, "
        f"Dep: {flight.departure_time}, Arr: {flight.arrival_time}, Pax: {flight.passengers}"
    )


def LoadFlights(filename):
    flights = []
    try:
        with open(filename, "r", encoding="utf-8") as f:
            lines = f.readlines()

        for line in lines[1:]:
            parts = line.strip().split()
            if len(parts) >= 6:
                flight_id = parts[0]
                departure_time = parts[1]
                arrival_time = parts[2]
                departure_airport = parts[3]
                arrival_airport = parts[4]
                passengers = parts[5]

                flight_obj = Flight(
                    flight_id,
                    departure_airport,
                    arrival_airport,
                    departure_time,
                    arrival_time,
                    passengers,
                )
                flights.append(flight_obj)
    except FileNotFoundError:
        print(f"No se encontró el archivo {filename}")
    return flights


if __name__ == "__main__":
    print("--- Probando módulo Flight ---")
    vuelos_prueba = LoadFlights("Operations.txt")
    print(f"Vuelos cargados: {len(vuelos_prueba)}")
    if vuelos_prueba:
        PrintFlight(vuelos_prueba[0])