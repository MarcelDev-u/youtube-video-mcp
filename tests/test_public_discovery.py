import os
import tempfile
import unittest
from unittest.mock import patch

from youtube_mcp import (
    LookupFailure,
    channel_info,
    public_listing,
    search_url,
)
from youtube_mcp.listing_cache import FRESH_SECONDS


class PublicListingTests(unittest.TestCase):
    def test_public_failure_reuses_stale_data_but_removed_page_does_not(self):
        listing = {"entries": [{"id": "jNQXAC9IVRw"}]}
        url = search_url("video", "fixture")
        with patch("youtube_mcp.read_listing", return_value=(listing, FRESH_SECONDS + 1)):
            with patch("youtube_mcp.ytdlp", side_effect=LookupFailure("HTTP 429", retryable=True)):
                data, retrieval = public_listing(url, 0, 3)
                self.assertEqual(data, listing)
                self.assertEqual(retrieval["source"], "stale_cache")
                self.assertIn("429", retrieval["reason"])
            with patch("youtube_mcp.ytdlp", side_effect=LookupFailure("Channel has been removed")):
                with self.assertRaisesRegex(LookupFailure, "removed"):
                    public_listing(url, 0, 3)

    def test_second_request_uses_saved_listing_and_keeps_empty_slots(self):
        listing = {"entries": [{"id": "jNQXAC9IVRw"}, None]}
        with tempfile.TemporaryDirectory() as cache, patch.dict(os.environ, XDG_CACHE_HOME=cache):
            with patch("youtube_mcp.ytdlp", return_value=listing) as origin:
                first, _ = public_listing(search_url("video", "fixture"), 0, 3)
                second, retrieval = public_listing(search_url("video", "fixture"), 0, 3)
                self.assertEqual(origin.call_count, 1)
        self.assertEqual(first, second)
        self.assertEqual(first["entries"], listing["entries"])
        self.assertEqual(retrieval["source"], "cache")


class ChannelInfoTests(unittest.IsolatedAsyncioTestCase):
    async def test_missing_subscriber_count_is_recovered_by_matching_channel_id(self):
        expected = "UCYO_jab_esuFRV4b17AJtAw"
        origin = {"source": "youtube"}
        pages = [
            ({"id": expected, "title": "3Blue1Brown", "uploader_id": "@3blue1brown"}, origin),
            (
                {
                    "entries": [
                        {"id": "UCumsfZAhY3rP1FpbuhQYV3A", "channel_follower_count": 700},
                        {"id": expected, "channel_follower_count": 8_000_000},
                    ]
                },
                origin,
            ),
        ]
        with patch("youtube_mcp.public_listing", side_effect=pages):
            result = await channel_info(expected, include_latest_upload=False)
        self.assertEqual(result["subscriber_count"], 8_000_000)
        self.assertEqual(result["subscriber_count_retrieval"], origin)
