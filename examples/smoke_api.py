"""Read-only screenshot API check for a reachable desktop instance."""

import argparse
import json
import struct
import urllib.request


def read(url):
    with urllib.request.urlopen(url, timeout=15) as response:
        return response.read()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--url', default='http://127.0.0.1:18004')
    args = parser.parse_args()
    base = args.url.rstrip('/')
    info = json.loads(read(base + '/v1/info'))
    image = read(base + '/v1/screenshot')
    if len(image) < 24 or image[:8] != b'\x89PNG\r\n\x1a\n':
        raise SystemExit('[ERROR] Screenshot is not a PNG')
    width, height = struct.unpack('>II', image[16:24])
    if (width, height) != (info['width'], info['height']):
        raise SystemExit('[ERROR] Screenshot dimensions differ from API information')
    print(f'[PASS] Screenshot PNG: {width}x{height}, {len(image)} bytes')


if __name__ == '__main__':
    main()
