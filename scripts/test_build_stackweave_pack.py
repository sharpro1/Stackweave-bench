#!/usr/bin/env python3
"""Regression tests for the StackWeave pack exporter and validator; run with Python 3.11+ from scripts/."""

import shutil
import subprocess
import tempfile
import tomllib
import unittest
from pathlib import Path

import build_stackweave_pack as pack
from validate_stackweave_pack import validate_pack


DOCKERFILE = """\
ARG BASE_IMAGE=cua-evolution:agent
ARG NODE_IMAGE=node:22-bookworm-slim
FROM ${NODE_IMAGE} AS node
FROM ${BASE_IMAGE}
USER root
COPY --from=node /usr/local/bin/node /usr/local/bin/node
USER desktop
ENTRYPOINT ["/bin/sh", "/app/harbor-gui-entrypoint.sh"]
"""
TASK_TOML = """\
schema_version = "1.4"

[verifier]
timeout_sec = 600.0
environment_mode = "separate"

[agent]
user = "desktop"

[environment]
build_timeout_sec = 900.0

[[steps]]
name = "s1"

[steps.healthcheck]
command = "python3 /opt/cua/cua_trajectory.py start --step s1 --prune-finalized >/dev/null 2>&1; true"

[[steps.verifier.collect]]
command = "python3 /opt/cua/cua_trajectory.py stop"
user = "desktop"
"""


class TransformTests(unittest.TestCase):
    def test_dockerfile_inlines_desktop_stages_and_keeps_global_args_first(self):
        text = pack.portable_dockerfile(DOCKERFILE, "fixture")
        self.assertNotIn("BASE_IMAGE", text)
        self.assertTrue(text.startswith("ARG NODE_IMAGE=node:22-bookworm-slim\n"))
        froms = [line for line in text.splitlines() if line.startswith("FROM ")]
        self.assertEqual(froms[:2], ["FROM debian:bookworm-slim AS cua-desktop", "FROM cua-desktop AS cua-evolution"])
        self.assertEqual(froms[-1], "FROM cua-evolution")
        self.assertTrue(text.rstrip().endswith('ENTRYPOINT ["/bin/sh", "/app/harbor-gui-entrypoint.sh"]'))

    def test_dockerfile_without_local_base_is_rejected(self):
        with self.assertRaises(ValueError):
            pack.portable_dockerfile("FROM debian:bookworm-slim\n", "fixture")

    def test_entrypoint_drops_before_starting_anything(self):
        text = pack.patch_entrypoint("#!/bin/sh\nset -eu\nXvfb :1 &\n", "fixture")
        self.assertLess(text.index("cua-as-desktop"), text.index("Xvfb"))
        with self.assertRaises(ValueError):
            pack.patch_entrypoint("#!/bin/bash\nXvfb :1 &\n", "fixture")

    def test_task_toml_patch(self):
        config = tomllib.loads(pack.patch_task_toml(TASK_TOML, "fixture"))
        self.assertEqual(config["verifier"]["user"], "desktop")
        self.assertEqual(config["verifier"]["environment_mode"], "separate")
        self.assertEqual(config["environment"]["build_timeout_sec"], pack.MIN_BUILD_TIMEOUT_SEC)
        self.assertTrue(config["steps"][0]["healthcheck"]["command"].startswith("/usr/local/bin/cua-as-desktop python3"))

    def test_task_toml_with_verifier_user_is_rejected(self):
        with self.assertRaises(ValueError):
            pack.patch_task_toml(TASK_TOML.replace('[verifier]\n', '[verifier]\nuser = "root"\n'), "fixture")


class HelperTests(unittest.TestCase):
    def test_non_root_runs_command_unchanged(self):
        helper = pack.ROOT / "runtime/cua-as-desktop.sh"
        if not Path("/usr/bin/id").exists() or subprocess.run(["/usr/bin/id", "-u"], capture_output=True, text=True).stdout.strip() == "0":
            self.skipTest("needs /usr/bin/id and a non-root user")
        result = subprocess.run(["sh", str(helper), "sh", "-c", "echo ok:$HOME"], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.strip(), f"ok:{Path.home()}")


class ValidatorTests(unittest.TestCase):
    """Export one real source task (the smallest) and break it in ways the validator must catch."""

    @classmethod
    def setUpClass(cls):
        cls.temporary = tempfile.TemporaryDirectory()
        cls.base = Path(cls.temporary.name) / "base"
        task = "cua-evo-game2048-001"
        if not (pack.SOURCE_TASKS / task).is_dir():
            cls.temporary.cleanup()
            raise unittest.SkipTest(f"fixture task {task} is not in {pack.SOURCE_TASKS} (tasks are published separately)")
        pack.copy_task(pack.SOURCE_TASKS / task, cls.base / "tasks" / task)
        (cls.base / "README.md").write_text("fixture\n")
        (cls.base / "MANIFEST.json").write_text(f'{{"tasks": ["{task}"]}}\n')
        cls.task = task

    @classmethod
    def tearDownClass(cls):
        cls.temporary.cleanup()

    def setUp(self):
        self.root = Path(tempfile.mkdtemp(dir=self.temporary.name))
        shutil.copytree(self.base, self.root, dirs_exist_ok=True)
        self.task_dir = self.root / "tasks" / self.task

    def test_exported_task_passes(self):
        result = validate_pack(self.root)
        self.assertEqual(result["errors"], [])
        self.assertEqual(result["ready_summary"], "1/1")

    def test_compose_file_rejected(self):
        (self.task_dir / "environment/docker-compose.yaml").write_text("services: {}\n")
        self.assertTrue(any("Compose" in e for e in validate_pack(self.root)["errors"]))

    def test_local_base_image_rejected(self):
        dockerfile = self.task_dir / "environment/Dockerfile"
        dockerfile.write_text(dockerfile.read_text().replace("FROM cua-evolution\n", "FROM cua-evolution:agent\n"))
        self.assertTrue(any("local" in e for e in validate_pack(self.root)["errors"]))

    def test_entrypoint_without_drop_rejected(self):
        entrypoint = self.task_dir / "environment/harbor-gui-entrypoint.sh"
        entrypoint.write_text(entrypoint.read_text().replace("exec /usr/local/bin/cua-as-desktop", "exec"))
        self.assertTrue(any("switch to desktop" in e for e in validate_pack(self.root)["errors"]))

    def test_root_verifier_rejected(self):
        config = self.task_dir / "task.toml"
        text = config.read_text()
        verifier = text.index("\n[verifier]\n")
        user = text.index('user = "desktop"\n', verifier)
        config.write_text(text[:user] + text[user + len('user = "desktop"\n'):])
        errors = validate_pack(self.root)["errors"]
        self.assertTrue(any("[verifier] user" in e for e in errors), errors)

    def test_step_healthcheck_without_helper_rejected(self):
        config = self.task_dir / "task.toml"
        config.write_text(config.read_text().replace("/usr/local/bin/cua-as-desktop python3", "python3"))
        self.assertTrue(any("healthcheck starts the recorder" in e for e in validate_pack(self.root)["errors"]))

    def test_missing_step_test_rejected(self):
        next(self.task_dir.glob("steps/*/tests/test.sh")).unlink()
        self.assertTrue(any("tests/test.sh missing" in e for e in validate_pack(self.root)["errors"]))


if __name__ == "__main__":
    unittest.main()
