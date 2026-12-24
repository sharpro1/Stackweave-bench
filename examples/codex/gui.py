import argparse
import json
import os
from datetime import datetime, timezone
from pathlib import Path

from desktop_client import Desktop


ROOT = Path(__file__).resolve().parent
DESKTOP = Desktop(os.environ.get('TRIAL_DESKTOP_URL', 'http://127.0.0.1:18006'))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('action', choices=['screenshot', 'click', 'move', 'write', 'press', 'scroll'])
    parser.add_argument('args', nargs='*')
    options = parser.parse_args()
    args = options.args
    if options.action == 'screenshot' and not args:
        frames = ROOT / 'frames'
        frames.mkdir(exist_ok=True)
        frame = frames / f'{datetime.now(timezone.utc):%Y%m%dT%H%M%S%fZ}.png'
        frame.write_bytes(DESKTOP.screenshot())
        result = str(frame)
    elif options.action == 'click' and len(args) == 2:
        DESKTOP.left_click(int(args[0]), int(args[1]))
        result = 'ok'
    elif options.action == 'move' and len(args) == 2:
        DESKTOP.move_mouse(int(args[0]), int(args[1]))
        result = 'ok'
    elif options.action == 'write' and len(args) == 1:
        DESKTOP.write(args[0])
        result = 'ok'
    elif options.action == 'press' and 1 <= len(args) <= 4:
        DESKTOP.press(args)
        result = 'ok'
    elif options.action == 'scroll' and len(args) == 1:
        DESKTOP.scroll(int(args[0]))
        result = 'ok'
    else:
        parser.error('invalid arguments')
    record = {'time': datetime.now(timezone.utc).isoformat(), 'action': options.action,
              'args': args, 'result': result}
    with (ROOT / 'gui-actions.jsonl').open('a') as log:
        log.write(json.dumps(record) + '\n')
    print(result)


if __name__ == '__main__':
    main()
