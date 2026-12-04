# /// script
# requires-python = ">=3.11"
# dependencies = ["mcp>=1.26,<2"]
# ///
"""Call a YouTube Video MCP server from the command line."""

import argparse
import asyncio
import base64
import json
from pathlib import Path
import shutil
import sys
import tempfile
import time

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from mcp.types import AudioContent, CallToolResult, ImageContent

MEDIA_SUFFIXES = {"image/jpeg": ".jpg", "image/png": ".png", "audio/wav": ".wav"}


def parse_arguments(value: str) -> dict:
    try:
        arguments = json.loads(value)
    except ValueError as error:
        raise argparse.ArgumentTypeError(f"Invalid argument JSON. {error}") from error
    if not isinstance(arguments, dict):
        raise argparse.ArgumentTypeError("Tool arguments must be a JSON object.")
    return arguments


def read_batch(path: Path) -> list[tuple[str, dict]]:
    jobs = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(jobs, list) or not jobs:
        raise ValueError("The batch file must contain a nonempty JSON array.")
    result = []
    for job in jobs:
        if not isinstance(job, dict) or not isinstance(job.get("tool"), str) or not job["tool"]:
            raise ValueError("Each batch item must contain a tool name.")
        arguments = job.get("arguments", {})
        if not isinstance(arguments, dict):
            raise ValueError("Tool arguments must be a JSON object.")
        result.append((job["tool"], arguments))
    return result


def display_result(response: CallToolResult, output_dir: Path | None) -> tuple[dict, list[int]]:
    content = []
    media_bytes = []
    directory = None
    for block in response.content:
        if isinstance(block, (ImageContent, AudioContent)):
            data = base64.b64decode(block.data, validate=True)
            media_bytes.append(len(data))
            item = {"type": block.type, "mime_type": block.mimeType, "bytes": len(data)}
            if output_dir is not None:
                if directory is None:
                    output_dir.mkdir(parents=True, exist_ok=True)
                    directory = Path(tempfile.mkdtemp(prefix="request-", dir=output_dir))
                suffix = MEDIA_SUFFIXES.get(block.mimeType, ".bin")
                path = directory / f"{len(media_bytes):02d}{suffix}"
                path.write_bytes(data)
                item["path"] = str(path)
            content.append(item)
        elif response.structuredContent is None or block.type != "text":
            content.append(block.model_dump(mode="json", exclude_none=True))
    result = {"error": bool(response.isError)}
    if response.structuredContent is not None:
        result["result"] = response.structuredContent
    if content:
        result["content"] = content
    return result, media_bytes


async def run(
    transport: StdioServerParameters,
    jobs: list[tuple[str, dict]],
    output_dir: Path | None,
    log: Path | None,
) -> tuple[object, bool]:
    async with stdio_client(transport) as streams:
        async with ClientSession(*streams) as session:
            await session.initialize()
            if not jobs:
                tools = []
                cursor = None
                while True:
                    page = await session.list_tools(cursor=cursor)
                    tools.extend(
                        tool.model_dump(mode="json", exclude_none=True) for tool in page.tools
                    )
                    cursor = page.nextCursor
                    if not cursor:
                        return {"tools": tools}, True

            results = []
            for name, arguments in jobs:
                started = time.monotonic()
                response = await session.call_tool(name, arguments)
                elapsed = round(time.monotonic() - started, 3)
                result, media_bytes = display_result(response, output_dir)
                results.append(dict(result, tool=name))
                if log is not None:
                    log.parent.mkdir(parents=True, exist_ok=True)
                    record = {
                        "tool": name,
                        "arguments": arguments,
                        "error": result["error"],
                        "seconds": elapsed,
                        "response_bytes": len(response.model_dump_json().encode("utf-8")),
                        "media_bytes": media_bytes,
                    }
                    with log.open("a", encoding="utf-8") as file:
                        file.write(json.dumps(record, ensure_ascii=False) + "\n")
            return results, not any(result["error"] for result in results)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group()
    source.add_argument("--server", metavar="PATH", help="Path to the installed server")
    source.add_argument("--docker-image", metavar="IMAGE", help="Name of the local Docker image")
    parser.add_argument("--output-dir", type=Path, help="Directory for image and audio files")
    parser.add_argument("--log", type=Path, help="File for the request log in JSON Lines format")
    commands = parser.add_subparsers(dest="action", required=True)
    commands.add_parser("tools", help="Show the tool schemas")
    call = commands.add_parser("call", help="Send one tool request")
    call.add_argument("tool", help="Tool name")
    call.add_argument(
        "arguments", nargs="?", type=parse_arguments, default="{}", help="JSON object"
    )
    batch = commands.add_parser("batch", help="Send requests from a JSON file in one session")
    batch.add_argument("file", type=Path, help="Path to the batch file")
    args = parser.parse_args()

    if args.docker_image:
        transport = StdioServerParameters(
            command="docker", args=["run", "--rm", "-i", args.docker_image]
        )
    else:
        command = (
            str(Path(args.server).resolve()) if args.server else shutil.which("youtube-video-mcp")
        )
        if not command:
            parser.error("Use --server or --docker-image, or put youtube-video-mcp on PATH.")
        transport = StdioServerParameters(command=command)

    try:
        jobs = []
        if args.action == "call":
            jobs = [(args.tool, args.arguments)]
        elif args.action == "batch":
            jobs = read_batch(args.file)
        result, success = asyncio.run(run(transport, jobs, args.output_dir, args.log))
    except (OSError, ValueError, ExceptionGroup) as error:
        while isinstance(error, ExceptionGroup) and len(error.exceptions) == 1:
            error = error.exceptions[0]
        print(f"Request failed. {error}", file=sys.stderr)
        raise SystemExit(1) from None

    if args.action == "call":
        result = result[0]
    print(json.dumps(result, indent=2, ensure_ascii=False))
    raise SystemExit(0 if success else 1)


if __name__ == "__main__":
    main()
