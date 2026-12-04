# Runner

The runner sends requests to a YouTube Video MCP server. It writes one JSON result to standard output. Server messages go to standard error.

## Installed command

Install the package. Run these commands from the project directory.

```sh
uv run --no-sync youtube-video tools
uv run --no-sync youtube-video call video_info '{"video":"jNQXAC9IVRw"}'
```

The runner uses `youtube-video-mcp` from your PATH. To select a different installation, use `--server PATH`.

## Standalone file

The release contains `youtube-video.py`. Use uv to start the file. Give it the path to your MCP server executable.

```sh
uv run --script youtube-video.py --server /path/to/youtube-video-mcp tools
```

For a server in Docker, use the image name instead of the executable path.

```sh
uv run --script youtube-video.py --docker-image youtube-video-mcp:0.3.0 tools
```

## Repeat the tool requests

The [batch file](../examples/requests.json) contains three requests. It reads a transcript range, finds caption passages, and gets a storyboard.

Run the batch from the project directory. Put the media files in `out/` and write the request log to `out/requests.jsonl`.

```sh
uv run --no-sync youtube-video --output-dir out --log out/requests.jsonl \
  batch examples/requests.json
```

To send one request, use `call` with the tool name and a JSON object.

```sh
uv run --no-sync youtube-video --output-dir out call storyboard \
  '{"video":"jNQXAC9IVRw","start":1,"end":17,"count":6}'
```

Each log line gives the tool name, arguments, elapsed time, response size, and media sizes. Each request puts its media files in a separate directory. A tool error stays in the output, and the runner continues the batch. The runner exits with status 1 if a request fails.

YouTube can limit caption requests. Use `get_audio` to get an audio clip.
