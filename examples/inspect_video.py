"""Read metadata and optionally save a frame using only the MCP server."""

import argparse
import asyncio
import base64
import json
from pathlib import Path
import shutil

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from mcp.types import ImageContent


async def inspect_video(command: str, video: str, frame: float | None, output: Path) -> None:
    params = StdioServerParameters(command=command)
    async with stdio_client(params) as streams:
        async with ClientSession(*streams) as session:
            await session.initialize()
            response = await session.call_tool("video_info", {"video": video})
            if response.isError or response.structuredContent is None:
                raise RuntimeError(response.content)
            info = response.structuredContent
            print(
                json.dumps({key: info[key] for key in ("title", "duration", "chapters")}, indent=2)
            )

            if frame is not None:
                response = await session.call_tool("get_frames", {"video": video, "times": [frame]})
                image = next(
                    (block for block in response.content if isinstance(block, ImageContent)), None
                )
                if response.isError or image is None:
                    raise RuntimeError(response.content)
                output.write_bytes(base64.b64decode(image.data, validate=True))
                print(f"Saved {output}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("video", help="YouTube URL or 11-character video ID")
    parser.add_argument("--frame", type=float, help="Frame timestamp in seconds")
    parser.add_argument("--output", type=Path, default=Path("frame.jpg"))
    args = parser.parse_args()
    command = shutil.which("youtube-video-mcp")
    if command is None:
        parser.error("Install youtube-video-mcp or run this example with uv run.")
    asyncio.run(inspect_video(command, args.video, args.frame, args.output))


if __name__ == "__main__":
    main()
