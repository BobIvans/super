from __future__ import annotations

import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from super_capabilities.context_unit import ContextUnitError
from super_capabilities.media import FFmpegMediaAdapter, MediaJob, MediaOperation


@unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"), "ffmpeg/ffprobe not installed")
class FFmpegMediaAdapterTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.adapter = FFmpegMediaAdapter()
        self.source = self.root / "source.mp4"
        command = [
            shutil.which("ffmpeg"), "-hide_banner", "-loglevel", "error", "-y",
            "-f", "lavfi", "-i", "testsrc=size=320x240:rate=12:duration=1",
            "-f", "lavfi", "-i", "sine=frequency=440:duration=1",
            "-shortest", "-c:v", "mpeg4", "-c:a", "aac", str(self.source),
        ]
        subprocess.run(command, check=True, capture_output=True, timeout=30)

    def tearDown(self) -> None:
        self.temp.cleanup()

    def test_video_to_vertical_video(self) -> None:
        receipt = self.adapter.run(MediaJob(self.root, "source.mp4", "vertical.mp4", MediaOperation.VERTICAL_9_16))
        self.assertEqual(receipt.status, "PASS")
        self.assertGreater(receipt.output_bytes, 0)
        self.assertEqual(len(receipt.output_sha256), 64)

    def test_video_audio_extraction(self) -> None:
        receipt = self.adapter.run(MediaJob(self.root, "source.mp4", "audio.wav", MediaOperation.EXTRACT_AUDIO_WAV))
        self.assertEqual(receipt.status, "PASS")
        self.assertTrue((self.root / "audio.wav").is_file())

    def test_trim_requires_valid_range(self) -> None:
        with self.assertRaises(ContextUnitError):
            MediaJob(self.root, "source.mp4", "clip.mp4", MediaOperation.TRIM, 5, 2)

    def test_output_is_not_overwritten_without_explicit_flag(self) -> None:
        (self.root / "existing.mp4").write_bytes(b"keep")
        with self.assertRaises(ContextUnitError):
            self.adapter.run(MediaJob(self.root, "source.mp4", "existing.mp4", MediaOperation.TRANSCODE_MP4))
        self.assertEqual((self.root / "existing.mp4").read_bytes(), b"keep")


if __name__ == "__main__":
    unittest.main()
