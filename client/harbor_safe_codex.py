"""Codex with cancellation cleanup for Harbor 0.24's persistent Docker envs.

The guard owns one active invocation tree, not every codex in a container.
Cancellation includes setsid children whose parent chain is still attached;
already daemonized application servers survive across stages. Cleanup finishes
before upstream Codex copies sessions or removes CODEX_HOME.
"""

import asyncio
import json
import shlex
import uuid
from datetime import datetime, timezone
from pathlib import Path

from harbor.agents.installed.codex import Codex


# Self-contained: executed inside the task environment; never reads credentials,
# process arguments, or process environments. The ps fallback supports host tests.
_GUARD = r'''
import json, os, signal, subprocess, sys, time

mode, path = sys.argv[1:3]
cancel_path = path + '.cancel'

def table():
    result = {}
    if sys.platform.startswith('linux'):
        for name in os.listdir('/proc'):
            if not name.isdigit():
                continue
            try:
                with open('/proc/' + name + '/stat') as f:
                    fields = f.read().rsplit(')', 1)[1].split()
                result[int(name)] = (int(fields[1]), fields[19], fields[0])
            except (FileNotFoundError, ProcessLookupError):
                pass
    else:
        query = subprocess.Popen(['ps', '-axo', 'pid=,ppid=,lstart=,stat='], stdout=subprocess.PIPE, text=True)
        rows, _ = query.communicate()
        if query.returncode:
            raise RuntimeError('process snapshot failed')
        for row in rows.splitlines():
            fields = row.split()
            if len(fields) >= 8:
                result[int(fields[0])] = (int(fields[1]), ' '.join(fields[2:7]), fields[7])
        result.pop(query.pid, None)
    return result

def live(identity, processes):
    p = processes.get(identity[0])
    return p is not None and p[1] == identity[1] and not p[2].startswith('Z')

def descendants(root, processes):
    owned = {root}
    while True:
        more = {pid for pid, value in processes.items() if value[0] in owned}
        if more <= owned:
            return owned - {root}
        owned |= more

def read_state():
    try:
        with open(path) as f:
            return json.load(f)
    except FileNotFoundError:
        return None

def write_state(state):
    fd = os.open(path + '.tmp', os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, 'w') as f:
        json.dump(state, f)
    os.replace(path + '.tmp', path)

def signal_identity(identity, sig, processes):
    # Refresh immediately before signalling to avoid a stale PID snapshot
    # ever targeting a recycled process.
    current = table().get(identity[0])
    if current is not None and current[1] == identity[1] and not current[2].startswith('Z'):
        try:
            os.kill(identity[0], sig)
        except ProcessLookupError:
            pass

os.makedirs(os.path.dirname(path), mode=0o700, exist_ok=True)
if mode == 'cleanup':
    # Persist this even if run has not started: a delayed exec must not launch.
    fd = os.open(cancel_path, os.O_WRONLY | os.O_CREAT, 0o600)
    os.close(fd)
    deadline = time.monotonic() + 7
    while True:
        state = read_state()
        if state is None or state['status'] in ('completed', 'stopped'):
            print(json.dumps({'quiescent': True, 'status': 'not_started' if state is None else state['status'],
                              'returncode': None if state is None else state.get('returncode'),
                              'terminated_count': 0 if state is None else state.get('terminated_count', 0)}))
            sys.exit(0)
        if state['status'] == 'failed' or time.monotonic() >= deadline:
            print(json.dumps({'quiescent': False, 'status': state['status']}))
            sys.exit(1)
        signal_identity(state['supervisor'], signal.SIGTERM, table())
        time.sleep(0.05)

if mode != 'run':
    raise SystemExit('unknown guard mode')
stopping = False
def stop(signum, frame):
    global stopping
    stopping = True
signal.signal(signal.SIGTERM, stop)
signal.signal(signal.SIGINT, stop)
pid = os.getpid()
state = {'status': 'running', 'supervisor': [pid, table()[pid][1]]}
write_state(state)
if os.path.exists(cancel_path):
    state['status'] = 'stopped'
    write_state(state)
    sys.exit(130)
child = subprocess.Popen(['bash', '-o', 'pipefail', '-c', sys.argv[3]], start_new_session=True)
while child.poll() is None and not stopping and not os.path.exists(cancel_path):
    time.sleep(0.05)

if child.returncode is not None and not stopping and not os.path.exists(cancel_path):
    # A completed model may intentionally leave a web server running.
    state.update(status='completed', returncode=child.returncode)
    write_state(state)
    sys.exit(child.returncode if child.returncode >= 0 else 128 - child.returncode)

owned = {}
deadline = time.monotonic() + 4
term_deadline = time.monotonic() + 1
while True:
    processes = table()
    for target in descendants(pid, processes):
        owned[target] = processes[target][1]
    survivors = [(target, start) for target, start in owned.items() if live((target, start), processes)]
    if not survivors:
        state.update(status='stopped', returncode=130, terminated_count=len(owned))
        write_state(state)
        sys.exit(130)
    if time.monotonic() >= deadline:
        state.update(status='failed', survivors=[x[0] for x in survivors])
        write_state(state)
        sys.exit(1)
    sig = signal.SIGTERM if time.monotonic() < term_deadline else signal.SIGKILL
    for identity in survivors:
        signal_identity(identity, sig, processes)
    # Reap our direct shell. Previously daemonized business services are not
    # descendants and are deliberately excluded from the cancellation snapshot.
    while True:
        try:
            reaped, _ = os.waitpid(-1, os.WNOHANG)
            if not reaped:
                break
        except ChildProcessError:
            break
    time.sleep(0.05)
'''


class SafeCodexCleanupError(RuntimeError):
    """The environment could not be confirmed safe for another model launch."""


class SafeCodex(Codex):
    _cleanup_failed = False
    _state_root = '/tmp/harbor-safe-codex'

    async def run(self, instruction, environment, context):
        if self._cleanup_failed:
            raise SafeCodexCleanupError('Previous Codex cleanup failed; refusing another model launch')
        return await super().run(instruction, environment, context)

    @staticmethod
    def _is_agent_command(command):
        prefix = 'if [ -s ~/.nvm/nvm.sh ]; then . ~/.nvm/nvm.sh; fi; '
        return command.removeprefix(prefix).startswith('codex exec ')

    async def exec_as_agent(self, environment, command, env=None, cwd=None, timeout_sec=None):
        if not self._is_agent_command(command):
            return await super().exec_as_agent(environment, command, env, cwd, timeout_sec)
        if self._cleanup_failed:
            raise SafeCodexCleanupError('Previous Codex cleanup failed; refusing another model launch')
        state_path = str(Path(self._state_root) / (uuid.uuid4().hex + '.json'))
        prefix = 'python3 -c ' + shlex.quote(_GUARD)
        wrapped = prefix + ' run ' + shlex.quote(state_path) + ' ' + shlex.quote(command)
        try:
            return await super().exec_as_agent(environment, wrapped, env, cwd, timeout_sec)
        finally:
            cleanup = asyncio.create_task(self._cleanup(environment, prefix, state_path))
            interrupted = None
            while not cleanup.done():
                try:
                    await asyncio.shield(cleanup)
                except asyncio.CancelledError as exc:
                    interrupted = exc
            cleanup.result()
            if interrupted is not None:
                raise interrupted

    async def _cleanup(self, environment, prefix, state_path):
        try:
            result = await asyncio.wait_for(
                environment.exec(prefix + ' cleanup ' + shlex.quote(state_path)), timeout=10
            )
            if result.return_code != 0:
                raise SafeCodexCleanupError('Container process cleanup returned nonzero')
            status = json.loads(result.stdout or '{}')
            if status.get('quiescent') is not True:
                raise SafeCodexCleanupError('Container did not confirm process cleanup')
            audit = {'at_utc': datetime.now(timezone.utc).isoformat(),
                     'invocation_id': Path(state_path).stem,
                     **{key: status.get(key) for key in
                        ('quiescent', 'status', 'returncode', 'terminated_count')}}
            Path(self.logs_dir).mkdir(parents=True, exist_ok=True)
            with (Path(self.logs_dir) / 'safe-codex-cleanup.jsonl').open('a') as output:
                output.write(json.dumps(audit) + '\n')
        except Exception as exc:
            self._cleanup_failed = True
            # Do not persist commands, environment values, or raw backend errors.
            marker = {'cleanup_failed': True, 'error_type': type(exc).__name__,
                      'subsequent_model_launches_blocked': True}
            Path(self.logs_dir).mkdir(parents=True, exist_ok=True)
            audit = {'at_utc': datetime.now(timezone.utc).isoformat(),
                     'invocation_id': Path(state_path).stem,
                     'quiescent': False, 'status': 'cleanup_error',
                     'returncode': None, 'terminated_count': None}
            with (Path(self.logs_dir) / 'safe-codex-cleanup.jsonl').open('a') as output:
                output.write(json.dumps(audit) + '\n')
            (Path(self.logs_dir) / 'safe-codex-cleanup-failure.json').write_text(json.dumps(marker) + '\n')
            self.logger.error('SafeCodex cleanup failed; blocking subsequent model launches')
            try:
                await asyncio.wait_for(environment.stop_service('main'), timeout=10)
            except Exception:
                self.logger.error('SafeCodex could not confirm stopping the main service')
            raise SafeCodexCleanupError('Codex cleanup failed; subsequent launches are blocked') from exc
