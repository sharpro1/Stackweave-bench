import io
import json
import os
import re
import subprocess
from http.server import BaseHTTPRequestHandler, HTTPServer

from PIL import ImageGrab


WIDTH, HEIGHT = 1280, 800
BIND = os.environ.get('CUA_BIND', '127.0.0.1')
PORT = int(os.environ.get('AGENT_PORT', '8004'))
BUTTONS = {'left': '1', 'middle': '2', 'right': '3'}
KEYS = {'enter': 'Return', 'return': 'Return', 'tab': 'Tab', 'backspace': 'BackSpace',
        'escape': 'Escape', 'esc': 'Escape', 'space': 'space', 'delete': 'Delete',
        'up': 'Up', 'down': 'Down', 'left': 'Left', 'right': 'Right', 'home': 'Home',
        'end': 'End', 'pageup': 'Page_Up', 'pagedown': 'Page_Down', 'ctrl': 'ctrl',
        'control': 'ctrl', 'alt': 'alt', 'shift': 'shift', 'super': 'super',
        'meta': 'super'}


def coordinate(value, limit):
    if type(value) is not int or not 0 <= value < limit:
        raise ValueError('invalid coordinate')
    return str(value)


def keysym(value):
    if not isinstance(value, str):
        raise ValueError('invalid key')
    key = value.lower()
    if key in KEYS:
        return KEYS[key]
    if re.fullmatch(r'[a-z0-9]', key) or re.fullmatch(r'f(?:[1-9]|1[0-2])', key):
        return key.upper() if key.startswith('f') else key
    raise ValueError('unsupported key')


def run(*args):
    subprocess.run(['xdotool', *args], check=True, timeout=20, capture_output=True)


class Handler(BaseHTTPRequestHandler):
    def reply(self, status, body, content_type):
        self.send_response(status)
        self.send_header('Content-Type', content_type)
        self.send_header('Content-Length', str(len(body)))
        self.send_header('Cache-Control', 'no-store')
        self.end_headers()
        self.wfile.write(body)

    def json_reply(self, status, value):
        self.reply(status, json.dumps(value).encode(), 'application/json')

    def do_GET(self):
        if self.path == '/v1/info':
            return self.json_reply(200, {'width': WIDTH, 'height': HEIGHT, 'format': 'png'})
        if self.path == '/v1/screenshot':
            try:
                image = io.BytesIO()
                ImageGrab.grab().save(image, format='PNG')
                return self.reply(200, image.getvalue(), 'image/png')
            except Exception:
                return self.json_reply(500, {'error': 'screenshot failed'})
        self.json_reply(404, {'error': 'unknown endpoint'})

    def do_POST(self):
        try:
            if self.headers.get_content_type() != 'application/json':
                raise ValueError('Content-Type must be application/json')
            length = int(self.headers.get('Content-Length', '0'))
            if not 0 < length <= 8192:
                raise ValueError('invalid request size')
            data = json.loads(self.rfile.read(length))
            if not isinstance(data, dict):
                raise ValueError('request body must be an object')
            if self.path == '/v1/mouse/move':
                run('mousemove', coordinate(data['x'], WIDTH), coordinate(data['y'], HEIGHT))
            elif self.path == '/v1/mouse/click':
                button = BUTTONS[data.get('button', 'left')]
                count = data.get('count', 1)
                if type(count) is not int or count not in (1, 2):
                    raise ValueError('count must be 1 or 2')
                has_x, has_y = 'x' in data, 'y' in data
                if has_x != has_y:
                    raise ValueError('x and y must be provided together')
                if has_x:
                    run('mousemove', coordinate(data['x'], WIDTH), coordinate(data['y'], HEIGHT))
                run('click', '--repeat', str(count), '--delay', '100', button)
            elif self.path == '/v1/mouse/drag':
                x1, y1 = coordinate(data['x1'], WIDTH), coordinate(data['y1'], HEIGHT)
                x2, y2 = coordinate(data['x2'], WIDTH), coordinate(data['y2'], HEIGHT)
                run('mousemove', x1, y1, 'mousedown', '1', 'mousemove', '--sync', x2, y2, 'mouseup', '1')
            elif self.path == '/v1/mouse/scroll':
                amount = data['amount']
                if type(amount) is not int or amount == 0 or abs(amount) > 50:
                    raise ValueError('amount must be a nonzero integer between -50 and 50')
                run('click', '--repeat', str(abs(amount)), '--delay', '50', '4' if amount > 0 else '5')
            elif self.path == '/v1/keyboard/write':
                value = data['text']
                if not isinstance(value, str) or len(value) > 1000 or not all(32 <= ord(c) <= 126 for c in value):
                    raise ValueError('text must contain at most 1000 printable ASCII characters')
                run('type', '--clearmodifiers', '--', value)
            elif self.path == '/v1/keyboard/press':
                value = data['keys']
                parts = [value] if isinstance(value, str) else value
                if not isinstance(parts, list) or not 1 <= len(parts) <= 4:
                    raise ValueError('keys must contain one to four keys')
                run('key', '--clearmodifiers', '+'.join(keysym(key) for key in parts))
            elif self.path == '/v1/keyboard/hold':
                value, duration = data['keys'], data['duration_ms']
                parts = [value] if isinstance(value, str) else value
                if not isinstance(parts, list) or not 1 <= len(parts) <= 4:
                    raise ValueError('keys must contain one to four keys')
                if type(duration) is not int or not 1 <= duration <= 5000:
                    raise ValueError('duration_ms must be an integer between 1 and 5000')
                names = [keysym(key) for key in parts]
                run('keydown', *names, 'sleep', f'{duration / 1000:.3f}', 'keyup', *reversed(names))
            elif self.path in ('/v1/keyboard/down', '/v1/keyboard/up'):
                value = data['keys']
                parts = [value] if isinstance(value, str) else value
                if not isinstance(parts, list) or not 1 <= len(parts) <= 4:
                    raise ValueError('keys must contain one to four keys')
                names = [keysym(key) for key in parts]
                run('keydown' if self.path.endswith('/down') else 'keyup', *names)
            else:
                return self.json_reply(404, {'error': 'unknown endpoint'})
            self.json_reply(200, {'ok': True})
        except (ValueError, TypeError, KeyError, json.JSONDecodeError) as exc:
            self.json_reply(400, {'error': str(exc)})
        except subprocess.SubprocessError:
            self.json_reply(500, {'error': 'desktop action failed'})


HTTPServer((BIND, PORT), Handler).serve_forever()
