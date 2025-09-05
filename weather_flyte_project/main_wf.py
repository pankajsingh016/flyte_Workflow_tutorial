import os
import typing
import csv
import flytekit as fl
from flytekit import task, workflow

from .utils.tables import create_tables
from .utils.weather_util import fetch_current_weather
from .utils.hourly_weather import insert_hourly_weather
from .utils.daily_weather import aggregated_daily_weather
from .utils.global_weather import aggregated_global_weather
# -----------------------------
# ImageSpec definition
# -----------------------------
image_spec = fl.ImageSpec(
    name="weather-pipeline",
    requirements="requirements.txt",   # ensures reproducibility
    registry="", #os.environ["FLYTE_IMAGE_REGISTRY"],  # e.g. docker.io/<username>
    python_version="3.11"
)

CSV_FILE = os.path.join(os.path.dirname(__file__), "indian_cities.csv")


# -----------------------------
# 1. Setup database
# -----------------------------
@task(container_image=image_spec)
def setup_database() -> str:
    create_tables()
    return "Tables created"


# -----------------------------
# 2. Fetch & store hourly weather
# -----------------------------
@task(container_image=image_spec)
def fetch_weather_from_csv(csv_file: str = CSV_FILE) -> str:
    with open(csv_file, newline='', encoding='utf-8') as f:
        reader = csv.DictReader(f)

        for row in reader:
            city = row['city']
            lat = row['lat']
            lon = row['lon']

            try:
                data = fetch_current_weather(lat, lon)
                temp = data['main']['temp']
                humidity = data['main']['humidity']
                weather_desc = data["weather"][0]["description"]
                country = data["sys"]["country"]
                dt = data["dt"]
                timezone_offset = data["timezone"]

                insert_hourly_weather(
                    city, lat, lon, temp, humidity, weather_desc, country, dt, timezone_offset
                )

            except Exception as e:
                print(f"Error fetching {city}: {e}")
    return "Hourly weather fetched"


# -----------------------------
# 3. Aggregate daily weather
# -----------------------------
@task(container_image=image_spec)
def fetch_daily_weather() -> str:
    aggregated_daily_weather()
    return "Daily weather aggregated"


# -----------------------------
# 4. Aggregate global weather
# -----------------------------
@task(container_image=image_spec)
def fetch_global_weather() -> str:
    aggregated_global_weather()
    return "Global weather aggregated"


# -----------------------------
# Workflow
# -----------------------------
@workflow
def weather_pipeline(csv_file: str = CSV_FILE) -> typing.Tuple[str, str, str, str]:
    db_status = setup_database()
    fetch_status = fetch_weather_from_csv(csv_file=csv_file)
    daily_status = fetch_daily_weather()
    global_status = fetch_global_weather()

    return db_status, fetch_status, daily_status, global_status


if __name__ == "__main__":
    # Run locally (no container build, just python execution)
    print(weather_pipeline())
