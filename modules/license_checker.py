import logging
import re

logger = logging.getLogger(__name__)


LICENSE_KEYWORDS = {
    "cc-by": "Creative Commons Attribution",
    "cc by": "Creative Commons Attribution",
    "cc-by-sa": "Creative Commons Attribution-ShareAlike",
    "cc by-sa": "Creative Commons Attribution-ShareAlike",
    "cc-by-nc": "Creative Commons Attribution-NonCommercial",
    "cc-by-nc-sa": "Creative Commons Attribution-NonCommercial-ShareAlike",
    "cc0": "Creative Commons Zero",
    "creative commons": "Creative Commons - exact license needs verification",
    "public domain": "Public Domain - needs verification"
}


def find_license_mentions(text):

    text = str(text or "").lower()

    found = []

    for keyword, license_name in LICENSE_KEYWORDS.items():

        if keyword in text:

            if license_name not in found:
                found.append(license_name)

    return found


def check_license(video):

    description = video.get(
        "description",
        ""
    )

    title = video.get(
        "title",
        ""
    )

    combined_text = title + " " + description

    mentions = find_license_mentions(
        combined_text
    )

    video["license_mentions"] = mentions

    # وجود نام مجوز در توضیحات به‌تنهایی اثبات اجازه بازنشر نیست.
    video["permission_status"] = "needs_review"

    video["commercial_use_allowed"] = None

    video["redistribution_allowed"] = None

    video["license_verified"] = False

    if mentions:

        video["license_review_note"] = (
            "License wording detected. "
            "Verify the original license and its conditions manually."
        )

    else:

        video["license_review_note"] = (
            "No clear license information detected. "
            "Permission must be checked manually."
        )

    logger.info(
        "License review required for video %s",
        video.get("id")
    )

    return video


def check_all(videos):

    for video in videos:

        try:

            check_license(video)

        except Exception:

            logger.exception(
                "License check failed for %s",
                video.get("id")
            )

            video["permission_status"] = "needs_review"

            video["license_verified"] = False

    return videos
