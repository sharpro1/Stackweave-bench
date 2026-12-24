"""Provider-neutral tool definitions and dispatcher for an existing desktop."""

import base64

from desktop_client import Desktop


TOOLS = [
    {'name': 'screenshot', 'description': 'Capture the current desktop as PNG.',
     'parameters': {'type': 'object', 'properties': {}, 'additionalProperties': False}},
    {'name': 'move_mouse', 'description': 'Move the mouse to pixel coordinates.',
     'parameters': {'type': 'object', 'properties': {'x': {'type': 'integer'}, 'y': {'type': 'integer'}},
                    'required': ['x', 'y'], 'additionalProperties': False}},
    {'name': 'click', 'description': 'Click at pixel coordinates.',
     'parameters': {'type': 'object', 'properties': {'x': {'type': 'integer'}, 'y': {'type': 'integer'},
                                                    'button': {'type': 'string', 'enum': ['left', 'middle', 'right']}},
                    'required': ['x', 'y'], 'additionalProperties': False}},
    {'name': 'write', 'description': 'Type printable ASCII text into the focused control.',
     'parameters': {'type': 'object', 'properties': {'text': {'type': 'string'}},
                    'required': ['text'], 'additionalProperties': False}},
    {'name': 'press', 'description': 'Press one key or a combination, e.g. ["ctrl", "a"].',
     'parameters': {'type': 'object', 'properties': {'keys': {'type': 'array', 'items': {'type': 'string'}}},
                    'required': ['keys'], 'additionalProperties': False}},
    {'name': 'hold', 'description': 'Hold one key or a combination down for duration_ms (1-5000), then release.',
     'parameters': {'type': 'object', 'properties': {'keys': {'type': 'array', 'items': {'type': 'string'}},
                                                    'duration_ms': {'type': 'integer'}},
                    'required': ['keys', 'duration_ms'], 'additionalProperties': False}},
    {'name': 'key_down', 'description': 'Press keys and leave them held until key_up.',
     'parameters': {'type': 'object', 'properties': {'keys': {'type': 'array', 'items': {'type': 'string'}}},
                    'required': ['keys'], 'additionalProperties': False}},
    {'name': 'key_up', 'description': 'Release keys pressed with key_down.',
     'parameters': {'type': 'object', 'properties': {'keys': {'type': 'array', 'items': {'type': 'string'}}},
                    'required': ['keys'], 'additionalProperties': False}},
    {'name': 'scroll', 'description': 'Scroll: positive is up and negative is down.',
     'parameters': {'type': 'object', 'properties': {'amount': {'type': 'integer'}},
                    'required': ['amount'], 'additionalProperties': False}},
    {'name': 'drag', 'description': 'Drag from one pixel coordinate to another.',
     'parameters': {'type': 'object', 'properties': {'x1': {'type': 'integer'}, 'y1': {'type': 'integer'},
                                                    'x2': {'type': 'integer'}, 'y2': {'type': 'integer'}},
                    'required': ['x1', 'y1', 'x2', 'y2'], 'additionalProperties': False}},
]


def execute(desktop: Desktop, name: str, arguments: dict):
    if name == 'screenshot':
        return {'media_type': 'image/png', 'base64': base64.b64encode(desktop.screenshot()).decode('ascii')}
    if name == 'move_mouse':
        desktop.move_mouse(arguments['x'], arguments['y'])
    elif name == 'click':
        desktop.click(arguments['x'], arguments['y'], arguments.get('button', 'left'))
    elif name == 'write':
        desktop.write(arguments['text'])
    elif name == 'press':
        desktop.press(arguments['keys'])
    elif name == 'hold':
        desktop.hold(arguments['keys'], arguments['duration_ms'])
    elif name == 'key_down':
        desktop.key_down(arguments['keys'])
    elif name == 'key_up':
        desktop.key_up(arguments['keys'])
    elif name == 'scroll':
        desktop.scroll(arguments['amount'])
    elif name == 'drag':
        desktop.drag((arguments['x1'], arguments['y1']), (arguments['x2'], arguments['y2']))
    else:
        raise ValueError('unknown desktop tool')
    return {'ok': True}
