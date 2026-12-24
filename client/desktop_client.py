import json
import time
from urllib.request import Request, urlopen


class Desktop:
    """Small E2B-inspired client for a single, already-running desktop."""

    def __init__(self, base_url='http://127.0.0.1:18004', timeout=30):
        self.base_url = base_url.rstrip('/')
        self.timeout = timeout

    def _request(self, path, data=None):
        payload = None if data is None else json.dumps(data).encode()
        request = Request(self.base_url + path, data=payload)
        if payload is not None:
            request.add_header('Content-Type', 'application/json')
        with urlopen(request, timeout=self.timeout) as response:
            return response.read()

    def info(self):
        return json.loads(self._request('/v1/info'))

    def screenshot(self):
        return self._request('/v1/screenshot')

    def move_mouse(self, x, y):
        self._request('/v1/mouse/move', {'x': x, 'y': y})

    def click(self, x=None, y=None, button='left', count=1):
        data = {'button': button, 'count': count}
        if x is not None or y is not None:
            data.update(x=x, y=y)
        self._request('/v1/mouse/click', data)

    def left_click(self, x=None, y=None):
        self.click(x, y)

    def right_click(self, x=None, y=None):
        self.click(x, y, 'right')

    def middle_click(self, x=None, y=None):
        self.click(x, y, 'middle')

    def double_click(self, x=None, y=None):
        self.click(x, y, count=2)

    def drag(self, start, end):
        self._request('/v1/mouse/drag', {'x1': start[0], 'y1': start[1], 'x2': end[0], 'y2': end[1]})

    def scroll(self, amount):
        self._request('/v1/mouse/scroll', {'amount': amount})

    def write(self, text):
        self._request('/v1/keyboard/write', {'text': text})

    def press(self, keys):
        self._request('/v1/keyboard/press', {'keys': keys})

    def hold(self, keys, duration_ms):
        self._request('/v1/keyboard/hold', {'keys': keys, 'duration_ms': duration_ms})

    def key_down(self, keys):
        self._request('/v1/keyboard/down', {'keys': keys})

    def key_up(self, keys):
        self._request('/v1/keyboard/up', {'keys': keys})

    def wait(self, duration_ms):
        time.sleep(duration_ms / 1000)
