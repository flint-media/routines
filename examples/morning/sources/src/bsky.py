import json
import time
import urllib.parse
import urllib.request


def call(endpoint, **params):
    url = 'https://public.api.bsky.app/xrpc/' + endpoint + '?' + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers={'User-Agent': 'flint-sourcing'})
    with urllib.request.urlopen(req, timeout=20) as r:
        response = json.load(r)
    time.sleep(3)
    return response
