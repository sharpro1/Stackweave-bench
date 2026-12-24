"""Run Harbor with the project gateway, without serializing credentials in argv."""

import json
import os
import sys
from pathlib import Path
from urllib.parse import urlsplit

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from client.model_config import PROJECT_ROOT, load_model_config


def main():
    args = sys.argv[1:]
    if args and args[0] == '--':
        args = args[1:]
    if not args or '--help' in args or '-h' in args:
        os.execvp('harbor', ['harbor', 'run', '--help'])
    if any(arg == '--env-file' or arg.startswith('--env-file=') for arg in args):
        raise SystemExit('This launcher loads project .env.local; use process environment overrides instead of --env-file.')

    def option(short, long):
        value = None
        for i, arg in enumerate(args):
            if arg in (short, long) and i + 1 < len(args):
                value = args[i + 1]
            elif arg.startswith((long + '=', short + '=')):
                value = arg.split('=', 1)[1]
        return value

    agent = option('-a', '--agent')
    if agent in ('oracle', 'nop'):
        env = os.environ.copy()
        for name in ('OPENAI_API_KEY', 'TRIAL_MODEL_API_KEY', 'TRIAL_MODEL_KEY',
                     'ANTHROPIC_API_KEY', 'ANTHROPIC_AUTH_TOKEN', 'CLAUDE_CODE_OAUTH_TOKEN',
                     'AWS_BEARER_TOKEN_BEDROCK'):
            env.pop(name, None)
        # Harbor auto-loads cwd/.env.local unless python-dotenv is disabled.
        env['PYTHON_DOTENV_DISABLED'] = '1'
        os.execvpe('harbor', ['harbor', 'run', *args], env)
    safe_codex = 'client.harbor_safe_codex:SafeCodex'
    if agent not in (None, 'codex', 'claude-code', safe_codex):
        raise SystemExit('This launcher supports codex, claude-code, oracle, nop and ' + safe_codex + '.')
    if agent == 'claude-code' and not option('-m', '--model'):
        raise SystemExit('For claude-code, provide -m with a model ID supported by the gateway.')
    try:
        config = load_model_config(provider='anthropic' if agent == 'claude-code' else 'openai')
    except ValueError as exc:
        raise SystemExit(str(exc)) from None
    if not agent:
        args += ['-a', 'codex']
    if not option('-m', '--model'):
        args += ['-m', 'openai/gpt-6-astra']
    env = config.environment()
    env['PYTHON_DOTENV_DISABLED'] = '1'
    if agent == safe_codex:
        env['PYTHONPATH'] = os.pathsep.join(filter(None, [str(PROJECT_ROOT), env.get('PYTHONPATH')]))

    if agent == 'claude-code':
        if config.credential_variable == 'ANTHROPIC_AUTH_TOKEN':
            # Harbor 0.24 otherwise renames the token to API_KEY. A literal
            # env reference preserves Bearer auth without putting the key in
            # this launcher's argv or persisted Harbor configuration.
            args += ['--ae', 'ANTHROPIC_API_KEY=${ANTHROPIC_API_KEY:-}',
                     '--ae', 'ANTHROPIC_AUTH_TOKEN=${ANTHROPIC_AUTH_TOKEN}']
        else:
            args += ['--ae', 'ANTHROPIC_AUTH_TOKEN=${ANTHROPIC_AUTH_TOKEN:-}',
                     '--ae', 'ANTHROPIC_API_KEY=${ANTHROPIC_API_KEY}']
        args += ['--allow-agent-host', urlsplit(config.base_url).hostname]
        os.execvpe('harbor', ['harbor', 'run', *args], env)

    # Regenerate a secret-free provider config from the project endpoint.
    private = PROJECT_ROOT / '.local'
    private.mkdir(mode=0o700, exist_ok=True)
    path = private / 'harbor-provider.toml'
    template = (PROJECT_ROOT / 'examples/harbor/codex-gpt-6-astra.toml').read_text()
    template = template.replace('"https://YOUR-GATEWAY/v1"', json.dumps(config.base_url))
    path.write_text(template)
    path.chmod(0o600)
    # Last config argument selects the shared project provider.
    args += ['--ak', 'config=' + str(path), '--allow-agent-host', urlsplit(config.base_url).hostname]
    os.execvpe('harbor', ['harbor', 'run', *args], env)


if __name__ == '__main__':
    main()
