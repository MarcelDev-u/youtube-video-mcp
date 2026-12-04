# Connect an MCP client

Add this stdio configuration to your MCP client. The client starts the server when it needs it.

This configuration uses `uvx` to install the release. Put [uv](https://docs.astral.sh/uv/) on your PATH. Also put [Node.js 22 or Deno 2.3](https://github.com/yt-dlp/yt-dlp/wiki/EJS) or later on your PATH.

```json
{
  "mcpServers": {
    "youtube-video": {
      "command": "uvx",
      "args": [
        "--from",
        "https://github.com/MarcelDev-u/youtube-video-mcp/releases/download/v0.3.0/youtube_video_mcp-0.3.0-py3-none-any.whl",
        "youtube-video-mcp"
      ]
    }
  }
}
```

For a local installation, set `command` to the path to `youtube-video-mcp`. Remove `args`.

For a container setup, see [Docker](docker.md).
