import json
import requests


MOAT_SERVICE_URL = 'https://bridges.torproject.org/moat'
MOAT_SERVICE_SETTINGS_URL = f"{MOAT_SERVICE_URL}/circumvention/settings"


def get_settings():
    session = requests.Session()
    request = session.get(MOAT_SERVICE_SETTINGS_URL)
    return json.loads(request.content)
