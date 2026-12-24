"""Run project authoring/build commands with the shared model API environment."""

import argparse
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from client.model_config import load_model_config


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--provider', choices=('openai', 'anthropic'), default='openai')
    parser.add_argument('--check', action='store_true', help='Validate settings without a network call')
    parser.add_argument('command', nargs=argparse.REMAINDER)
    options = parser.parse_args()
    if not options.check and not options.command:
        parser.print_help()
        return 0
    try:
        config = load_model_config(provider=options.provider)
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        return 2
    if options.check:
        print('API key: configured (value hidden)')
        print('API base URL:', config.base_url)
        print('Provider:', config.provider)
        print('Credential variable:', config.credential_variable)
        return 0
    args = options.command
    if args[0] == '--':
        args = args[1:]
    if not args:
        print('A command is required.', file=sys.stderr)
        return 2
    os.execvpe(args[0], args, config.environment())


if __name__ == '__main__':
    raise SystemExit(main())
