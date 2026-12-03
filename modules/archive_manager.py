import os
import json
import logging

from datetime import datetime, timezone

from config import (
    ARCHIVE_DATABASE,
    VIDEO_DATABASE
)

logger = logging.getLogger(__name__)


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

            data = json.load(file)

            return data

    except (json.JSONDecodeError, OSError):

        logger.exception(
            "Could not read file: %s",
            path
        )

        return default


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
        return []

    return archive


def archive_video(video):

    archive = load_archive()

    video_id = video.get("id")

    if not video_id:
        return False

    existing_ids = {
        item.get("id")
        for item in archive
        if isinstance(item, dict)
    }

    record = dict(video)

    record["archived_at"] = datetime.now(
        timezone.utc
    ).isoformat()

    if video_id in existing_ids:

        for index, item in enumerate(archive):

            if item.get("id") == video_id:

                archive[index] = {
                    **item,
                    **record
                }

                break

    else:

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
        if item.get("translation_status") == "completed"
    )

    classified = sum(
        1 for item in archive
        if item.get("classification_status") == "completed"
    )

    summarized = sum(
        1 for item in archive
        if item.get("summary_status") == "completed"
    )

    permission_review = sum(
        1 for item in archive
        if item.get("permission_status") == "needs_review"
    )

    return {

        "total": total,

        "translated": translated,

        "classified": classified,

        "summarized": summarized,

        "permission_review": permission_review

    }
