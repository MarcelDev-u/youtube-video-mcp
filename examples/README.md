# Examples

## Video details and a frame

The [example program](inspect_video.py) sent `video_info` and `get_frames` requests. It printed the video title and duration. It also wrote the JPEG file.

```sh
uv run --no-sync python examples/inspect_video.py jNQXAC9IVRw --frame 9 --output frame.jpg
```

![Video title, duration, and JPEG output](assets/video-info.png)

[Me at the zoo, 0:09](https://www.youtube.com/watch?v=jNQXAC9IVRw&t=9s)

## Audio clip

This request gives the client a WAV clip from 2 to 6 seconds.

```json
{
  "video": "jNQXAC9IVRw",
  "start": 2,
  "end": 6
}
```

![Waveform for the audio clip](assets/audio.png)

[Me at the zoo, 0:02](https://www.youtube.com/watch?v=jNQXAC9IVRw&t=2s)
