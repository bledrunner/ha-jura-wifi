"""Constants for JURA WiFi (read-only)."""

from datetime import timedelta

DOMAIN = "jura_wifi"

CONF_CONN_ID = "conn_id"
CONF_AUTH_HASH = "auth_hash"
CONF_MACHINE_TYPE = "machine_type"

DEFAULT_NAME = "JURA"
DEFAULT_MACHINE_TYPE = "EF545"

# The WiFi dongle accepts only one session at a time and the J.O.E. app
# should win. So poll rarely and silently sit out failures until the next run.
UPDATE_INTERVAL = timedelta(minutes=20)
# Keep showing the last values this long when polls fail.
MAX_STALE = timedelta(hours=6)
# Momentary status (coffee ready, messages ...) counts as current this long.
MAX_STATUS_AGE = timedelta(minutes=45)
# Delay of the first poll after start/setup (seconds).
FIRST_REFRESH_DELAY = 120

CONNECT_TIMEOUT = 5.0
HANDSHAKE_TIMEOUT = 10.0
READ_TIMEOUT = 8.0
PAIR_TIMEOUT = 60.0

# Product keys reported by jura-connect that have a translated entity name.
KNOWN_PRODUCTS = (
    "espresso",
    "coffee",
    "cappuccino",
    "milkcoffee",
    "espresso_macchiato",
    "latte_macchiato",
    "milk_foam",
    "milk",
    "pot",
    "hotwater_portion",
    "powderproduct",
    "2_espressi",
    "2_coffee",
    "cafe_barista",
    "barista_lungo",
    "cortado",
    "hotwater_portion_green_tea",
    "flat_white",
    "espresso_doppio",
    "2_cafe_barista",
    "2_barista_lungo",
)
