#!/usr/bin/env python3
"""Small regression suite; run with Python 3.11+ from any directory."""

import hashlib
import tempfile
import unittest
from pathlib import Path

from validate_harbor_pack import GAME_ID, IMPORTED, TASK_IDS, validate_pack


class ValidateHarborPackTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.write("README.md", "Example pack\n")
        self.write("tools/import_cuaswe.py", "# fixture\n")
        for task_id in TASK_IDS:
            prefix = f"tasks/{task_id}/"
            self.write(prefix + "instruction.md", "Fix the app.\n")
            self.write(prefix + "task.toml", 'version = "1.0"\n[environment]\ncpus = 1\n')
            self.write(prefix + "environment/Dockerfile", 'FROM debian:bookworm-slim\nCOPY app.py /app/app.py\n')
            self.write(prefix + "environment/app.py", "print('app')\n")
            self.write(prefix + "solution/solve.sh", "#!/bin/sh\ntrue\n")
            self.write(prefix + "tests/test.sh", "#!/bin/sh\nprintf '0\\n' > /logs/verifier/reward.txt\n")
        for relative in IMPORTED:
            path = self.root / "tasks" / GAME_ID / relative
            if relative in {"environment/game", "tests/verifier"}:
                path.mkdir(parents=True)
            elif not path.exists():
                self.write(f"tasks/{GAME_ID}/{relative}", "fixture\n")

    def write(self, relative, content):
        path = self.root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content)

    def test_complete_pack_ready(self):
        result = validate_pack(self.root)
        self.assertEqual(result["errors"], [])
        self.assertEqual(result["ready_summary"], "3/3")
        self.assertEqual(result["status"], "passed")

    def test_missing_game_fails_strict_and_remains_incomplete_when_allowed(self):
        (self.root / "tasks" / GAME_ID / "instruction.md").unlink()
        strict = validate_pack(self.root)
        self.assertTrue(strict["errors"])
        self.assertEqual(strict["status"], "failed")
        allowed = validate_pack(self.root, allow_unimported=True)
        self.assertEqual(allowed["errors"], [])
        self.assertEqual(allowed["status"], "incomplete")
        self.assertEqual(allowed["ready_summary"], "2/3")

    def test_compose_rejected_even_when_game_import_is_allowed(self):
        self.write(f"tasks/{TASK_IDS[0]}/environment/docker-compose.yaml", "services: {}\n")
        result = validate_pack(self.root, allow_unimported=True)
        self.assertTrue(any("Compose files are forbidden" in error for error in result["errors"]))

    def test_copy_outside_environment_rejected(self):
        self.write(f"tasks/{TASK_IDS[0]}/environment/Dockerfile", "FROM debian:bookworm-slim\nCOPY ../solution /leaked\n")
        result = validate_pack(self.root)
        self.assertTrue(any("source escapes environment" in error for error in result["errors"]))

    def test_allow_unimported_does_not_hide_missing_runtime_sources(self):
        (self.root / "tasks" / GAME_ID / "instruction.md").unlink()
        self.write(f"tasks/{GAME_ID}/environment/Dockerfile", "FROM debian:bookworm-slim\nCOPY absent-runtime.py /app/\n")
        result = validate_pack(self.root, allow_unimported=True)
        self.assertTrue(any("missing COPY/ADD source" in error for error in result["errors"]))

    def test_local_base_dependency_rejected(self):
        self.write(f"tasks/{TASK_IDS[0]}/environment/Dockerfile", "ARG BASE_IMAGE=cua-handoff:agent\nFROM ${BASE_IMAGE}\n")
        result = validate_pack(self.root)
        self.assertTrue(any("local-only FROM" in error for error in result["errors"]))

    def test_local_registry_dependency_rejected(self):
        self.write(f"tasks/{TASK_IDS[0]}/environment/Dockerfile", "FROM localhost:5000/cua:agent\n")
        result = validate_pack(self.root)
        self.assertTrue(any("local-only FROM" in error for error in result["errors"]))

    def test_imported_file_replaced_with_directory_is_incomplete(self):
        path = self.root / "tasks" / GAME_ID / "environment/private/parity_service.py"
        path.unlink()
        path.mkdir()
        result = validate_pack(self.root)
        self.assertTrue(result["errors"])
        self.assertEqual(result["ready_summary"], "2/3")

    def test_checksum_corruption_rejected(self):
        digest = hashlib.sha256((self.root / "README.md").read_bytes()).hexdigest()
        self.write("SHA256SUMS", f"{digest}  README.md\n")
        self.write("README.md", "changed\n")
        result = validate_pack(self.root)
        self.assertTrue(any("SHA256 mismatch" in error for error in result["errors"]))


if __name__ == "__main__":
    unittest.main()
