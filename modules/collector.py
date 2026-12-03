import feedparser
import logging
import hashlib
import json
import os

from datetime import datetime, timezone

from config import CHANNELS, VIDEO_DATABASE


logger = logging.getLogger(__name__)


def load_database():
    """Load existing video database."""

    os.makedirs("data", exist_ok=True)

    if not os.path.exists(VIDEO_DATABASE):
        return []

    try:
        with open(VIDEO_DATABASE, "r", encoding="utf-8") as file:
            data = json.load(file)

        return data if isinstance(data, list) else []

    except (json.JSONDecodeError, OSError):
        logger.exception("Could not read video database.")
        return []


def save_database(videos):
    """Save video database safely."""

    os.makedirs("data", exist_ok=True)

    temporary_file = VIDEO_DATABASE + ".tmp"

    with open(temporary_file, "w", encoding="utf-8") as file:
        json.dump(
            videos,
            file,
            ensure_ascii=False,
            indent=2
        )

    os.replace(temporary_file, VIDEO_DATABASE)


def create_video_id(video_url):
    """Create a stable ID for each video."""

    return hashlib.sha256(
        video_url.encode("utf-8")
    ).hexdigest()[:16]


def collect_channel(channel_key, channel_info):
    """Collect videos from one YouTube channel RSS feed."""

    channel_id = channel_info["id"]

    feed_url = (
        "https://www.youtube.com/feeds/videos.xml"
        f"?channel_id={channel_id}"
    )

    feed = feedparser.parse(feed_url)

    if feed.bozo and not feed.entries:
        logger.warning(
            "Could not read channel: %s",
            channel_info["name"]
        )
        return []

    collected = []

    for entry in feed.entries:

        video_url = entry.get("link", "").strip()

        if not video_url:
            continue

        video_title = entry.get("title", "").strip()

        video_description = entry.get(
            "summary",
            ""
        ).strip()

        published = entry.get(
            "published",
            ""
        )

        video_id = create_video_id(video_url)

        collected.append({

            "id": video_id,

            "source": channel_key,

            "source_name": channel_info["name"],

            "source_channel_id": channel_id,

            "title": video_title,

            "description": video_description,

            "url": video_url,

            "published": published,

            "collected_at": datetime.now(
                timezone.utc
            ).isoformat(),

            "content_type": "video",

            "translation_status": "pending",

            "classification_status": "pending",

            "summary_status": "pending",

            "permission_status": "needs_review",

            "subtitle_status": "waiting_for_transcript",

            "publishing_status": "not_published"

        })

    return collected


def collect_all():
    """Collect videos from all configured channels."""

    database = load_database()

    existing_ids = {
        item.get("id")
        for item in database
        if isinstance(item, dict)
    }

    new_videos = []

    for channel_key, channel_info in CHANNELS.items():

        try:

            videos = collect_channel(
                channel_key,
                channel_info
            )

            for video in videos:

                if video["id"] in existing_ids:
                    continue

                database.append(video)

                new_videos.append(video)

                existing_ids.add(video["id"])

            logger.info(
                "%s: %s new videos",
                channel_info["name"],
                len(videos)
            )

        except Exception:

            logger.exception(
                "Collection failed for %s",
                channel_key
            )

    save_database(database)

    logger.info(
        "Collection completed. New videos: %s",
        len(new_videos)
    )

    return new_videos
