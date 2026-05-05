from typing import Optional

# -----------------------------
# NEW SIMPLE RATE CARD
# -----------------------------
RATE_CARD: dict[str, dict[str, int]] = {
    "AIRPORT": {
        "SUV": 50000,
        "SEDAN": 30000,
        "VAN": 80000,
        "BUS": 120000,
    },
    "KIGALI": {
        "SUV": 150000,
        "SEDAN": 100000,
        "VAN": 200000,
        "BUS": 300000,
    },
    "RUBAVU": {
        "SUV": 180000,
        "SEDAN": 120000,
        "VAN": 250000,
        "BUS": 350000,
    },
    "MUSANZE": {
        "SUV": 170000,
        "SEDAN": 110000,
        "VAN": 240000,
        "BUS": 330000,
    },
}

VALID_DESTINATIONS = list(RATE_CARD.keys())

VALID_VEHICLE_TYPES = ["SUV", "SEDAN", "VAN", "BUS"]


def get_trip_price(destination: str, vehicle_type: str) -> Optional[int]:
    dest = destination.strip().upper()

    dest_prices = RATE_CARD.get(dest)
    if not dest_prices:
        return None

    return dest_prices.get(vehicle_type.upper())


def calculate_total_price(destination: str, vehicle_type: str, pick_date, return_date):
    per_trip = get_trip_price(destination, vehicle_type)

    if per_trip is None:
        return None

    days = (return_date - pick_date).days
    if days < 1:
        days = 1

    return per_trip * days