"""Nachgebildetes bullistics zum Ausprobieren des Standprogramms an einem Server.

    python stand/test/mock_bullistics.py [port]        ->  http://localhost:8377/stand/index.html

Liefert stand/ unter /stand/ aus, mit einer strengen Content-Security-Policy, und bildet die drei benutzten
Aufrufe nach:
POST /api/auth/refresh, GET /api/weapon/page, GET /api/caliber/{id}.
Zum Steuern in Tests: /__mock/set?signed_in=0|1, /__mock/expire (Schluessel ungueltig machen),
/__mock/rename?name=..., /__mock/log, /__mock/quit.
"""
import json
import os
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 8377
TYPES = {'.html': 'text/html; charset=utf-8', '.css': 'text/css; charset=utf-8', '.js': 'text/javascript; charset=utf-8',
         '.svg': 'image/svg+xml', '.woff2': 'font/woff2', '.csv': 'text/csv; charset=utf-8', '.md': 'text/markdown; charset=utf-8'}
CSP = ("default-src 'self'; script-src 'self'; "
       "style-src 'self' 'unsafe-inline'; img-src 'self' data: blob:; font-src 'self'; connect-src 'self'; "
       "media-src 'self' blob:; worker-src 'self' blob:; manifest-src 'self'; object-src 'none'; base-uri 'self'; "
       "form-action 'self'; frame-ancestors 'self'")

state = {'signed_in': True, 'token': 1, 'log': []}
WEAPONS = [
    {'id': '11111111-1111-4111-8111-111111111111', 'name': 'T3x Varmint', 'manufacturer': 'Tikka', 'type': 'RIFLE', 'barrelLength': 0.6,
     'twistM': 0.279, 'ownedByCurrentUser': True, 'isPublic': False, 'caliberId': 'c0000308-0000-4000-8000-000000000000', 'caliberName': '.308 Win.'},
    {'id': '22222222-2222-4222-8222-222222222222', 'name': 'Blaser R8', 'manufacturer': 'Blaser', 'type': 'RIFLE', 'barrelLength': 0.58,
     'twistM': 0.203, 'ownedByCurrentUser': True, 'isPublic': False, 'caliberId': 'c0000065-0000-4000-8000-000000000000', 'caliberName': '6,5 Creedmoor'},
    {'id': '33333333-3333-4333-8333-333333333333', 'name': 'Fremde Waffe', 'manufacturer': 'Anderer', 'type': 'RIFLE', 'barrelLength': 0.51,
     'twistM': 0.254, 'ownedByCurrentUser': False, 'isPublic': True, 'caliberId': 'c0000308-0000-4000-8000-000000000000', 'caliberName': '.308 Win.'},
]
CALIBERS = {
    'c0000308-0000-4000-8000-000000000000': {'cipname': '.308 Win.', 'bulletDiameterM': 0.00785, 'powderChamberDiameterM': 0.01196, 'maxPressureBar': 4150},
    'c0000065-0000-4000-8000-000000000000': {'cipname': '6,5 Creedmoor', 'bulletDiameterM': 0.00672, 'powderChamberDiameterM': 0.01195, 'maxPressureBar': 4350},
}


class Handler(BaseHTTPRequestHandler):
    protocol_version = 'HTTP/1.1'

    def log_message(self, *args):
        pass

    def send(self, status, body=b'', ctype='application/json', extra=None):
        if isinstance(body, (dict, list)):
            body = json.dumps(body).encode('utf-8')
        self.send_response(status)
        self.send_header('Content-Type', ctype)
        self.send_header('Content-Length', str(len(body)))
        self.send_header('X-Content-Type-Options', 'nosniff')
        self.send_header('Content-Security-Policy', CSP)
        for k, v in (extra or {}).items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(body)

    def authorised(self):
        return state['signed_in'] and self.headers.get('Authorization') == 'Bearer tok-%d' % state['token']

    def handle_any(self, method):
        url = urlparse(self.path)
        path, query = url.path, parse_qs(url.query)
        if path.startswith('/api/'):
            state['log'].append({'method': method, 'path': path, 'auth': self.headers.get('Authorization'), 'origin': self.headers.get('Origin')})
        if length := int(self.headers.get('Content-Length') or 0):
            self.rfile.read(length)

        if path == '/api/auth/refresh' and method == 'POST':
            origin = self.headers.get('Origin')
            if origin and origin != 'http://localhost:%d' % PORT:
                return self.send(403, {'message': 'Foreign origin'})
            if not state['signed_in']:
                return self.send(401, {'message': 'No session'})
            state['token'] += 1
            return self.send(200, {'token': 'tok-%d' % state['token'], 'expiresIn': 900})
        if path == '/api/weapon/page' and method == 'GET':
            if not self.authorised():
                return self.send(401, {'message': 'Unauthorized'})
            return self.send(200, {'content': WEAPONS, 'totalElements': len(WEAPONS), 'number': 0, 'size': 200})
        if path.startswith('/api/caliber/') and method == 'GET':
            if not self.authorised():
                return self.send(401, {'message': 'Unauthorized'})
            cal = CALIBERS.get(path.rsplit('/', 1)[1])
            return self.send(200, cal) if cal else self.send(404, {'message': 'Not found'})
        if path.startswith('/api/'):
            return self.send(404, {'message': 'Not found'})

        if path == '/__mock/set':
            state['signed_in'] = query.get('signed_in', ['1'])[0] == '1'
            return self.send(200, {'signed_in': state['signed_in']})
        if path == '/__mock/expire':
            state['token'] += 100
            return self.send(200, {})
        if path == '/__mock/rename':
            WEAPONS[0]['name'] = query['name'][0]
            return self.send(200, {})
        if path == '/__mock/log':
            log, state['log'] = state['log'], []
            return self.send(200, log)
        if path == '/__mock/quit':
            self.send(200, {})
            threading.Thread(target=self.server.shutdown).start()
            return None

        if path == '/favicon.ico':              # der Browser fragt von selbst danach; bullistics hat eines
            return self.send(204)
        # Dateien des Standprogramms; ohne Hash im Namen, bei bullistics einen Tag haltbar
        if path.startswith('/stand/') and method == 'GET':
            name = os.path.normpath(os.path.join(ROOT, path[len('/stand/'):]))
            if name.startswith(ROOT + os.sep) and os.path.isfile(name):
                with open(name, 'rb') as fh:
                    body = fh.read()
                return self.send(200, body, TYPES.get(os.path.splitext(name)[1], 'application/octet-stream'), {'Cache-Control': 'public, max-age=86400'})
        return self.send(404, b'nicht gefunden', 'text/plain; charset=utf-8')

    def do_GET(self):
        self.handle_any('GET')

    def do_POST(self):
        self.handle_any('POST')


if __name__ == '__main__':
    print('http://localhost:%d/stand/index.html' % PORT, flush=True)
    ThreadingHTTPServer(('127.0.0.1', PORT), Handler).serve_forever()
