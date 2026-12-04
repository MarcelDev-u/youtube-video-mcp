# Tools

| Tool | Result |
| --- | --- |
| `search_videos` | Finds videos and applies filters to the result set. |
| `video_info` | Gives video metadata, chapters, and caption languages. |
| `video_infos` | Gives metadata for each video in a list. |
| `search_channels` | Finds channels by name or handle. |
| `find_creators` | Finds channels by topic and returns related videos. |
| `channel_info` | Gives channel metadata and the latest upload if requested. |
| `channel_infos` | Gives metadata for each channel in a list. |
| `channel_videos` | Lists regular uploads, Shorts, or streams from a channel. |
| `channel_playlists` | Lists playlists from a channel. |
| `search_playlists` | Finds playlists by keyword. |
| `playlist_videos` | Gives playlist metadata and one page of videos. |
| `locate_evidence` | Finds caption matches for up to four clues. It can return frames near the matches. |
| `find_quotes` | Gives short caption passages with timestamps. |
| `search_transcript` | Gives caption passages that match words or phrases. |
| `get_transcript` | Gives a transcript from YouTube captions. |
| `storyboard` | Gives one JPEG with up to 12 frames. |
| `scan_video` | Samples up to 24 frames. It shows the largest changes or matches to a reference frame. |
| `inspect_moments` | Gives one JPEG and short caption passages for up to four time ranges. |
| `get_frames` | Gives up to six JPEG frames at specified times. |
| `get_audio` | Gives up to 45 seconds of WAV audio. |
| `check_youtube_access` | Checks access to video metadata, captions, and the optional video stream. |

## Search results

Filters and sort order apply to a limited set of YouTube results. The `next_offset` value points to the next position in that set. A filter can give a short page.

The `published_estimated` field identifies approximate dates. An item without a value for a filtered field does not pass that filter.

## Captions and media

All times are in seconds from the start of the video.

The frame search compares pixels. An event between sample times can go undetected.

The MCP client must support images to show JPEG frames. It must support audio to play WAV clips.

## Cache

Caption tracks stay in the local cache for up to six hours. Listings are fresh for five minutes. After a temporary failure, the server can return a listing from the last 24 hours. The `retrieval` field gives the source and age of a cached result.

The default cache directory is `~/.cache/youtube-video-mcp`. The `XDG_CACHE_HOME` setting can change its parent directory.
