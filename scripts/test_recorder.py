#!/usr/bin/env python3
"""Recorder control/validation tests; actual X11/video checks run in the container."""

import argparse
import hashlib
import importlib.util
import json
import os
import signal
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock


spec = importlib.util.spec_from_file_location("recorder", Path(__file__).resolve().parents[1] / "runtime" / "recorder.py")
recorder = importlib.util.module_from_spec(spec)
spec.loader.exec_module(recorder)


class RecorderTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.directory = Path(self.temporary.name)

    def tearDown(self):
        self.temporary.cleanup()

    def test_completed_stop_is_idempotent_and_does_not_signal(self):
        state = {"status": "completed", "video": {"file": "video.mp4"}}
        recorder.save_metadata(self.directory, state)
        with mock.patch.object(recorder, "signal_worker") as send:
            self.assertEqual(recorder.stop(self.directory, 1), state)
            send.assert_not_called()

    def test_stale_process_state_is_not_reported_as_recording(self):
        recorder.save_metadata(self.directory, {"status": "recording", "worker": {"pid": 987654321}})
        self.assertEqual(recorder.status(self.directory)["status"], "orphaned")
        with mock.patch.object(recorder, "signal_worker") as send:
            with self.assertRaisesRegex(RuntimeError, "not running"):
                recorder.stop(self.directory, 1)
            send.assert_not_called()

    def test_identity_mismatch_cannot_signal_an_unrelated_process(self):
        with mock.patch.object(os, "pidfd_open", return_value=123, create=True), \
             mock.patch.object(os, "close") as close, \
             mock.patch.object(recorder, "owns_worker", return_value=False), \
             mock.patch.object(signal, "pidfd_send_signal", create=True) as send:
            with self.assertRaisesRegex(RuntimeError, "identity mismatch"):
                recorder.signal_worker({"worker": {"pid": 42}})
            send.assert_not_called()
            close.assert_called_once_with(123)

    @unittest.skipUnless(Path("/proc/self/stat").exists(), "Linux process identities")
    def test_own_pid_without_recorder_token_is_not_a_recorder(self):
        state = {"worker": recorder.process_identity(os.getpid()), "session_id": "not-in-process-argv"}
        self.assertFalse(recorder.owns_worker(state))

    def test_existing_directory_is_never_overwritten(self):
        sentinel = self.directory / "video.mp4"
        sentinel.write_bytes(b"existing recording")
        args = argparse.Namespace(output_dir=self.directory, fps=12, width=1280, height=800, max_duration=10, display=":104")
        with mock.patch.object(recorder.sys, "platform", "linux"), \
             mock.patch.object(os, "pidfd_open", create=True), \
             mock.patch.object(signal, "pidfd_send_signal", create=True), \
             mock.patch.object(recorder.shutil, "which", side_effect=lambda name: "/usr/bin/" + name), \
             mock.patch.object(subprocess, "Popen") as launch:
            with self.assertRaises(FileExistsError):
                recorder.start(args)
            launch.assert_not_called()
        self.assertEqual(sentinel.read_bytes(), b"existing recording")

    def test_mark_requires_live_recording_and_records_elapsed_time(self):
        state = {"status": "recording", "session_id": "abc", "capture_started_monotonic": 10}
        (self.directory / "chapters.jsonl").touch()
        with mock.patch.object(recorder, "status", return_value=state), mock.patch.object(recorder.time, "monotonic", return_value=12.5):
            chapter = recorder.mark(self.directory, "浏览器检查")["chapter"]
        self.assertEqual(chapter["elapsed_seconds"], 2.5)
        self.assertEqual(json.loads((self.directory / "chapters.jsonl").read_text()), chapter)
        with mock.patch.object(recorder, "status", return_value={"status": "completed"}):
            with self.assertRaisesRegex(RuntimeError, "only be added while recording"):
                recorder.mark(self.directory, "late")

    def test_media_validation_uses_probe_duration_and_file_hash(self):
        # Mock only the probe boundary; this is not a generated video fixture.
        payload = b"unit test bytes"
        (self.directory / "video.mp4").write_bytes(payload)
        probe = {"streams": [{"codec_type": "video", "codec_name": "h264", "pix_fmt": "yuv420p",
                              "duration": "4.25", "avg_frame_rate": "12/1", "nb_frames": "51",
                              "width": 1280, "height": 800}]}
        result = subprocess.CompletedProcess([], 0, stdout=json.dumps(probe))
        with mock.patch.object(subprocess, "run", return_value=result):
            video = recorder.inspect_video(self.directory, "ffprobe")
        self.assertEqual(video["duration_seconds"], 4.25)
        self.assertEqual(video["frame_count"], 51)
        self.assertEqual(video["sha256"], hashlib.sha256(payload).hexdigest())
        probe["streams"][0]["nb_frames"] = "0"
        result.stdout = json.dumps(probe)
        with mock.patch.object(subprocess, "run", return_value=result):
            with self.assertRaisesRegex(RuntimeError, "no valid duration"):
                recorder.inspect_video(self.directory, "ffprobe")


if __name__ == "__main__":
    unittest.main()
