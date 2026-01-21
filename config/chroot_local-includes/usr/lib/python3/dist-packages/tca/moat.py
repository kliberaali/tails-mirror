import json
import requests
import subprocess


MOAT_SERVICE_URL = 'https://bridges.torproject.org/moat'
MOAT_SERVICE_SETTINGS_URL = f"{MOAT_SERVICE_URL}/circumvention/settings"
MOAT_FRONT = "vuejs.org"
MOAT_REFLECTOR = "https://bespoke-strudel-c243cc.netlify.app"


def meek_credentials():
    # We escape \=; as required by section 3.5 in the PT spec, but we
    # also use percent-encoding for various special characters since
    # these credentials will be used in a URL (where e.g. : is used to
    # separate user and password, so if user contains a : there would
    # otherwise be ambiguity which in our case causes requests to
    # raise an exception).
    def escape(s):
        replacers = {
            '\\': '\\\\',
            '=': '\\=',
            ';': '\\;',
            ':': '%3A',
            '/': '%2F',
        }
        for pattern, replacement in replacers.items():
            s = s.replace(pattern, replacement)
        return s

    s = f"url={escape(MOAT_REFLECTOR)};front={escape(MOAT_FRONT)}"
    if len(s) <= 255:
        return (s, '\0')
    else:
        return (s[0:255], s[255:])


def meek_request(request):
    env = {
        'TOR_PT_MANAGED_TRANSPORT_VER': '1',
        'TOR_PT_STATE_LOCATION': '/tmp/pt_state',
        'TOR_PT_CLIENT_TRANSPORTS': 'meek_lite',
    }
    address = None
    try:
        p = subprocess.Popen(['/usr/bin/obfs4proxy'], env=env, stdout=subprocess.PIPE)
        while True:
            line = p.stdout.readline()
            if not line:
                raise RuntimeError("meek request failed")
            line = line.decode('utf-8').rstrip()
            if line.startswith('CMETHOD '):
                _, pt, proto, _address = line.split()
                if pt == 'meek' or pt == 'meek_lite':
                    assert(proto == 'socks5')
                    address = _address
            elif line == 'CMETHODS DONE':
                assert(address != None)
                return request(address)
    finally:
        p.kill()


def get_settings(region = None):
    def fronted_get_settings(address):
        session = requests.Session()
        post_options = {}
        proxy_user, proxy_password = meek_credentials()
        post_options['proxies'] = {'https': f"socks5h://{proxy_user}:{proxy_password}@{address}"}
        if region:
            post_options['data'] = json.dumps({'country': region})
        request = session.post(MOAT_SERVICE_SETTINGS_URL, **post_options)
        return json.loads(request.content)

    return meek_request(fronted_get_settings)
