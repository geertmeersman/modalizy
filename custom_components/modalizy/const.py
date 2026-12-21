"""Constants used by Modalizy."""

from datetime import timedelta
import json
from pathlib import Path
from typing import Final

from homeassistant.const import Platform

PLATFORMS: Final = [Platform.BINARY_SENSOR, Platform.SENSOR]

CARD_FILENAME = "modalizy-card.js"
CARD_URL = "/modalizy/modalizy-card.js"
CARD_ICON_FILENAME = "modalizy-icon.png"
CARD_ICON_URL = "/modalizy/modalizy-icon.png"
CARD_REGISTERED = "card_registered"

ATTRIBUTION: Final = "Data provided by Modalizy"

AES_KEY: Final = b"giJzFfTJavpvaGdV6pNyNm2aGNGGYqQ="

BASE_URL: Final = "https://srv.octaplus.be/mhc"
CONNECT_URL: Final = f"{BASE_URL}/connect"

COORDINATOR_UPDATE_INTERVAL = timedelta(minutes=30)
REQUEST_TIMEOUT = 20

manifestfile = Path(__file__).parent / "manifest.json"
with open(manifestfile) as json_file:
    manifest_data = json.load(json_file)

DOMAIN = manifest_data.get("domain")
NAME = manifest_data.get("name")
VERSION = manifest_data.get("version")
ISSUEURL = manifest_data.get("issue_tracker")
