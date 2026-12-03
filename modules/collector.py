import feedparser
import logging
import hashlib
import json
import os

from datetime import datetime, timezone

from config import CHANNELS, VIDEO_DATABASE


logger = logging.getLogger(__name__)

VERSION = "6.1"

MANUAL_STATUSES = {
    "approved",
    "blocked"
}


# =====================================================
# ابزارهای عمومی
# =====================================================

def current_time():

    return datetime.now(
        timezone.utc
    ).isoformat()


# =====================================================
# بارگذاری پایگاه داده
# =====================================================

def load_database():
    """Load existing video database safely."""

    directory = os.path.dirname(
        VIDEO_DATABASE
    ) or "."

    os.makedirs(
        directory,
        exist_ok=True
    )

    if not os.path.exists(VIDEO_DATABASE):
        return []

    try:

        with open(
            VIDEO_DATABASE,
            "r",
            encoding="utf-8"
        ) as file:

            data = json.load(file)

        if not isinstance(data, list):

            raise ValueError(
                "Video database must contain a list."
            )

        return data

    except Exception as error:

        logger.exception(
            "Could not read video database."
        )

        raise RuntimeError(
            "Video database could not be loaded safely."
        ) from error


# =====================================================
# ذخیره پایگاه داده
# =====================================================

def save_database(videos):
    """Save video database safely."""

    directory = os.path.dirname(
        VIDEO_DATABASE
    ) or "."

    os.makedirs(
        directory,
        exist_ok=True
    )

    temporary_file = VIDEO_DATABASE + ".tmp"

    with open(
        temporary_file,
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(
            videos,
            file,
            ensure_ascii=False,
            indent=2
        )

    os.replace(
        temporary_file,
        VIDEO_DATABASE
    )


# =====================================================
# ساخت شناسه ویدئو
# =====================================================

def create_video_id(video_url):
    """Create a stable ID for each video."""

    return hashlib.sha256(
        video_url.encode("utf-8")
    ).hexdigest()[:16]


# =====================================================
# جمع‌آوری ویدئوهای یک کانال
# =====================================================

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

    if feed.bozo:

        logger.warning(
            "Channel feed contains parsing warnings: %s",
            channel_info["name"]
        )

    collected = []

    for entry in feed.entries:

        video_url = entry.get(
            "link",
            ""
        ).strip()

        if not video_url:
            continue

        video_title = entry.get(
            "title",
            ""
        ).strip()

        video_description = entry.get(
            "summary",
            ""
        ).strip()

        published = entry.get(
            "published",
            ""
        )

        video_id = create_video_id(
            video_url
        )

        collected.append({

            "id": video_id,

            "source": channel_key,

            "source_name": channel_info["name"],

            "source_channel_id": channel_id,

            "title": video_title,

            "description": video_description,

            "url": video_url,

            "published": published,

            "collected_at": current_time(),

            "content_type": "video",

            # Translation
            "translation_status": "pending",

            "description_translation_status": "pending",

            # Classification
            "classification_status": "pending",

            "category": "آموزش دانشگاهی",

            # Summary
            "summary_status": "pending",

            # License review
            "permission_status": "needs_review",

            "license_review_status": "pending",

            "license_verified": False,

            "license_name": None,

            "license_mentions": [],

            "license_source_url": None,

            "license_reviewed_at": None,

            "commercial_use_allowed": None,

            "redistribution_allowed": None,

            "license_review_note": (
                "Manual license review is required."
            ),

            # Subtitle
            "subtitle_status": "waiting_for_transcript",

            "subtitle_download_status": "pending",

            "subtitle_translation_status": "pending",

            "original_subtitle_path": None,

            "persian_subtitle_path": None,

            # Educational content
            "content_creation_status": "waiting_for_license_approval",

            # Publishing
            "publishing_status": "not_published",

            "created_at": current_time()

        })

    return collected


# =====================================================
# جمع‌آوری همه کانال‌ها
# =====================================================

def collect_all():
    """Collect new videos without overwriting existing records."""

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

            channel_new_count = 0

            for video in videos:

                video_id = video.get("id")

                if not video_id:
                    continue

                # Existing videos are never replaced.
                # This preserves manual decisions.
                if video_id in existing_ids:
                    continue

                database.append(video)

                new_videos.append(video)

                existing_ids.add(video_id)

                channel_new_count += 1

            logger.info(
                "%s: %s new videos",
                channel_info["name"],
                channel_new_count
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

    logger.info(
        "Total videos in database: %s",
        len(database)
    )

    return new_videos
