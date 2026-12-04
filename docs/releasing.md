# Release files

Install the locked dependencies. Run the tests. Build the wheel and source archive. Copy the runner. Write the checksums.

```sh
uv sync --locked --python 3.11
uv run --no-sync python -m unittest discover -s tests -v
uv build --no-sources
cp src/youtube_mcp/runner.py dist/youtube-video.py
(cd dist && sha256sum ./*.whl ./*.tar.gz ./youtube-video.py > SHA256SUMS)
```

## Install the wheel

Create a clean environment. Install the wheel. Start the server through the smoke test.

```sh
uv venv --python 3.11 .release-check
uv pip install --python .release-check/bin/python dist/youtube_video_mcp-0.3.0-py3-none-any.whl
.release-check/bin/python scripts/smoke_test.py \
  --command .release-check/bin/youtube-video-mcp
.release-check/bin/youtube-video --server .release-check/bin/youtube-video-mcp tools
```

Use `--live` to check YouTube metadata, video, and caption access. The smoke test reports caption status separately.

On Windows, executables in a virtual environment are in its `Scripts` directory.

## Check the text

If you have the STE checker, give its path to the documentation check.

```sh
uv run --no-sync python scripts/check_docs.py --ste-checker /path/to/check.py
```

## Before upload

Check the version in `pyproject.toml`. Read the changelog. Examine both archives. Verify the checksums.

GitHub Actions runs checks and stores the release files as artifacts.
