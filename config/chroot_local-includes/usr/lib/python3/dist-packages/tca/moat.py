import json
import requests


MOAT_SERVICE_URL = 'https://bridges.torproject.org/moat'
MOAT_SERVICE_SETTINGS_URL = f"{MOAT_SERVICE_URL}/circumvention/settings"


def get_settings(region = None):
    session = requests.Session()
    post_options = {}
    if region:
        post_options['data'] = json.dumps({'country': region})
    request = session.post(MOAT_SERVICE_SETTINGS_URL, **post_options)
    return json.loads(request.content)
