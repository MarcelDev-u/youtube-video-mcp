# Docker

The container runs the stdio server as an unprivileged user. Build the image from the project directory.

```sh
docker build -t youtube-video-mcp:0.3.0 .
```

Add the server to your MCP client. Docker creates the named volume for the cache when it starts the container.

```json
{
  "mcpServers": {
    "youtube-video": {
      "command": "docker",
      "args": [
        "run",
        "--rm",
        "-i",
        "--mount",
        "type=volume,source=youtube-mcp-cache,target=/home/mcp/.cache",
        "youtube-video-mcp:0.3.0"
      ]
    }
  }
}
```

Run the stdio check from a checkout with the Python dependencies installed.

```sh
uv run --no-sync python scripts/smoke_test.py --docker-image youtube-video-mcp:0.3.0
```
