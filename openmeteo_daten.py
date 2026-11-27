"""
Täglicher Abruf der ECMWF-IFS-Ensemblevorhersage (51 Member) von Open-Meteo
für drei Standorte. Speichert eine CSV pro Tag in daten/.

Läuft automatisch per GitHub Actions (.github/workflows/abruf.yml)

Daten: CC BY 4.0, "Weather data by Open-Meteo.com"
"""
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
import requests

STANDORTE = {
    "husum": (54.48, 9.05),        # viel Wind
    "lindenberg": (52.21, 14.12),  # Wind + Solar, DWD-Observatorium
    "freiburg": (47.99, 7.85),     # viel Sonne
}

VARIABLEN = [
    "wind_speed_100m",      # m/s
    "shortwave_radiation",  # GHI, W/m², Mittel der vorigen Stunde
    "temperature_2m",       # °C
    "wind_direction_100m",  # °
    "wind_speed_10m",       # m/s
    "direct_radiation",     # W/m², Mittel der vorigen Stunde
    "diffuse_radiation",    # W/m², Mittel der vorigen Stunde
    "cloud_cover",          # %
]

params = {
    "latitude": ",".join(str(lat) for lat, lon in STANDORTE.values()),
    "longitude": ",".join(str(lon) for lat, lon in STANDORTE.values()),
    "hourly": ",".join(VARIABLEN),
    "models": "ecmwf_ifs025",
    "forecast_days": 3,
    "wind_speed_unit": "ms",
    "timezone": "UTC",
}

r = requests.get("https://ensemble-api.open-meteo.com/v1/ensemble", params=params, timeout=120)
r.raise_for_status()
antworten = r.json()  # Liste, ein Eintrag pro Standort (gleiche Reihenfolge)

# In ein langes Format bringen: eine Zeile pro Standort, Zeit und Member,
# eine Spalte pro Variable. Member 0 = Kontrolllauf, 1..50 = gestörte Member.
zeilen = []
for name, antwort in zip(STANDORTE, antworten):
    h = antwort["hourly"]
    for member in range(51):
        suffix = "" if member == 0 else f"_member{member:02d}"
        teil = pd.DataFrame({"time": h["time"]})
        teil["standort"] = name
        teil["member"] = member
        for v in VARIABLEN:
            teil[v] = h[v + suffix]
        zeilen.append(teil)

df = pd.concat(zeilen, ignore_index=True)
abruf = datetime.now(timezone.utc)
df.insert(0, "abruf_utc", abruf.strftime("%Y-%m-%dT%H:%M"))

Path("daten").mkdir(exist_ok=True)
datei = Path("daten") / f"ensemble_{abruf:%Y-%m-%d}.csv.gz"
df.to_csv(datei, index=False)
print(f"Gespeichert: {datei} ({len(df)} Zeilen)")
