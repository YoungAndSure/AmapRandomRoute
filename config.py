import os

API_KEY = os.getenv("AMAP_API_KEY")

AMAP_DRIVING_API = "https://restapi.amap.com/v3/direction/driving"

ORIGIN = "116.435599,39.986130"
DESTINATION = "116.333669,40.009584"

MAX_ITERATIONS = 100

OUTPUT_DIR = "output"
ROUTES_DIR = "routes"
