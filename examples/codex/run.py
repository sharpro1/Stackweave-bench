"""Run a bounded Codex trial against a dedicated, already-running desktop."""

import argparse
import json
import os
import shutil
import signal
import subprocess
import sys
import threading
from pathlib import Path

from desktop_client import Desktop

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from client.model_config import load_model_config


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--run-dir', required=True, help='New directory for private trial artifacts')
    parser.add_argument('--model', default='gpt-6.1-sol')
    parser.add_argument('--desktop-url', default='http://127.0.0.1:18006')
    parser.add_argument('--timeout', type=int, default=480)
    args = parser.parse_args()
    try:
        model_config = load_model_config()
    except ValueError as exc:
        parser.error(str(exc))
    base_url, api_key = model_config.base_url, model_config.api_key
    if not 1 <= args.timeout <= 3600:
        parser.error('set a timeout between 1 and 3600')

    root = Path(args.run_dir).expanduser().resolve()
    root.mkdir(mode=0o700, parents=False, exist_ok=False)
    workspace, runtime = root / 'workspace', root / 'runtime'
    workspace.mkdir(mode=0o700)
    runtime.mkdir(mode=0o700)
    source = Path(__file__).resolve().parent
    for filename in ('gui.py', 'desktop_client.py', 'task.txt'):
        shutil.copyfile(source / filename, workspace / filename)
    (workspace / 'initial.png').write_bytes(Desktop(args.desktop_url).screenshot())
    config = runtime / 'config.toml'
    config.write_text('\n'.join([
        'model = ' + json.dumps(args.model),
        'model_provider = "trial_proxy"',
        'model_reasoning_effort = "medium"',
        'approval_policy = "never"',
        'sandbox_mode = "workspace-write"',
        '[sandbox_workspace_write]',
        'network_access = true',
        '[model_providers.trial_proxy]',
        'name = "trial_proxy"',
        'base_url = ' + json.dumps(base_url),
        'env_key = "TRIAL_MODEL_KEY"',
        'wire_api = "responses"',
        'supports_websockets = false',
        '',
    ]))
    os.chmod(config, 0o600)
    env = {key: value for key, value in os.environ.items()
           if not key.startswith('CODEX_') and key not in ('OPENAI_API_KEY', 'TRIAL_MODEL_API_KEY', 'TRIAL_MODEL_BASE_URL')}
    env.update(CODEX_HOME=str(runtime), TRIAL_MODEL_KEY=api_key, TRIAL_DESKTOP_URL=args.desktop_url)
    command = ['codex', 'exec', '--skip-git-repo-check', '--ephemeral', '--json',
               '-C', str(workspace), '-i', str(workspace / 'initial.png'), '-']
    process = subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                               stderr=subprocess.STDOUT, text=True, env=env, start_new_session=True)
    timer = threading.Timer(args.timeout, lambda: os.killpg(process.pid, signal.SIGTERM) if process.poll() is None else None)
    timer.start()
    process.stdin.write((workspace / 'task.txt').read_text())
    process.stdin.close()
    try:
        with (root / 'codex-events.jsonl').open('w') as log:
            os.chmod(root / 'codex-events.jsonl', 0o600)
            for line in process.stdout:
                log.write(line.replace(api_key, '[REDACTED]').replace(base_url, '[REDACTED_BASE_URL]'))
        status = process.wait()
    finally:
        timer.cancel()
    (root / 'exit-code.txt').write_text(str(status) + '\n')
    print('[INFO] Codex exit:', status)
    print('[INFO] Evidence directory:', root)
    return status


if __name__ == '__main__':
    raise SystemExit(main())
