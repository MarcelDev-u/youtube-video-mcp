import base64
import json
from pathlib import Path
import tempfile
import unittest

from mcp.types import AudioContent, CallToolResult, ImageContent, TextContent

from youtube_mcp.runner import display_result, read_batch


class RunnerTests(unittest.TestCase):
    def test_batch_keeps_request_order(self):
        requests = [
            {"tool": "video_info", "arguments": {"video": "jNQXAC9IVRw"}},
            {"tool": "check_youtube_access"},
        ]
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "requests.json"
            path.write_text(json.dumps(requests), encoding="utf-8")
            self.assertEqual(
                read_batch(path),
                [("video_info", {"video": "jNQXAC9IVRw"}), ("check_youtube_access", {})],
            )
            path.write_text('[{"tool":"video_info","arguments":[]}]', encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "JSON object"):
                read_batch(path)

    def test_media_are_saved_once_and_paths_do_not_collide(self):
        content = [
            TextContent(type="text", text="Frame at 9s"),
            ImageContent(
                type="image",
                data=base64.b64encode(b"image bytes").decode("ascii"),
                mimeType="image/jpeg",
            ),
            AudioContent(
                type="audio",
                data=base64.b64encode(b"sound bytes").decode("ascii"),
                mimeType="audio/wav",
            ),
        ]
        response = CallToolResult(content=content)
        with tempfile.TemporaryDirectory() as directory:
            first, sizes = display_result(response, Path(directory))
            second, _ = display_result(response, Path(directory))
            files = [Path(block["path"]) for block in first["content"][1:]]
            self.assertEqual([path.suffix for path in files], [".jpg", ".wav"])
            self.assertEqual(
                [path.read_bytes() for path in files], [b"image bytes", b"sound bytes"]
            )
            self.assertNotEqual(first["content"][1]["path"], second["content"][1]["path"])
        self.assertEqual(sizes, [11, 11])
        self.assertNotIn("data", first["content"][1])

    def test_structured_result_does_not_repeat_text(self):
        response = CallToolResult(
            content=[TextContent(type="text", text='{"title":"Example"}')],
            structuredContent={"title": "Example"},
        )
        self.assertEqual(
            display_result(response, None), ({"error": False, "result": {"title": "Example"}}, [])
        )
