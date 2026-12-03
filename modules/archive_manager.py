import os
import json
import logging

from datetime import datetime, timezone

from config import (
    ARCHIVE_DATABASE,
    VIDEO_DATABASE
)

logger = logging.getLogger(__name__)

VERSION = "6.1"

MANUAL_STATUSES = {
    "approved",
    "blocked"
}


def current_time():

    return datetime.now(
        timezone.utc
    ).isoformat()


def load_json(path, default=None):

    if default is None:
        default = []

    if not os.path.exists(path):
        return default

    try:

        with open(
            path,
            "r",
            encoding="utf-8"
        ) as file:

            return json.load(file)

    except (json.JSONDecodeError, OSError) as error:

        logger.exception(
            "Could not read file: %s",
            path
        )

        raise RuntimeError(
            f"Database could not be read: {path}"
        ) from error


def save_json(path, data):

    directory = os.path.dirname(path)

    if directory:
        os.makedirs(directory, exist_ok=True)

    temporary_path = path + ".tmp"

    with open(
        temporary_path,
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(
            data,
            file,
            ensure_ascii=False,
            indent=2
        )

    os.replace(
        temporary_path,
        path
    )


def load_archive():

    archive = load_json(
        ARCHIVE_DATABASE,
        []
    )

    if not isinstance(archive, list):

        raise ValueError(
            "Archive database must contain a list."
        )

    return archive


def merge_archive_record(old_record, new_record):

    merged = {
        **old_record,
        **new_record
    }

    old_status = old_record.get(
        "permission_status"
    )

    new_status = new_record.get(
        "permission_status"
    )

    # Preserve previous manual decisions
    # unless a new manual decision is supplied.
    if (
        old_status in MANUAL_STATUSES
        and new_status not in MANUAL_STATUSES
    ):

        merged["permission_status"] = old_status

        protected_fields = [
            "license_verified",
            "license_name",
            "license_source_url",
            "license_reviewed_at",
            "license_review_status",
            "license_review_note",
            "commercial_use_allowed",
            "redistribution_allowed"
        ]

        for field in protected_fields:

            if field in old_record:
                merged[field] = old_record[field]

    # Keep the original archive date.
    merged["archived_at"] = old_record.get(
        "archived_at",
        current_time()
    )

    return merged


def archive_video(video):

    if not isinstance(video, dict):
        return False

    video_id = video.get("id")

    if not video_id:
        return False

    archive = load_archive()

    for index, item in enumerate(archive):

        if not isinstance(item, dict):
            continue

        if item.get("id") == video_id:

            archive[index] = merge_archive_record(
                item,
                video
            )

            save_json(
                ARCHIVE_DATABASE,
                archive
            )

            logger.info(
                "Archive record updated: %s",
                video_id
            )

            return True

    record = dict(video)

    record["archived_at"] = current_time()

    archive.append(record)

    save_json(
        ARCHIVE_DATABASE,
        archive
    )

    logger.info(
        "Video archived: %s",
        video_id
    )

    return True


def archive_all(videos):

    count = 0

    for video in videos:

        try:

            if archive_video(video):
                count += 1

        except Exception:

            logger.exception(
                "Archiving failed: %s",
                video.get("id")
                if isinstance(video, dict)
                else "unknown"
            )

    return count


def update_video_database(videos):

    save_json(
        VIDEO_DATABASE,
        videos
    )

    logger.info(
        "Video database updated."
    )


def get_archive_statistics():

    archive = load_archive()

    total = len(archive)

    translated = sum(
        1 for item in archive
        if isinstance(item, dict)
        and item.get("translation_status") == "completed"
    )

    classified = sum(
        1 for item in archive
        if isinstance(item, dict)
        and item.get("classification_status") == "completed"
    )

    summarized = sum(
        1 for item in archive
        if isinstance(item, dict)
        and item.get("summary_status") == "completed"
    )

    permission_review = sum(
        1 for item in archive
        if isinstance(item, dict)
        and item.get("permission_status") == "needs_review"
    )

    approved = sum(
        1 for item in archive
        if isinstance(item, dict)
        and item.get("permission_status") == "approved"
    )

    blocked = sum(
        1 for item in archive
        if isinstance(item, dict)
        and item.get("permission_status") == "blocked"
    )

    return {

        "total": total,

        "translated": translated,

        "classified": classified,

        "summarized": summarized,

        "permission_review": permission_review,

        "approved": approved,

        "blocked": blocked

    }
