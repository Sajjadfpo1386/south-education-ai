import os
import json
import logging
import importlib
from datetime import datetime, timezone

import config

from modules.translator import translate_pending
from modules.title_normalizer import normalize_videos


# =====================================================
# SOUTH EDUCATION AI
# VERSION 5.13
# =====================================================

PROJECT_NAME = "South Education AI"
VERSION = "5.13"

DATA_DIR = getattr(config, "DATA_DIR", "data")
VIDEO_DATABASE = getattr(
    config, "VIDEO_DATABASE", "data/videos.json"
)
ARTICLE_DATABASE = getattr(
    config, "ARTICLE_DATABASE", "data/articles.json"
)
ARCHIVE_DATABASE = getattr(
    config, "ARCHIVE_DATABASE", "data/archive.json"
)
LOG_FILE = getattr(
    config, "LOG_FILE", "data/system.log"
)


# =====================================================
# تنظیمات لاگ
# =====================================================

os.makedirs(DATA_DIR, exist_ok=True)

logging.basicConfig(
    level=getattr(
        logging,
        getattr(config, "LOG_LEVEL", "INFO"),
        logging.INFO
    ),
    format="%(asctime)s | %(levelname)s | %(message)s",
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler(
            LOG_FILE,
            encoding="utf-8"
        )
    ],
    force=True
)

logger = logging.getLogger(PROJECT_NAME)


# =====================================================
# ابزارهای عمومی
# =====================================================

def current_time():
    return datetime.now(timezone.utc).isoformat()


def load_json(path, default=None):

    if default is None:
        default = []

    os.makedirs(
        os.path.dirname(path) or ".",
        exist_ok=True
    )

    if not os.path.exists(path):
        return default

    try:
        with open(path, "r", encoding="utf-8") as file:
            data = json.load(file)

        return data

    except json.JSONDecodeError:
        logger.error(
            "Invalid JSON file: %s. Original file preserved.",
            path
        )
        return default

    except Exception:
        logger.exception("Could not load %s", path)
        return default


def save_json(path, data):

    os.makedirs(
        os.path.dirname(path) or ".",
        exist_ok=True
    )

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

    os.replace(temporary_path, path)

    logger.info("Saved: %s", path)


def load_videos():
    videos = load_json(VIDEO_DATABASE, [])

    if not isinstance(videos, list):
        logger.error("Video database must be a list.")
        return []

    return videos


def save_videos(videos):
    save_json(VIDEO_DATABASE, videos)


# =====================================================
# بررسی سلامت پروژه
# =====================================================

def health_check():

    required_files = [
        "config.py",
        "main.py",
        "modules/collector.py",
        "modules/translator.py",
        "modules/classifier.py",
        "modules/summarizer.py",
        "modules/license_checker.py",
        "modules/content_creator.py",
        "modules/archive_manager.py",
        "modules/title_normalizer.py",
    ]

    missing = []

    for file_path in required_files:

        if not os.path.exists(file_path):
            missing.append(file_path)

    if missing:

        for file_path in missing:
            logger.error(
                "Missing required file: %s",
                file_path
            )

        raise FileNotFoundError(
            "Required project files are missing."
        )

    logger.info("Health check successful.")


# =====================================================
# بارگذاری امن ماژول‌ها
# =====================================================

def load_module(module_name):

    try:
        module = importlib.import_module(
            module_name
        )

        logger.info(
            "Module loaded: %s",
            module_name
        )

        return module

    except Exception:

        logger.exception(
            "Could not load module: %s",
            module_name
        )

        return None


# =====================================================
# اجرای تابع یک ماژول روی یک ویدئو
# =====================================================

def run_video_module(
    module,
    function_names,
    video,
    status_field=None,
    status_value="completed"
):

    if module is None:
        return video

    function = None

    for function_name in function_names:

        candidate = getattr(
            module,
            function_name,
            None
        )

        if callable(candidate):
            function = candidate
            break

    if function is None:

        logger.warning(
            "No compatible function found in %s",
            module.__name__
        )

        return video

    try:

        result = function(video)

        if isinstance(result, dict):
            video.update(result)

        elif result is not None:
            video = result

        if status_field and not video.get(status_field):
            video[status_field] = status_value

    except Exception:

        logger.exception(
            "Module processing failed: %s",
            module.__name__
        )

    return video


# =====================================================
# مرحله اول: جمع‌آوری ویدئوها
# =====================================================

def collect_videos():

    logger.info("Starting collection...")

    collector = load_module(
        "modules.collector"
    )

    if collector is None:
        return

    collect_function = getattr(
        collector,
        "collect_all",
        None
    )

    if not callable(collect_function):

        logger.warning(
            "collector.collect_all was not found."
        )

        return

    try:

        result = collect_function()

        if isinstance(result, list):
            logger.info(
                "Collector returned %s records.",
                len(result)
            )

        logger.info("Collection completed.")

    except Exception:

        logger.exception("Collection failed.")


# =====================================================
# مرحله دوم: ترجمه
# =====================================================

def run_translation(videos):

    if not getattr(
        config,
        "AUTOMATIC_TRANSLATION",
        True
    ):
        logger.info("Automatic translation disabled.")
        return videos

    logger.info("Starting translation...")

    try:

        videos = translate_pending(videos)

        save_videos(videos)

        logger.info("Translation completed.")

    except Exception:

        logger.exception("Translation process failed.")

    return videos


# =====================================================
# مرحله سوم: اصلاح عنوان فارسی
# =====================================================

def run_title_normalization(videos):

    logger.info(
        "Starting Persian title normalization..."
    )

    try:

        videos = normalize_videos(videos)

        save_videos(videos)

        logger.info(
            "Title normalization completed."
        )

    except Exception:

        logger.exception(
            "Title normalization failed."
        )

    return videos


# =====================================================
# مرحله چهارم: دسته‌بندی
# =====================================================

def run_classification(videos):

    if not getattr(
        config,
        "AUTOMATIC_CLASSIFICATION",
        True
    ):
        return videos

    logger.info("Starting classification...")

    classifier = load_module(
        "modules.classifier"
    )

    for video in videos:

        if video.get("classification_status") == "completed":
            continue

        video = run_video_module(
            classifier,
            [
                "classify_video",
                "classify",
                "classify_content",
            ],
            video,
            "classification_status"
        )

        if video.get("category"):
            video["classification_status"] = "completed"

    save_videos(videos)

    logger.info("Classification completed.")

    return videos


# =====================================================
# مرحله پنجم: خلاصه‌سازی
# =====================================================

def run_summarization(videos):

    if not getattr(
        config,
        "AUTOMATIC_SUMMARIZATION",
        True
    ):
        return videos

    logger.info("Starting summarization...")

    summarizer = load_module(
        "modules.summarizer"
    )

    for video in videos:

        if video.get("summary_status") == "completed":
            continue

        if not video.get("persian_description"):
            continue

        video = run_video_module(
            summarizer,
            [
                "summarize_video",
                "summarize",
                "create_summary",
            ],
            video,
            "summary_status"
        )

        if video.get("summary"):
            video["summary_status"] = "completed"

    save_videos(videos)

    logger.info("Summarization completed.")

    return videos


# =====================================================
# مرحله ششم: بررسی مجوز
# =====================================================

def run_license_check(videos):

    if not getattr(
        config,
        "REQUIRE_LICENSE_CHECK",
        True
    ):
        return videos

    logger.info("Starting license checks...")

    license_module = load_module(
        "modules.license_checker"
    )

    for video in videos:

        # وضعیت بررسی دستی نباید بازنویسی شود.
        if video.get("permission_status") in (
            "approved",
            "rejected"
        ):
            continue

        video = run_video_module(
            license_module,
            [
                "check_video_license",
                "check_license",
                "review_license",
                "check_permission",
            ],
            video
        )

        if not video.get("permission_status"):
            video["permission_status"] = "needs_review"

        if video.get("permission_status") not in (
            "approved",
            "rejected"
        ):
            video["permission_status"] = "needs_review"

    save_videos(videos)

    logger.info("License checks completed.")

    return videos


# =====================================================
# مرحله هفتم: تولید محتوای آموزشی
# =====================================================

def run_content_creation(videos):

    if not getattr(
        config,
        "AUTOMATIC_CONTENT_CREATION",
        True
    ):
        return videos

    logger.info(
        "Starting educational content creation..."
    )

    creator = load_module(
        "modules.content_creator"
    )

    for video in videos:

        if video.get("content_creation_status") == "completed":
            continue

        if not video.get("persian_title"):
            continue

        video = run_video_module(
            creator,
            [
                "create_educational_content",
                "create_content",
                "generate_content",
                "build_content",
            ],
            video
        )

        if (
            video.get("educational_content")
            or video.get("content_draft")
        ):
            video["content_creation_status"] = "completed"

    save_videos(videos)

    logger.info(
        "Educational content creation completed."
    )

    return videos


# =====================================================
# مرحله هشتم: آرشیو
# =====================================================

def run_archiving(videos):

    if not getattr(
        config,
        "AUTOMATIC_ARCHIVING",
        True
    ):
        return

    logger.info("Starting archive process...")

    archive = load_json(
        ARCHIVE_DATABASE,
        []
    )

    if not isinstance(archive, list):
        logger.error(
            "Archive database is not a list. Archiving skipped."
        )
        return

    existing_ids = {
        item.get("id")
        for item in archive
        if isinstance(item, dict)
    }

    added = 0

    for video in videos:

        video_id = video.get("id")

        if not video_id or video_id in existing_ids:
            continue

        archive.append({
            "id": video_id,
            "title": video.get("title"),
            "persian_title": video.get("persian_title"),
            "source": video.get("source"),
            "url": video.get("url"),
            "category": video.get("category"),
            "archived_at": current_time(),
        })

        existing_ids.add(video_id)
        added += 1

    save_json(
        ARCHIVE_DATABASE,
        archive
    )

    logger.info(
        "Archive completed. New records: %s",
        added
    )


# =====================================================
# گزارش وضعیت
# =====================================================

def print_report(videos):

    total = len(videos)

    translated = sum(
        1 for video in videos
        if video.get("translation_status") == "completed"
    )

    classified = sum(
        1 for video in videos
        if video.get("classification_status") == "completed"
    )

    summarized = sum(
        1 for video in videos
        if video.get("summary_status") == "completed"
    )

    needs_review = sum(
        1 for video in videos
        if video.get("permission_status") == "needs_review"
    )

    subtitles_waiting = sum(
        1 for video in videos
        if video.get("subtitle_status") == "waiting_for_transcript"
    )

    not_published = sum(
        1 for video in videos
        if video.get("publishing_status") == "not_published"
    )

    logger.info("=" * 55)
    logger.info("%s | VERSION %s", PROJECT_NAME, VERSION)
    logger.info("=" * 55)

    logger.info("Total videos: %s", total)
    logger.info("Translated: %s", translated)
    logger.info("Classified: %s", classified)
    logger.info("Summarized: %s", summarized)
    logger.info("Permission review required: %s", needs_review)
    logger.info("Subtitles waiting for transcript: %s", subtitles_waiting)
    logger.info("Not published: %s", not_published)

    logger.info("=" * 55)


# =====================================================
# اجرای اصلی سیستم
# =====================================================

def main():

    start_time = datetime.now(timezone.utc)

    logger.info("=" * 55)
    logger.info("Starting %s", PROJECT_NAME)
    logger.info("Version: %s", VERSION)
    logger.info("=" * 55)

    health_check()

    # 1. جمع‌آوری
    collect_videos()

    # 2. بارگذاری اطلاعات
    videos = load_videos()

    logger.info(
        "Database loaded: %s videos",
        len(videos)
    )

    # 3. ترجمه
    videos = run_translation(videos)

    # 4. اصلاح عنوان فارسی
    videos = run_title_normalization(videos)

    # 5. دسته‌بندی
    videos = run_classification(videos)

    # 6. خلاصه‌سازی
    videos = run_summarization(videos)

    # 7. بررسی مجوز
    videos = run_license_check(videos)

    # 8. تولید محتوای آموزشی
    videos = run_content_creation(videos)

    # 9. ذخیره نهایی
    save_videos(videos)

    # 10. آرشیو
    run_archiving(videos)

    # 11. گزارش
    print_report(videos)

    duration = (
        datetime.now(timezone.utc) - start_time
    ).total_seconds()

    logger.info(
        "Execution completed successfully in %.2f seconds.",
        duration
    )


# =====================================================
# ENTRY POINT
# =====================================================

if __name__ == "__main__":

    try:
        main()

    except Exception:

        logger.exception(
            "Critical system error."
        )

        raise
