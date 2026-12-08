import os
import platform
import subprocess
import math
import matplotlib.pyplot as plt
from aircraft import Aircraft, LoadAircraft
from flight import Flight, LoadFlights, TimeToMinutes, FlightDurationMinutes
from datetime import datetime, timedelta
from fpdf import FPDF

def LoadCosts(filename="costs.txt"):
    costs = {"TICKET": 0.0, "SALARY": 0.0, "FUELPERMINUTE": 0.0}
    try:
        with open(filename, "r") as f:
            lines = [line.strip() for line in f if line.strip()]
            if len(lines) >= 2:
                headers = lines[0].split()
                values = lines[1].split()
                for h, v in zip(headers, values):
                    key = h.strip().upper()
                    if key in costs:
                        costs[key] = float(v)
    except FileNotFoundError:
        print(f"No se encontró '{filename}', usando valores por defecto 0.0.")
    return costs

class Airline:
    def __init__(self, name, fleet, operations, airports=None):
        self.name = name
        self.fleet = fleet
        self.operations = operations
        self.airports = airports if airports is not None else []

    def ejecutar_algoritmo_a(self):
        for vuelo in self.operations:
            vuelo.assigned_aircraft = None

        asignados = 0
        no_asignados = 0

        for vuelo in self.operations:
            vuelo_asignado = False
            for avion in self.fleet:
                avion_ya_usado = any(v.assigned_aircraft == avion.callsign for v in self.operations)

                if not avion_ya_usado:
                    capacidad_ok = avion.capacity >= vuelo.passengers
                    ubicacion_ok = avion.location and avion.location.strip().upper() == vuelo.departure_airport.strip().upper()

                    if capacidad_ok and ubicacion_ok:
                        vuelo.assigned_aircraft = avion.callsign
                        vuelo_asignado = True
                        asignados += 1
                        break
            if not vuelo_asignado:
                no_asignados += 1

        print(f"Algoritmo A -> Asignados: {asignados}, Sin asignar: {no_asignados}")
        return asignados

    def ejecutar_algoritmo_b(self):
        for vuelo in self.operations:
            vuelo.assigned_aircraft_b = None

        aviones_vuelos = {avion.callsign: [] for avion in self.fleet}
        asignados_exito = 0
        vuelos_ordenados = sorted(self.operations, key=lambda v: v.departure_time)

        for vuelo in vuelos_ordenados:
            avion_asignado = None
            for avion in self.fleet:
                vuelos_actuales = aviones_vuelos[avion.callsign]

                if len(vuelos_actuales) >= 2 or avion.capacity < vuelo.passengers:
                    continue

                if len(vuelos_actuales) == 0:
                    if avion.location.strip().upper() == vuelo.departure_airport.strip().upper():
                        avion_asignado = avion
                        break
                elif len(vuelos_actuales) == 1:
                    primer_vuelo = vuelos_actuales[0]
                    llega_bien = primer_vuelo.arrival_airport.strip().upper() == vuelo.departure_airport.strip().upper()
                    h1_llegada = datetime.strptime(primer_vuelo.arrival_time, "%H:%M")
                    h2_salida = datetime.strptime(vuelo.departure_time, "%H:%M")

                    if llega_bien and (h2_salida - h1_llegada >= timedelta(hours=2)):
                        avion_asignado = avion
                        break

            if avion_asignado:
                vuelo.assigned_aircraft_b = avion_asignado.callsign
                aviones_vuelos[avion_asignado.callsign].append(vuelo)
                asignados_exito += 1

        print(f"Algoritmo B -> Asignados: {asignados_exito}")
        return asignados_exito

    def ejecutar_algoritmo_c(self):
        for vuelo in self.operations:
            vuelo.assigned_aircraft_c = None
            vuelo.delay_minutes = 0

        aviones_vuelos = {avion.callsign: [] for avion in self.fleet}
        vuelos_ordenados = sorted(self.operations, key=lambda v: TimeToMinutes(v.departure_time))

        asignados = 0
        no_asignados = 0

        for vuelo in vuelos_ordenados:
            mejor_avion = None
            mejor_retraso = None

            for avion in self.fleet:
                if not avion.location or avion.capacity < vuelo.passengers:
                    continue

                vuelos_actuales = aviones_vuelos[avion.callsign]
                if len(vuelos_actuales) >= 2:
                    continue

                if len(vuelos_actuales) == 0:
                    if avion.location.strip().upper() == vuelo.departure_airport:
                        retraso = 0
                        if mejor_retraso is None or retraso < mejor_retraso:
                            mejor_retraso = retraso
                            mejor_avion = avion
                elif len(vuelos_actuales) == 1:
                    prev = vuelos_actuales[0]
                    if prev.arrival_airport == vuelo.departure_airport:
                        arr_prev = TimeToMinutes(prev.arrival_time)
                        dep_orig = TimeToMinutes(vuelo.departure_time)
                        min_dep = arr_prev + 120  # 2 horas mínimas de turnaround
                        retraso = max(0, min_dep - dep_orig)

                        if mejor_retraso is None or retraso < mejor_retraso:
                            mejor_retraso = retraso
                            mejor_avion = avion

            if mejor_avion is not None:
                vuelo.assigned_aircraft_c = mejor_avion.callsign
                vuelo.delay_minutes = mejor_retraso
                aviones_vuelos[mejor_avion.callsign].append(vuelo)
                asignados += 1
            else:
                no_asignados += 1

        return asignados, no_asignados

    def calcular_beneficios(self, algoritmo, costs_file="costs.txt"):
        costs = LoadCosts(costs_file)
        ticket = costs["TICKET"]
        salary = costs["SALARY"]
        fuel_per_min = costs["FUELPERMINUTE"]
        taxes_map = {a.icao.strip().upper(): a.tax for a in self.airports}

        ingresos = 0.0
        coste_combustible = 0.0
        coste_salarios = 0.0
        coste_tasas = 0.0
        vuelos_asignados_count = 0

        for v in self.operations:
            if algoritmo == "A":
                asignado = v.assigned_aircraft is not None
                usar_retraso = False
            elif algoritmo == "B":
                asignado = v.assigned_aircraft_b is not None
                usar_retraso = False
            elif algoritmo == "C":
                asignado = v.assigned_aircraft_c is not None
                usar_retraso = True
            else:
                raise ValueError(f"Algoritmo desconocido: {algoritmo}")

            if asignado:
                vuelos_asignados_count += 1
                ingresos += v.passengers * ticket
                dur_min = FlightDurationMinutes(v, use_delayed_departure=usar_retraso)
                coste_combustible += dur_min * fuel_per_min
                coste_salarios += salary
                coste_tasas += taxes_map.get(v.departure_airport, 0.0) + taxes_map.get(v.arrival_airport, 0.0)

        costes_totales = coste_combustible + coste_salarios + coste_tasas
        beneficio = ingresos - costes_totales

        return {
            "algoritmo": algoritmo,
            "vuelos_asignados": vuelos_asignados_count,
            "ingresos": ingresos,
            "combustible": coste_combustible,
            "salarios": coste_salarios,
            "tasas": coste_tasas,
            "costes_totales": costes_totales,
            "beneficio": beneficio,
        }

    def guardar_posiciones_fin_dia(self, filename, algoritmo='A'):
        f = open(filename, 'w')
        f.write("CALLSIGN INITIAL-LOCATION\n")

        for avion in self.fleet:
            vuelos_asignados = [v for v in self.operations if
                                (algoritmo == 'A' and v.assigned_aircraft == avion.callsign) or (
                                            algoritmo == 'B' and v.assigned_aircraft_b == avion.callsign)]

            if vuelos_asignados:
                vuelos_asignados.sort(key=lambda v: v.arrival_time)
                ubicacion_final = vuelos_asignados[-1].arrival_airport
            else:
                ubicacion_final = avion.location if avion.location else "UNKNOWN"

            f.write(f"{avion.callsign} {ubicacion_final}\n")
        f.close()
        print(f"Archivo guardado: {filename}")


def PlotFlights(airline):
    hourly_counts = [0] * 24
    for fl in airline.operations:
        dep_min = TimeToMinutes(fl.departure_time)
        arr_min = TimeToMinutes(fl.arrival_time)
        for hour in range(24):
            if dep_min < (hour + 1) * 60 and arr_min > hour * 60:
                hourly_counts[hour] += 1

    plt.bar([f"{h}:00" for h in range(24)], hourly_counts, color='skyblue')
    plt.xlabel('Hours Of The Day')
    plt.ylabel('Number Of Flights On Air')
    plt.title('Flights On Air Per Hour')
    plt.xticks(rotation=45)
    plt.tight_layout()
    plt.show()

def generar_pdf_plan_avion(airline, callsign, algoritmo="C", output_path=None):

    callsign = str(callsign).strip().upper()
    algoritmo = str(algoritmo).strip().upper()

    avion = next((a for a in airline.fleet if a.callsign.strip().upper() == callsign), None)
    if avion is None:
        raise ValueError(f"No se encontró el avión con matrícula '{callsign}'.")

    def _asignado_a_avion(v):
        if algoritmo == "A":
            return v.assigned_aircraft and v.assigned_aircraft.strip().upper() == callsign
        if algoritmo == "B":
            return v.assigned_aircraft_b and v.assigned_aircraft_b.strip().upper() == callsign
        if algoritmo == "C":
            return v.assigned_aircraft_c and v.assigned_aircraft_c.strip().upper() == callsign
        raise ValueError(f"Algoritmo no válido: {algoritmo}")

    def _salida_efectiva_str(v, algoritmo):
        if algoritmo != "C":
            return v.departure_time
        # Si ya existe effective_departure_time y no es None, úsalo; si no, calcúlalo desde departure_time + delay_minutes
        ef_attr = getattr(v, "effective_departure_time", None)
        if ef_attr:
            return ef_attr
        retraso = getattr(v, "delay_minutes", 0) or 0
        total_min = (TimeToMinutes(v.departure_time) + retraso) % (24 * 60)
        horas = total_min // 60
        minutos = total_min % 60
        return f"{horas:02d}:{minutos:02d}"

    vuelos_avion = [v for v in airline.operations if _asignado_a_avion(v)]
    vuelos_avion.sort(key=lambda v: TimeToMinutes(_salida_efectiva_str(v, algoritmo)))

    if output_path is None:
        output_path = f"plan_diario_{callsign}_alg_{algoritmo}.pdf"

    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("Helvetica", "B", 16)
    pdf.cell(0, 10, f"Plan Diario de Operaciones - {airline.name}", ln=True)

    pdf.set_font("Helvetica", "", 11)
    pdf.cell(0, 7, f"Aeronave: {avion.callsign} | Modelo: {avion.type} | Capacidad: {avion.capacity} pax", ln=True)
    pdf.cell(0, 7, f"Algoritmo: {algoritmo} | Ubicación inicial/actual: {avion.location or 'N/A'}", ln=True)
    pdf.ln(5)

    if not vuelos_avion:
        pdf.set_font("Helvetica", "I", 12)
        pdf.multi_cell(0, 8, f"El avión {avion.callsign} no tiene vuelos asignados para este día bajo el Algoritmo {algoritmo}.")
    else:
        pdf.set_font("Helvetica", "B", 12)
        pdf.cell(0, 8, f"Vuelos asignados ({len(vuelos_avion)}):", ln=True)
        pdf.ln(2)

        pdf.set_font("Helvetica", "B", 10)
        pdf.cell(25, 8, "Vuelo", border=1)
        pdf.cell(35, 8, "Ruta", border=1)
        pdf.cell(28, 8, "Salida Prog.", border=1)
        pdf.cell(25, 8, "Retraso", border=1)
        pdf.cell(28, 8, "Salida Efec.", border=1)
        pdf.cell(25, 8, "Llegada", border=1)
        pdf.cell(24, 8, "Pax", border=1, ln=True)

        pdf.set_font("Helvetica", "", 10)
        for v in vuelos_avion:
            retraso = (getattr(v, "delay_minutes", 0) or 0) if algoritmo == "C" else 0
            salida_efec = _salida_efectiva_str(v, algoritmo)
            retraso_txt = f"+{retraso} min" if retraso > 0 else "0 min"

            pdf.cell(25, 8, str(v.id), border=1)
            pdf.cell(35, 8, f"{v.departure_airport} -> {v.arrival_airport}", border=1)
            pdf.cell(28, 8, v.departure_time, border=1)
            pdf.cell(25, 8, retraso_txt, border=1)
            pdf.cell(28, 8, salida_efec, border=1)
            pdf.cell(25, 8, v.arrival_time, border=1)
            pdf.cell(24, 8, str(v.passengers), border=1, ln=True)

    pdf.output(output_path)
    return os.path.abspath(output_path)


def PlotComparisonFlights(airline):
    hourly_sched = [0] * 24
    hourly_a = [0] * 24
    hourly_b = [0] * 24

    for fl in airline.operations:
        dep_min = TimeToMinutes(fl.departure_time)
        arr_min = TimeToMinutes(fl.arrival_time)
        for hour in range(24):
            if dep_min < (hour + 1) * 60 and arr_min > hour * 60:
                hourly_sched[hour] += 1
                if fl.assigned_aircraft:
                    hourly_a[hour] += 1
                if fl.assigned_aircraft_b:
                    hourly_b[hour] += 1

    plt.figure(figsize=(10, 5))
    plt.bar([f"{h}:00" for h in range(24)], hourly_sched, color='lightgray', label='Programados', width=0.8)
    plt.bar([f"{h}:00" for h in range(24)], hourly_a, color='green', label='Algoritmo A', width=0.5)
    plt.bar([f"{h}:00" for h in range(24)], hourly_b, color='orange', label='Algoritmo B', width=0.2)
    plt.xlabel('Hora del día')
    plt.ylabel('Vuelos en el aire')
    plt.title('Comparación de Vuelos')
    plt.xticks(rotation=45)
    plt.legend()
    plt.tight_layout()
    plt.show()


def calcular_heading(lon1, lat1, lon2, lat2):
    lat1_rad = math.radians(lat1)
    lat2_rad = math.radians(lat2)
    dLon_rad = math.radians(lon2 - lon1)

    y = math.sin(dLon_rad) * math.cos(lat2_rad)
    x = math.cos(lat1_rad) * math.sin(lat2_rad) - math.sin(lat1_rad) * math.cos(lat2_rad) * math.cos(dLon_rad)
    bearing_rad = math.atan2(y, x)
    bearing_deg = math.degrees(bearing_rad)
    return (bearing_deg + 360) % 360


def PlotAircraftRoute(airline, callsign):
    callsign = callsign.strip().upper()

    vuelos_a = []
    vuelos_b = []
    vuelos_c = []

    for v in airline.operations:
        asig_a = str(v.assigned_aircraft).strip().upper() if v.assigned_aircraft else ""
        asig_b = str(v.assigned_aircraft_b).strip().upper() if v.assigned_aircraft_b else ""
        asig_c = str(v.assigned_aircraft_c).strip().upper() if getattr(v, "assigned_aircraft_c", None) else ""

        if asig_a == callsign:
            vuelos_a.append(v)
        if asig_b == callsign:
            vuelos_b.append(v)
        if asig_c == callsign:
            vuelos_c.append(v)

    if not vuelos_a and not vuelos_b and not vuelos_c:
        print(f"⚠️ ATENCIÓN: El avión '{callsign}' no tiene ningún vuelo asignado en ningún algoritmo.")
        return

    airport_coords = {a.icao.strip().upper(): (a.longitude, a.latitude) for a in airline.airports}

    aeropuertos_usados = set()
    for v in vuelos_a + vuelos_b + vuelos_c:
        aeropuertos_usados.add(v.departure_airport.strip().upper())
        aeropuertos_usados.add(v.arrival_airport.strip().upper())

    valid_coords = [airport_coords[icao] for icao in aeropuertos_usados if icao in airport_coords]
    if not valid_coords:
        print("⚠️ Error: No se encontraron coordenadas válidas para los aeropuertos.")
        return

    center_lon = sum(c[0] for c in valid_coords) / len(valid_coords)
    center_lat = sum(c[1] for c in valid_coords) / len(valid_coords)

    kml_content = f"""<?xml version="1.0" encoding="UTF-8"?>
<kml xmlns="http://www.opengis.net/kml/2.2">
  <Document>
    <name>Ruta del Avión: {callsign} (A vs B)</name>
    <open>1</open>

    <LookAt>
      <longitude>{center_lon}</longitude>
      <latitude>{center_lat}</latitude>
      <range>2500000</range>
      <tilt>0</tilt>
      <heading>0</heading>
    </LookAt>

    <!-- Aeropuertos (Punto ROJO) -->
    <Style id="airportStyle">
      <IconStyle>
        <scale>1.2</scale>
        <Icon>
          <href>https://maps.google.com/mapfiles/kml/paddle/red-circle.png</href>
        </Icon>
      </IconStyle>
    </Style>

    <!-- Ruta Algoritmo A (Línea ROJA) -->
    <Style id="routeStyleA">
      <LineStyle>
        <color>ff0000ff</color>
        <width>5</width>
      </LineStyle>
    </Style>

    <!-- Ruta Algoritmo B (Línea AZUL) -->
    <Style id="routeStyleB">
      <LineStyle>
        <color>ffff0000</color>
        <width>5</width>
      </LineStyle>
    </Style>
    
    <!-- Ruta Algoritmo C (Línea VERDE) -->
    <Style id="routeStyleC">
      <LineStyle>
        <color>ff00ff00</color>
        <width>5</width>
      </LineStyle>
    </Style>
"""

    for icao in aeropuertos_usados:
        if icao in airport_coords:
            lon, lat = airport_coords[icao]
            kml_content += f"""
    <Placemark>
      <name>{icao}</name>
      <visibility>1</visibility>
      <styleUrl>#airportStyle</styleUrl>
      <Point>
        <coordinates>{lon},{lat},0</coordinates>
      </Point>
    </Placemark>"""

    for vuelo in vuelos_a:
        dep = vuelo.departure_airport.strip().upper()
        arr = vuelo.arrival_airport.strip().upper()
        if dep in airport_coords and arr in airport_coords:
            lon1, lat1 = airport_coords[dep]
            lon2, lat2 = airport_coords[arr]
            mid_lon, mid_lat = (lon1 + lon2) / 2, (lat1 + lat2) / 2
            heading_deg = calcular_heading(lon1, lat1, lon2, lat2)

            kml_content += f"""
    <Placemark>
      <name>[Algoritmo A] Vuelo {vuelo.id}</name>
      <visibility>1</visibility>
      <styleUrl>#routeStyleA</styleUrl>
      <LineString>
        <tessellate>1</tessellate>
        <coordinates>
          {lon1},{lat1},0 {lon2},{lat2},0
        </coordinates>
      </LineString>
    </Placemark>

    <Placemark>
      <name>[A] V:{vuelo.id}</name>
      <visibility>1</visibility>
      <Style>
        <IconStyle>
          <scale>0.9</scale>
          <heading>{heading_deg}</heading>
          <Icon>
            <href>https://maps.google.com/mapfiles/kml/shapes/arrow.png</href>
          </Icon>
        </IconStyle>
      </Style>
      <Point>
        <coordinates>{mid_lon},{mid_lat},0</coordinates>
      </Point>
    </Placemark>"""

    for vuelo in vuelos_b:
        dep = vuelo.departure_airport.strip().upper()
        arr = vuelo.arrival_airport.strip().upper()
        if dep in airport_coords and arr in airport_coords:
            lon1, lat1 = airport_coords[dep]
            lon2, lat2 = airport_coords[arr]
            mid_lon, mid_lat = (lon1 + lon2) / 2, (lat1 + lat2) / 2
            heading_deg = calcular_heading(lon1, lat1, lon2, lat2)

            kml_content += f"""
    <Placemark>
      <name>[Algoritmo B] Vuelo {vuelo.id}</name>
      <visibility>1</visibility>
      <styleUrl>#routeStyleB</styleUrl>
      <LineString>
        <tessellate>1</tessellate>
        <coordinates>
          {lon1},{lat1},0 {lon2},{lat2},0
        </coordinates>
      </LineString>
    </Placemark>

    <Placemark>
      <name>[B] V:{vuelo.id}</name>
      <visibility>1</visibility>
      <Style>
        <IconStyle>
          <scale>0.9</scale>
          <heading>{heading_deg}</heading>
          <Icon>
            <href>https://maps.google.com/mapfiles/kml/shapes/arrow.png</href>
          </Icon>
        </IconStyle>
      </Style>
      <Point>
        <coordinates>{mid_lon},{mid_lat},0</coordinates>
      </Point>
    </Placemark>"""

    for vuelo in vuelos_c:
        dep = vuelo.departure_airport.strip().upper()
        arr = vuelo.arrival_airport.strip().upper()
        if dep in airport_coords and arr in airport_coords:
            lon1, lat1 = airport_coords[dep]
            lon2, lat2 = airport_coords[arr]
            mid_lon, mid_lat = (lon1 + lon2) / 2, (lat1 + lat2) / 2
            heading_deg = calcular_heading(lon1, lat1, lon2, lat2)

            kml_content += f"""
        <Placemark>
          <name>[Algoritmo C] Vuelo {vuelo.id}</name>
          <visibility>1</visibility>
          <styleUrl>#routeStyleC</styleUrl>
          <LineString>
            <tessellate>1</tessellate>
            <coordinates>
              {lon1},{lat1},0 {lon2},{lat2},0
            </coordinates>
          </LineString>
        </Placemark>

        <Placemark>
          <name>[C] V:{vuelo.id}</name>
          <visibility>1</visibility>
          <Style>
            <IconStyle>
              <scale>0.9</scale>
              <heading>{heading_deg}</heading>
              <Icon>
                <href>https://maps.google.com/mapfiles/kml/shapes/arrow.png</href>
              </Icon>
            </IconStyle>
          </Style>
          <Point>
            <coordinates>{mid_lon},{mid_lat},0</coordinates>
          </Point>
        </Placemark>"""

    kml_content += """
  </Document>
</kml>"""

    filename = f"ruta_{callsign}.kml"
    with open(filename, "w", encoding="utf-8") as f:
        f.write(kml_content)

    ruta_absoluta = os.path.abspath(filename)
    try:
        if platform.system() == "Windows":
            os.startfile(ruta_absoluta)
        elif platform.system() == "Darwin":
            subprocess.call(["open", ruta_absoluta])
        else:
            subprocess.call(["xdg-open", ruta_absoluta])
        print(f"🌍 Google Earth abierto correctamente para {callsign}")
    except Exception as e:
        print(f"Error al abrir Google Earth: {e}")
