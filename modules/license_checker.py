import logging
import re
from datetime import datetime, timezone

logger = logging.getLogger(__name__)

VERSION = "6.2"


LICENSE_KEYWORDS = {
    "cc-by-nc-sa": "CC BY-NC-SA",
    "cc by-nc-sa": "CC BY-NC-SA",
    "cc-by-nc": "CC BY-NC",
    "cc by-nc": "CC BY-NC",
    "cc-by-sa": "CC BY-SA",
    "cc by-sa": "CC BY-SA",
    "cc-by": "CC BY",
    "cc by": "CC BY",
    "cc0": "CC0",
    "public domain": "Public Domain",
    "creative commons": "Creative Commons - Exact License Unknown",
}

MANUAL_STATUSES = {"approved", "blocked"}

VALID_STATUSES = {
    "needs_review",
    "approved",
    "blocked",
}


def current_time():
    return datetime.now(timezone.utc).isoformat()


def find_license_mentions(text):
    """
    Detect license wording only.
    Detection does not verify permission.
    """

    text = str(text or "").lower()

    found = []

    # Check longer license names first.
    keywords = sorted(
        LICENSE_KEYWORDS.items(),
        key=lambda item: len(item[0]),
        reverse=True
    )

    for keyword, license_name in keywords:

        pattern = (
            r"(?<![a-z0-9-])"
            + re.escape(keyword)
            + r"(?![a-z0-9-])"
        )

        if re.search(pattern, text):

            if license_name not in found:
                found.append(license_name)

    return found


def check_license(video):
    """
    Detect possible license information.

    Never automatically approves or blocks a video.
    Preserves manual decisions.
    """

    if not isinstance(video, dict):
        raise TypeError("Video must be a dictionary.")

    previous_status = video.get("permission_status")

    description = str(video.get("description", "") or "")
    title = str(video.get("title", "") or "")

    mentions = find_license_mentions(
        title + " " + description
    )

    video["license_mentions"] = mentions

    # Preserve manually approved or blocked decisions.
    if previous_status in MANUAL_STATUSES:

        video["permission_status"] = previous_status
        video["license_review_status"] = "manually_reviewed"

        video["license_verified"] = (
            previous_status == "approved"
        )

        return video

    # Every other video remains pending human review.
    video["permission_status"] = "needs_review"
    video["license_review_status"] = "pending"
    video["license_verified"] = False

    video.setdefault("commercial_use_allowed", None)
    video.setdefault("redistribution_allowed", None)
    video.setdefault("license_source_url", None)
    video.setdefault("license_name", None)
    video.setdefault("license_reviewed_at", None)

    if mentions:
        video["license_review_note"] = (
            "Possible license wording detected. "
            "Original license and conditions require "
            "manual verification."
        )
    else:
        video["license_review_note"] = (
            "No clear license information detected. "
            "Manual permission verification is required."
        )

    logger.info(
        "Manual license review required for video %s",
        video.get("id")
    )

    return video


def approve_license(
    video,
    license_name=None,
    source_url=None,
    commercial_use_allowed=None,
    redistribution_allowed=None,
    note=None
):
    """
    Record a human-approved license decision.

    Call only after actual manual verification.
    """

    if not isinstance(video, dict):
        raise TypeError("Video must be a dictionary.")

    video["permission_status"] = "approved"
    video["license_review_status"] = "manually_reviewed"
    video["license_verified"] = True

    video["license_name"] = license_name
    video["license_source_url"] = source_url

    video["commercial_use_allowed"] = commercial_use_allowed
    video["redistribution_allowed"] = redistribution_allowed

    video["license_reviewed_at"] = current_time()

    video["license_review_note"] = (
        note or "Manually reviewed and approved."
    )

    logger.info(
        "Video %s manually approved.",
        video.get("id")
    )

    return video


def block_license(
    video,
    note=None,
    source_url=None
):
    """
    Record a human-issued blocking decision.
    """

    if not isinstance(video, dict):
        raise TypeError("Video must be a dictionary.")

    video["permission_status"] = "blocked"
    video["license_review_status"] = "manually_reviewed"
    video["license_verified"] = False

    video["license_source_url"] = source_url
    video["license_reviewed_at"] = current_time()

    video["license_review_note"] = (
        note or "Manually blocked. Do not redistribute."
    )

    logger.warning(
        "Video %s manually blocked.",
        video.get("id")
    )

    return video


def check_all(videos):
    """
    Check license mentions without changing
    manually approved or blocked decisions.
    """

    if not isinstance(videos, list):
        logger.error("Videos data must be a list.")
        return []

    for video in videos:

        if not isinstance(video, dict):
            logger.error("Invalid video record skipped.")
            continue

        previous_status = video.get("permission_status")

        try:
            check_license(video)

        except Exception:

            logger.exception(
                "License check failed for video %s",
                video.get("id", "unknown")
            )

            # Never overwrite a manual decision.
            if previous_status in MANUAL_STATUSES:
                video["permission_status"] = previous_status
                video["license_review_status"] = "manually_reviewed"
                video["license_verified"] = (
                    previous_status == "approved"
                )

            else:
                video["permission_status"] = "needs_review"
                video["license_review_status"] = "pending"
                video["license_verified"] = False

    return videos
