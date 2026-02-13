from __future__ import annotations

DOMAIN = "melview"

CONF_AUTH_COOKIE = "auth_cookie"
CONF_UNIT_IDS = "unit_ids"
CONF_SCAN_INTERVAL = "scan_interval"

DEFAULT_SCAN_INTERVAL = 30  # seconds

API_URL = "https://api.melview.net/api/unitcommand.aspx"

# setmode mapping (based on your notes)
# 1 heat, 2 dry, 3 cool, 7 fan, 8 auto
SETMODE_TO_HVAC = {
    1: "heat",
    2: "dry",
    3: "cool",
    7: "fan_only",
    8: "auto",
}

HVAC_TO_SETMODE = {
    "heat": 1,
    "dry": 2,
    "cool": 3,
    "fan_only": 7,
    "auto": 8,
}
