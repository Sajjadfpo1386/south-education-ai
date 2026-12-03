import logging
from datetime import datetime, timezone

logger = logging.getLogger(__name__)

VERSION = "6.1"


def create_educational_content(video):

    if not isinstance(video, dict):
        raise TypeError("Video must be a dictionary.")

    permission_status = video.get(
        "permission_status",
        "needs_review"
    )

    # تصمیم مسدودسازی فقط توسط کاربر ثبت می‌شود.
    if permission_status == "blocked":

        video["content_creation_status"] = "blocked_by_user"

        logger.info(
            "Content creation skipped because video %s was manually blocked.",
            video.get("id")
        )

        return video

    # تا زمان تأیید مجوز، محتوا برای انتشار آماده نمی‌شود.
    if permission_status != "approved":

        video["content_creation_status"] = "waiting_for_license_approval"

        logger.info(
            "Content creation waiting for manual license approval: %s",
            video.get("id")
        )

        return video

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
این محتوا یک بازنویسی و سازمان‌دهی اولیه از اطلاعات منبع است.
برای استفاده آموزشی یا انتشار نهایی، صحت علمی و کامل بودن آن
باید بررسی شود.
"""

    video["educational_content"] = content.strip()

    video["content_creation_status"] = "completed"

    video["content_created_at"] = datetime.now(
        timezone.utc
    ).isoformat()

    video["content_type_generated"] = (
        "independent_educational_draft"
    )

    logger.info(
        "Educational content created for %s",
        video.get("id")
    )

    return video


def create_all_content(videos):

    for video in videos:

        try:

            # محتوای تکمیل‌شده قبلی دوباره تولید نمی‌شود.
            if video.get(
                "content_creation_status"
            ) == "completed":

                continue

            create_educational_content(video)

        except Exception:

            logger.exception(
                "Content creation failed for %s",
                video.get("id")
            )

            video["content_creation_status"] = "failed"

    return videos
