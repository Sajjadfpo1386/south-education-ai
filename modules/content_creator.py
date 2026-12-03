import logging
from datetime import datetime, timezone

logger = logging.getLogger(__name__)

VERSION = "6.2"


def _protect_unapproved_content(video):
    """
    Preserve previously generated content for archive purposes,
    but remove it from the publishable content field.
    """

    old_content = video.get("educational_content")

    if old_content:
        video["unapproved_educational_content"] = old_content
        video.pop("educational_content", None)

    video["content_created_at"] = None
    video["content_type_generated"] = None


def create_educational_content(video):

    if not isinstance(video, dict):
        raise TypeError("Video must be a dictionary.")

    permission_status = video.get(
        "permission_status",
        "needs_review"
    )

    # فقط تأیید دستی کاربر اجازه تولید محتوای قابل انتشار می‌دهد.
    if permission_status == "blocked":

        _protect_unapproved_content(video)

        video["content_creation_status"] = "blocked_by_user"

        logger.info(
            "Content creation skipped: video %s was manually blocked.",
            video.get("id")
        )

        return video

    if permission_status != "approved":

        _protect_unapproved_content(video)

        video["content_creation_status"] = (
            "waiting_for_license_approval"
        )

        logger.info(
            "Content creation waiting for manual approval: %s",
            video.get("id")
        )

        return video

    # از این نقطه به بعد، مجوز باید approved باشد.
    title = video.get(
        "persian_title",
        video.get("title", "بدون عنوان")
    )

    summary = video.get(
        "persian_summary",
        ""
    )

    key_points = video.get(
        "key_points",
        []
    )

    category = video.get(
        "category",
        "آموزش دانشگاهی"
    )

    source_name = video.get(
        "source_name",
        "منبع نامشخص"
    )

    source_url = video.get(
        "url",
        ""
    )

    if not summary:

        video["content_creation_status"] = "waiting_for_summary"

        return video

    if not isinstance(key_points, list):
        key_points = []

    points_text = "\n".join(
        f"• {point}"
        for point in key_points
    )

    content = f"""
# {title}

## معرفی موضوع

این مطلب در حوزه {category} قرار دارد و بر اساس اطلاعات آموزشی
منتشرشده در منبع اصلی تهیه شده است.

## چکیده آموزشی

{summary}

## نکات کلیدی

{points_text}

## منبع برای مطالعه بیشتر

نام منبع: {source_name}

لینک منبع:
{source_url}

---
این محتوا برای استفاده آموزشی تهیه شده است.
صحت علمی و کامل بودن آن باید پیش از انتشار بررسی شود.
"""

    video["educational_content"] = content.strip()

    video["content_creation_status"] = "completed"

    video["content_created_at"] = datetime.now(
        timezone.utc
    ).isoformat()

    video["content_type_generated"] = (
        "approved_educational_content"
    )

    logger.info(
        "Approved educational content created for %s",
        video.get("id")
    )

    return video


def create_all_content(videos):

    for video in videos:

        try:

            if not isinstance(video, dict):
                logger.warning(
                    "Invalid video entry skipped."
                )
                continue

            permission_status = video.get(
                "permission_status",
                "needs_review"
            )

            # ابتدا مجوز بررسی می‌شود؛ نه وضعیت تولید قبلی.
            if permission_status != "approved":

                create_educational_content(video)

                continue

            # محتوای تکمیل‌شده و تأییدشده دوباره ساخته نمی‌شود.
            if (
                video.get("content_creation_status") == "completed"
                and video.get("educational_content")
            ):
                continue

            create_educational_content(video)

        except Exception:

            logger.exception(
                "Content creation failed for %s",
                video.get("id") if isinstance(video, dict) else "unknown"
            )

            if isinstance(video, dict):
                video["content_creation_status"] = "failed"

    return videos
