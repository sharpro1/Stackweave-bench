import io
import json
import os
import subprocess
from http.server import BaseHTTPRequestHandler, HTTPServer

from PIL import ImageGrab


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == '/health':
            return self.reply(200, b'ok', 'text/plain')
        if self.path == '/screenshot':
            image = io.BytesIO()
            ImageGrab.grab().save(image, format='PNG')
            return self.reply(200, image.getvalue(), 'image/png')
        self.reply(404, b'not found', 'text/plain')

    def do_POST(self):
        try:
            length = int(self.headers.get('Content-Length', '0'))
            if length > 4096:
                raise ValueError('request too large')
            data = json.loads(self.rfile.read(length))
            if self.path == '/click':
                x, y = int(data['x']), int(data['y'])
                if not 0 <= x < 1280 or not 0 <= y < 800:
                    raise ValueError('coordinates out of bounds')
                command = ['xdotool', 'mousemove', str(x), str(y), 'click', '1']
            elif self.path == '/type':
                value = data['text']
                if not isinstance(value, str) or len(value) > 1000:
                    raise ValueError('invalid text')
                command = ['xdotool', 'type', '--clearmodifiers', '--', value]
            elif self.path == '/key':
                if data['key'] not in ['Return', 'Tab', 'BackSpace']:
                    raise ValueError('unsupported key')
                command = ['xdotool', 'key', data['key']]
            else:
                return self.reply(404, b'not found', 'text/plain')
            subprocess.run(command, check=True, timeout=15)
            self.reply(200, b'{"ok":true}', 'application/json')
        except (ValueError, KeyError, TypeError, subprocess.SubprocessError):
            self.reply(400, b'{"ok":false}', 'application/json')

    def reply(self, status, body, content_type):
        self.send_response(status)
        self.send_header('Content-Type', content_type)
        self.send_header('Content-Length', str(len(body)))
        self.end_headers()
        self.wfile.write(body)


HTTPServer(('127.0.0.1', int(os.environ.get('CUA_PORT', '8000'))), Handler).serve_forever()
