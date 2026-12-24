"""Process regression tests: no Docker containers, model requests, or credentials.

Run with the Harbor Python environment:
  ~/.local/share/uv/tools/harbor/bin/python -m unittest discover -s scripts -p test_harbor_safe_codex.py -v
"""

import asyncio
import importlib.util
import json
import logging
import os
from pathlib import Path
import shlex
import signal
import subprocess
import sys
import tempfile
import unittest
from types import SimpleNamespace
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from client.harbor_safe_codex import Codex, SafeCodex, SafeCodexCleanupError, _GUARD


def alive(pid):
    row = subprocess.run(['ps', '-p', str(pid), '-o', 'stat='], capture_output=True, text=True)
    return row.returncode == 0 and not row.stdout.strip().startswith('Z')


class LocalEnvironment:
    """Intentionally mirrors exec's bug: cancellation leaves its child alive."""

    def __init__(self, directory):
        self.directory = directory
        self.processes = []
        self.fail_cleanup = False
        self.stop_calls = []

    async def exec(self, command, env=None, **kwargs):
        if self.fail_cleanup and ' cleanup ' in command:
            return SimpleNamespace(return_code=1, stdout='')
        local_env = os.environ.copy()
        local_env.update(env or {})
        local_env['PATH'] = str(self.directory) + os.pathsep + local_env['PATH']
        local_env['TEST_PID_FILE'] = str(self.directory / 'pids.json')
        p = await asyncio.create_subprocess_exec(
            'bash', '-o', 'pipefail', '-c', command, env=local_env,
            stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE,
            start_new_session=True,
        )
        self.processes.append(p)
        out, err = await p.communicate()
        return SimpleNamespace(return_code=p.returncode, stdout=out.decode(), stderr=err.decode())

    async def stop_service(self, service):
        self.stop_calls.append(service)


async def local_exec(agent, environment, command, env=None, cwd=None, timeout_sec=None):
    result = await environment.exec(command, env=env, cwd=cwd)
    if result.return_code:
        raise RuntimeError('test process returned nonzero')
    return result


class SafeCodexTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='safe-codex-test-')
        self.directory = Path(self.temp.name)
        self.env = LocalEnvironment(self.directory)
        self.agent = SafeCodex.__new__(SafeCodex)
        self.agent._state_root = str(self.directory / 'guard')
        self.agent.logs_dir = self.directory / 'logs'
        self.agent.logger = logging.getLogger('safe-codex-test')
        self.agent._resume = False
        self.other = await asyncio.create_subprocess_exec('sleep', '60')
        self.exec_patch = patch.object(Codex, 'exec_as_agent', local_exec)
        self.exec_patch.start()
        # The fake CLI creates a child with an independent process group; both
        # ignore TERM so cancellation must escalate to KILL across groups.
        child = "import signal,time; signal.signal(signal.SIGTERM,signal.SIG_IGN); time.sleep(60)"
        daemon_launcher = (
            'import os,subprocess,sys; '
            'p=subprocess.Popen([sys.executable,"-c",' + repr(child) + '],start_new_session=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL); '
            'open(os.environ["TEST_PID_FILE"]+".daemon","w").write(str(p.pid))'
        )
        program = (
            '#!' + sys.executable + '\n'
            'import json,os,signal,subprocess,sys,time\n'
            'if sys.argv[-1] == "quick": sys.exit(0)\n'
            'signal.signal(signal.SIGTERM,signal.SIG_IGN)\n'
            'child=subprocess.Popen([sys.executable,"-c",' + repr(child) + '], start_new_session=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)\n'
            'with open(os.environ["TEST_PID_FILE"],"w") as f: json.dump([os.getpid(),child.pid],f)\n'
            'if sys.argv[-1] == "server": sys.exit(0)\n'
            'if sys.argv[-1] == "daemon": subprocess.run([sys.executable,"-c",' + repr(daemon_launcher) + '],check=True)\n'
            'time.sleep(60)\n'
        )
        binary = self.directory / 'codex'
        binary.write_text(program)
        binary.chmod(0o700)

    async def asyncTearDown(self):
        self.exec_patch.stop()
        pidfile = self.directory / 'pids.json'
        if pidfile.exists():
            for pid in json.loads(pidfile.read_text()):
                if alive(pid):
                    os.kill(pid, signal.SIGKILL)
        daemon_file = Path(str(pidfile) + '.daemon')
        if daemon_file.exists():
            pid = int(daemon_file.read_text())
            if alive(pid):
                os.kill(pid, signal.SIGKILL)
        for p in self.env.processes:
            if p.returncode is None:
                try:
                    p.kill()
                except ProcessLookupError:
                    pass
            await p.wait()
        if self.other.returncode is None:
            self.other.kill()
        await self.other.wait()
        self.temp.cleanup()

    async def pids(self):
        for _ in range(200):
            try:
                return json.loads((self.directory / 'pids.json').read_text())
            except (FileNotFoundError, json.JSONDecodeError):
                await asyncio.sleep(0.025)
        self.fail('test process tree did not start')

    def command(self, mode='wait', resume=False):
        return 'codex exec ' + ('resume --last ' if resume else '') + mode + ' | tee ' + shlex.quote(str(self.directory / 'agent.txt'))

    async def test_timeout_cleans_setsid_tree_before_parent_finally(self):
        finalized = []
        async def parent_run(agent, instruction, environment, context):
            try:
                await agent.exec_as_agent(environment, self.command())
            finally:
                finalized.append([alive(pid) for pid in await self.pids()])
        with patch.object(Codex, 'run', parent_run):
            task = asyncio.create_task(self.agent.run('', self.env, None))
            pids = await self.pids()
            self.assertNotEqual(os.getpgid(pids[0]), os.getpgid(pids[1]))
            with self.assertRaises(TimeoutError):
                await asyncio.wait_for(task, timeout=0.05)
        self.assertEqual(finalized, [[False, False]])
        self.assertTrue(alive(self.other.pid))
        self.assertFalse(self.agent._cleanup_failed)
        audit = json.loads((self.agent.logs_dir / 'safe-codex-cleanup.jsonl').read_text())
        self.assertTrue(audit['quiescent'])
        self.assertEqual(audit['status'], 'stopped')
        self.assertGreaterEqual(audit['terminated_count'], 2)

    async def test_resume_and_repeated_cancellation_wait_for_cleanup(self):
        async def parent_run(agent, instruction, environment, context):
            await agent.exec_as_agent(environment, self.command(resume=agent._resume))
        with patch.object(Codex, 'run', parent_run):
            task = asyncio.create_task(self.agent.resume('', self.env, None))
            pids = await self.pids()
            task.cancel()
            await asyncio.sleep(0.1)
            task.cancel()
            with self.assertRaises(asyncio.CancelledError):
                await task
        self.assertFalse(any(alive(pid) for pid in pids))
        self.assertFalse(self.agent._resume)
        self.assertTrue(alive(self.other.pid))

    async def test_normal_completion_preserves_detached_business_server(self):
        await self.agent.exec_as_agent(self.env, self.command('server'))
        root, server = await self.pids()
        self.assertFalse(alive(root))
        self.assertTrue(alive(server))
        self.assertTrue(alive(self.other.pid))

    async def test_timeout_preserves_already_daemonized_business_server(self):
        task = asyncio.create_task(self.agent.exec_as_agent(self.env, self.command('daemon')))
        pids = await self.pids()
        daemon_file = self.directory / 'pids.json.daemon'
        for _ in range(200):
            if daemon_file.exists():
                daemon = int(daemon_file.read_text())
                parent = subprocess.check_output(['ps', '-p', str(daemon), '-o', 'ppid='], text=True).strip()
                if parent == '1':
                    break
            await asyncio.sleep(0.025)
        else:
            self.fail('business server did not detach from its launcher')
        with self.assertRaises(TimeoutError):
            await asyncio.wait_for(task, timeout=0.05)
        self.assertFalse(any(alive(pid) for pid in pids))
        self.assertTrue(alive(daemon))
        self.assertTrue(alive(self.other.pid))

    async def test_cancel_before_start_prevents_delayed_model_launch(self):
        state = str(self.directory / 'guard' / 'delayed.json')
        command = 'python3 -c ' + shlex.quote(_GUARD)
        cleanup = await self.env.exec(command + ' cleanup ' + shlex.quote(state))
        self.assertTrue(json.loads(cleanup.stdout)['quiescent'])
        run = await self.env.exec(command + ' run ' + shlex.quote(state) + ' ' + shlex.quote(self.command()))
        self.assertEqual(run.return_code, 130)
        self.assertFalse((self.directory / 'pids.json').exists())

    async def test_cleanup_failure_blocks_next_stage_model_launch(self):
        self.env.fail_cleanup = True
        launches = []
        async def parent_run(agent, instruction, environment, context):
            launches.append(instruction)
            await agent.exec_as_agent(environment, self.command('quick'))
        with patch.object(Codex, 'run', parent_run):
            with self.assertRaises(SafeCodexCleanupError):
                await self.agent.run('stage1', self.env, None)
            with self.assertRaises(SafeCodexCleanupError):
                await self.agent.resume('stage2', self.env, None)
        self.assertEqual(launches, ['stage1'])
        self.assertEqual(self.env.stop_calls, ['main'])
        marker = json.loads((self.agent.logs_dir / 'safe-codex-cleanup-failure.json').read_text())
        self.assertTrue(marker['subsequent_model_launches_blocked'])
        self.assertTrue(alive(self.other.pid))


class LauncherTests(unittest.TestCase):
    def test_safe_agent_uses_codex_provider_and_import_path(self):
        spec = importlib.util.spec_from_file_location('test_run_harbor', Path(__file__).with_name('run_harbor.py'))
        launcher = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(launcher)
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            template = root / 'examples/harbor/codex-gpt-6-astra.toml'
            template.parent.mkdir(parents=True)
            template.write_text('base_url = "https://YOUR-GATEWAY/v1"\n')
            config = SimpleNamespace(base_url='https://gateway.invalid/v1', environment=lambda: {'PYTHONPATH': '/existing'})
            args = ['run_harbor.py', '-a', 'client.harbor_safe_codex:SafeCodex', '-m', 'openai/test-model']
            with patch.object(launcher, 'PROJECT_ROOT', root), patch.object(launcher, 'load_model_config', return_value=config) as load, patch.object(sys, 'argv', args), patch.object(launcher.os, 'execvpe') as execute:
                launcher.main()
            load.assert_called_once_with(provider='openai')
            executable, command, environment = execute.call_args.args
            self.assertEqual(executable, 'harbor')
            self.assertIn('client.harbor_safe_codex:SafeCodex', command)
            self.assertEqual(environment['PYTHONPATH'], str(root) + os.pathsep + '/existing')
            self.assertEqual(environment['PYTHON_DOTENV_DISABLED'], '1')


if __name__ == '__main__':
    unittest.main()
