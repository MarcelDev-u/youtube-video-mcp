"""Verify an installed YouTube Video MCP launcher over its actual stdio transport."""

import argparse
import asyncio
import json
from pathlib import Path
import shutil

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

TOOLS = set("""
search_videos video_info video_infos search_channels find_creators channel_info
channel_infos channel_videos channel_playlists search_playlists playlist_videos
locate_evidence find_quotes search_transcript get_transcript storyboard scan_video
inspect_moments get_frames get_audio check_youtube_access
""".split())


async def smoke_test(params: StdioServerParameters, live: bool) -> None:
    async with stdio_client(params) as streams:
        async with ClientSession(*streams) as session:
            await session.initialize()
            tools = {item.name for item in (await session.list_tools()).tools}
            if tools != TOOLS:
                raise RuntimeError(
                    f"Unexpected tool inventory. Missing {TOOLS - tools}, extra {tools - TOOLS}."
                )
            rejected = await session.call_tool(
                "video_info", {"video": "https://example.invalid/video"}
            )
            if not rejected.isError:
                raise RuntimeError("The server accepted a non-YouTube URL.")
            print(f"PASS stdio handshake, {len(tools)} tools, invalid URL rejected")

            if live:
                result = await session.call_tool("check_youtube_access", {"check_media": True})
                print(json.dumps(result.structuredContent, indent=2))
                status = result.structuredContent or {}
                if result.isError or not status.get("metadata", {}).get("available"):
                    raise RuntimeError("The live metadata probe failed.")
                if not status.get("video_stream", {}).get("available"):
                    raise RuntimeError("The live media probe failed.")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    transport = parser.add_mutually_exclusive_group()
    transport.add_argument("--command", help="Path to the installed server launcher")
    transport.add_argument("--docker-image", help="Run the server from this local Docker image")
    parser.add_argument(
        "--live", action="store_true", help="Probe public YouTube metadata, captions, and video"
    )
    args = parser.parse_args()
    if args.docker_image:
        params = StdioServerParameters(
            command="docker", args=["run", "--rm", "-i", args.docker_image]
        )
    else:
        command = (
            str(Path(args.command).resolve()) if args.command else shutil.which("youtube-video-mcp")
        )
        if not command:
            parser.error("Pass --command or put youtube-video-mcp on PATH.")
        params = StdioServerParameters(command=command)
    asyncio.run(smoke_test(params, args.live))


if __name__ == "__main__":
    main()
