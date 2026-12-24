"""Exercise the VS Code downloader without network access or a real package."""

import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest


FETCH_SCRIPT = Path(__file__).resolve().parents[1] / "runtime/fetch-vscode.sh"
PAYLOAD = b"verified-vscode-package"

CURL_MOCK = r'''
import json, os, signal, sys
from pathlib import Path

root = Path(os.environ["FETCH_TEST_ROOT"])
args = sys.argv[1:]
assert args[args.index("-C") + 1] == "-"
assert args[args.index("--connect-timeout") + 1] == "20"
assert args[args.index("--max-time") + 1] == "240"
output = Path(args[args.index("-o") + 1])
assert output.name.startswith("code.deb.download.")
assert not (root / "code.deb").exists()
calls_path = root / "calls.json"
calls = json.loads(calls_path.read_text()) if calls_path.exists() else []
calls.append({"output": str(output), "before": output.stat().st_size})
calls_path.write_text(json.dumps(calls))
attempt = len(calls)
scenario = os.environ["FETCH_TEST_SCENARIO"]
payload = b"verified-vscode-package"

if scenario.startswith("resume-"):
    if attempt == 1:
        output.write_bytes(payload[:8])
        sys.exit(int(scenario.split("-")[1]))
    assert output.read_bytes() == payload[:8]
    with output.open("ab") as stream:
        stream.write(payload[8:])
elif scenario.startswith("range-"):
    if attempt == 1:
        output.write_bytes(payload[:8])
        sys.exit(18)
    if attempt == 2:
        assert output.read_bytes() == payload[:8]
        sys.exit(int(scenario.split("-")[1]))
    assert output.read_bytes() == b""
    output.write_bytes(payload)
elif scenario == "always-fail":
    output.write_bytes(payload[:8])
    sys.exit(28)
elif scenario == "mismatch":
    output.write_bytes(b"wrong-package")
elif scenario == "signal":
    output.write_bytes(payload[:8])
    os.kill(os.getppid(), signal.SIGTERM)
else:
    raise AssertionError(scenario)
'''

SHA_MOCK = r'''
import hashlib, os, sys
from pathlib import Path

root = Path(os.environ["FETCH_TEST_ROOT"])
assert not (root / "code.deb").exists(), "published before checksum verification"
target = Path(sys.argv[1])
print(hashlib.sha256(target.read_bytes()).hexdigest() + "  " + str(target))
'''


class DownloadTests(unittest.TestCase):
    def run_download(self, scenario, existing=None, dangling_symlink=False):
        import hashlib

        temp = tempfile.TemporaryDirectory(prefix="cua-fetch-test-")
        self.addCleanup(temp.cleanup)
        root = Path(temp.name)
        shutil.copyfile(FETCH_SCRIPT, root / "fetch-vscode.sh")
        (root / "vscode-package.sh").write_text(
            "arch=arm64\nvscode_platform=linux-deb-arm64\nexpected="
            + hashlib.sha256(PAYLOAD).hexdigest()
            + "\n"
        )
        binaries = root / "bin"
        binaries.mkdir()
        for name, source in (("curl", CURL_MOCK), ("sha256sum", SHA_MOCK)):
            path = binaries / name
            path.write_text("#!" + sys.executable + "\n" + source)
            path.chmod(0o755)
        (binaries / "sleep").write_text("#!/bin/sh\nexit 0\n")
        (binaries / "sleep").chmod(0o755)
        if existing is not None:
            (root / "code.deb").write_bytes(existing)
        if dangling_symlink:
            (root / "code.deb").symlink_to(root / "missing.deb")
        result = subprocess.run(
            ["sh", str(root / "fetch-vscode.sh")],
            env={
                **os.environ,
                "PATH": str(binaries) + os.pathsep + os.defpath,
                "FETCH_TEST_ROOT": str(root),
                "FETCH_TEST_SCENARIO": scenario,
            },
            capture_output=True,
            text=True,
            timeout=10,
        )
        calls_path = root / "calls.json"
        calls = json.loads(calls_path.read_text()) if calls_path.exists() else []
        self.assertEqual(list(root.glob("code.deb.download.*")), [])
        return root, result, calls

    def test_partial_transfers_resume_and_publish_only_verified_bytes(self):
        for error in (18, 28):
            with self.subTest(curl_error=error):
                root, result, calls = self.run_download("resume-" + str(error))
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual((root / "code.deb").read_bytes(), PAYLOAD)
                self.assertEqual([call["before"] for call in calls], [0, 8])
                self.assertEqual(len({call["output"] for call in calls}), 1)

    def test_range_rejection_restarts_own_temporary_file(self):
        for error in (33, 36):
            with self.subTest(curl_error=error):
                root, result, calls = self.run_download("range-" + str(error))
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual((root / "code.deb").read_bytes(), PAYLOAD)
                self.assertEqual([call["before"] for call in calls], [0, 8, 0])

    def test_permanent_failure_is_bounded_and_cleans_partial_file(self):
        root, result, calls = self.run_download("always-fail")
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(len(calls), 5)
        self.assertFalse((root / "code.deb").exists())

    def test_hash_mismatch_does_not_publish(self):
        root, result, calls = self.run_download("mismatch")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("SHA-256 mismatch", result.stderr)
        self.assertEqual(len(calls), 1)
        self.assertFalse((root / "code.deb").exists())

    def test_existing_package_is_untouched_and_download_is_not_started(self):
        root, result, calls = self.run_download("mismatch", existing=b"keep-me")
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(calls, [])
        self.assertEqual((root / "code.deb").read_bytes(), b"keep-me")

    def test_existing_dangling_symlink_is_also_rejected(self):
        root, result, calls = self.run_download("mismatch", dangling_symlink=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(calls, [])
        self.assertTrue((root / "code.deb").is_symlink())

    def test_interruption_cleans_partial_file(self):
        root, result, calls = self.run_download("signal")
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(len(calls), 1)
        self.assertFalse((root / "code.deb").exists())


if __name__ == "__main__":
    unittest.main()
