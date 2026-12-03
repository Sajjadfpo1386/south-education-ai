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
# VERSION 6.1
# =====================================================

PROJECT_NAME = "South Education AI"
VERSION = "6.1"

DATA_DIR = getattr(config, "DATA_DIR", "data")

VIDEO_DATABASE = getattr(
    config, "VIDEO_DATABASE", "data/videos.json"
)

ARCHIVE_DATABASE = getattr(
    config, "ARCHIVE_DATABASE", "data/archive.json"
)

LOG_FILE = getattr(
    config, "LOG_FILE", "data/system.log"
)

SUBTITLE_DIR = "data/subtitles"
ORIGINAL_SUBTITLE_DIR = "data/subtitles/original"

MANUAL_STATUSES = {
    "approved",
    "blocked"
}


# =====================================================
# تنظیمات لاگ
# =====================================================

os.makedirs(DATA_DIR, exist_ok=True)
os.makedirs(SUBTITLE_DIR, exist_ok=True)
os.makedirs(ORIGINAL_SUBTITLE_DIR, exist_ok=True)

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

    return datetime.now(
        timezone.utc
    ).isoformat()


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

        with open(
            path,
            "r",
            encoding="utf-8"
        ) as file:

            return json.load(file)

    except json.JSONDecodeError as error:

        logger.error(
            "Invalid JSON file: %s",
            path
        )

        raise ValueError(
            f"Database JSON is corrupted: {path}"
        ) from error

    except Exception:

        logger.exception(
            "Could not load %s",
            path
        )

        raise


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

    os.replace(
        temporary_path,
        path
    )

    logger.info(
        "Saved: %s",
        path
    )


def load_videos():

    videos = load_json(
        VIDEO_DATABASE,
        []
    )

    if not isinstance(videos, list):

        raise ValueError(
            "Video database must be a list."
        )

    return videos


def save_videos(videos):

    save_json(
        VIDEO_DATABASE,
        videos
    )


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
        "modules/subtitle_generator.py",
        "modules/transcript_downloader.py",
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

    logger.info(
        "Health check successful."
    )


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

    logger.info(
        "Starting collection..."
    )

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

        logger.info(
            "Collection completed."
        )

    except Exception:

        logger.exception(
            "Collection failed."
        )


# =====================================================
# مرحله دوم: ترجمه عنوان و توضیحات
# =====================================================

def run_translation(videos):

    if not getattr(
        config,
        "AUTOMATIC_TRANSLATION",
        True
    ):

        logger.info(
            "Automatic translation disabled."
        )

        return videos

    logger.info(
        "Starting translation..."
    )

    try:

        videos = translate_pending(videos)

        save_videos(videos)

        logger.info(
            "Translation completed."
        )

    except Exception:

        logger.exception(
            "Translation process failed."
        )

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
# مرحله چهارم: دریافت زیرنویس انگلیسی
# =====================================================

def run_transcript_download(videos):

    logger.info(
        "Starting transcript download..."
    )

    downloader = load_module(
        "modules.transcript_downloader"
    )

    if downloader is None:
        return videos

    download_function = getattr(
        downloader,
        "download_pending_transcripts",
        None
    )

    if not callable(download_function):

        logger.error(
            "Transcript downloader function not found."
        )

        return videos

    try:

        videos = download_function(videos)

        save_videos(videos)

        completed = sum(
            1 for video in videos
            if video.get(
                "subtitle_download_status"
            ) == "completed"
        )

        logger.info(
            "Transcript download completed. Available: %s",
            completed
        )

    except Exception:

        logger.exception(
            "Transcript download process failed."
        )

    return videos


# =====================================================
# مرحله پنجم: ترجمه زیرنویس فارسی
# =====================================================

def run_subtitle_translation(videos):

    logger.info(
        "Starting Persian subtitle translation..."
    )

    subtitle_module = load_module(
        "modules.subtitle_generator"
    )

    if subtitle_module is None:
        return videos

    process_function = getattr(
        subtitle_module,
        "process_video_subtitle",
        None
    )

    if not callable(process_function):

        logger.error(
            "Subtitle processing function not found."
        )

        return videos

    processed = 0
    failed = 0

    for video in videos:

        if video.get(
            "permission_status"
        ) == "blocked":

            continue

        if video.get(
            "subtitle_download_status"
        ) != "completed":

            continue

        video_id = video.get("id")

        original_path = video.get(
            "original_subtitle_path"
        )

        if not video_id or not original_path:
            continue

        output_path = os.path.join(
            SUBTITLE_DIR,
            f"{video_id}.fa.srt"
        )

        if (
            video.get("subtitle_translation_status")
            == "completed"
            and os.path.exists(output_path)
        ):
            continue

        if not os.path.exists(original_path):

            video["subtitle_translation_status"] = "failed"

            video["subtitle_translation_error"] = (
                "Original subtitle file not found."
            )

            failed += 1
            continue

        try:

            result = process_function(
                video_id,
                original_path
            )

            if (
                result
                and result.get("status") == "completed"
                and os.path.exists(output_path)
            ):

                video["subtitle_translation_status"] = (
                    "completed"
                )

                video["subtitle_status"] = "completed"

                video["persian_subtitle_path"] = (
                    output_path
                )

                video["subtitle_translation_error"] = None

                video["subtitle_count"] = result.get(
                    "subtitle_count",
                    0
                )

                video["subtitle_version"] = VERSION

                processed += 1

            else:

                raise RuntimeError(
                    "Subtitle output was not created."
                )

        except Exception as error:

            video["subtitle_translation_status"] = (
                "failed"
            )

            video["subtitle_translation_error"] = str(error)

            failed += 1

            logger.exception(
                "Subtitle translation failed for %s",
                video_id
            )

        save_videos(videos)

    logger.info(
        "Subtitle translation finished. Successful: %s | Failed: %s",
        processed,
        failed
    )

    return videos


# =====================================================
# مرحله ششم: دسته‌بندی
# =====================================================

def run_classification(videos):

    if not getattr(
        config,
        "AUTOMATIC_CLASSIFICATION",
        True
    ):
        return videos

    logger.info(
        "Starting classification..."
    )

    classifier = load_module(
        "modules.classifier"
    )

    for video in videos:

        if video.get("permission_status") == "blocked":
            continue

        if video.get(
            "classification_status"
        ) == "completed":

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

            video["classification_status"] = (
                "completed"
            )

    save_videos(videos)

    logger.info(
        "Classification completed."
    )

    return videos


# =====================================================
# مرحله هفتم: خلاصه‌سازی
# =====================================================

def run_summarization(videos):

    if not getattr(
        config,
        "AUTOMATIC_SUMMARIZATION",
        True
    ):
        return videos

    logger.info(
        "Starting summarization..."
    )

    summarizer = load_module(
        "modules.summarizer"
    )

    for video in videos:

        if video.get("permission_status") == "blocked":
            continue

        if video.get(
            "summary_status"
        ) == "completed":

            continue

        if not video.get(
            "persian_description"
        ):
            continue

        if video.get(
            "description_translation_status"
        ) == "failed":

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

            video["summary_status"] = (
                "completed"
            )

    save_videos(videos)

    logger.info(
        "Summarization completed."
    )

    return videos


# =====================================================
# مرحله هشتم: بررسی مجوز
# =====================================================

def run_license_check(videos):

    if not getattr(
        config,
        "REQUIRE_LICENSE_CHECK",
        True
    ):
        return videos

    logger.info(
        "Starting license checks..."
    )

    license_module = load_module(
        "modules.license_checker"
    )

    if license_module is None:

        logger.error(
            "License checker unavailable. "
            "No videos will be automatically approved."
        )

        for video in videos:

            if video.get("permission_status") not in MANUAL_STATUSES:

                video["permission_status"] = "needs_review"

        save_videos(videos)

        return videos

    check_all = getattr(
        license_module,
        "check_all",
        None
    )

    check_license = getattr(
        license_module,
        "check_license",
        None
    )

    try:

        if callable(check_all):

            videos = check_all(videos)

        elif callable(check_license):

            for video in videos:

                check_license(video)

        else:

            raise AttributeError(
                "No license checking function found."
            )

        # هیچ تصمیم دستی را تغییر نده.
        for video in videos:

            if video.get("permission_status") not in MANUAL_STATUSES:

                video["permission_status"] = "needs_review"

        save_videos(videos)

        logger.info(
            "License checks completed."
        )

    except Exception:

        logger.exception(
            "License checking failed."
        )

    return videos


# =====================================================
# مرحله نهم: تولید محتوای آموزشی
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

    if creator is None:
        return videos

    create_function = getattr(
        creator,
        "create_educational_content",
        None
    )

    if not callable(create_function):

        logger.error(
            "Educational content function not found."
        )

        return videos

    for video in videos:

        permission_status = video.get(
            "permission_status",
            "needs_review"
        )

        # وضعیت مسدودشده فقط با تصمیم دستی تو ثبت می‌شود.
        if permission_status == "blocked":

            video["content_creation_status"] = (
                "blocked_by_user"
            )

            continue

        # بدون تأیید دستی، محتوا برای انتشار آماده نمی‌شود.
        if permission_status != "approved":

            video["content_creation_status"] = (
                "waiting_for_license_approval"
            )

            continue

        if video.get(
            "content_creation_status"
        ) == "completed":

            continue

        if not video.get("persian_title"):
            continue

        try:

            result = create_function(video)

            if isinstance(result, dict):
                video.update(result)

        except Exception:

            logger.exception(
                "Content creation failed for %s",
                video.get("id")
            )

            video["content_creation_status"] = "failed"

    save_videos(videos)

    logger.info(
        "Educational content creation completed."
    )

    return videos


# =====================================================
# مرحله دهم: آرشیو
# =====================================================

def run_archiving(videos):

    if not getattr(
        config,
        "AUTOMATIC_ARCHIVING",
        True
    ):
        return

    logger.info(
        "Starting archive process..."
    )

    archive_module = load_module(
        "modules.archive_manager"
    )

    if archive_module is None:
        return

    archive_function = getattr(
        archive_module,
        "archive_all",
        None
    )

    if not callable(archive_function):

        logger.error(
            "archive_manager.archive_all not found."
        )

        return

    try:

        count = archive_function(videos)

        logger.info(
            "Archive completed. Processed records: %s",
            count
        )

    except Exception:

        logger.exception(
            "Archive process failed."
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

    subtitles_downloaded = sum(
        1 for video in videos
        if video.get("subtitle_download_status") == "completed"
    )

    subtitles_translated = sum(
        1 for video in videos
        if video.get("subtitle_translation_status") == "completed"
    )

    subtitles_failed = sum(
        1 for video in videos
        if video.get("subtitle_translation_status") == "failed"
    )

    needs_review = sum(
        1 for video in videos
        if video.get("permission_status") == "needs_review"
    )

    approved = sum(
        1 for video in videos
        if video.get("permission_status") == "approved"
    )

    blocked = sum(
        1 for video in videos
        if video.get("permission_status") == "blocked"
    )

    logger.info("=" * 55)

    logger.info(
        "%s | VERSION %s",
        PROJECT_NAME,
        VERSION
    )

    logger.info("=" * 55)

    logger.info("Total videos: %s", total)
    logger.info("Translated videos: %s", translated)
    logger.info("Classified videos: %s", classified)
    logger.info("Summarized videos: %s", summarized)

    logger.info(
        "Original subtitles downloaded: %s",
        subtitles_downloaded
    )

    logger.info(
        "Persian subtitles completed: %s",
        subtitles_translated
    )

    logger.info(
        "Persian subtitle failures: %s",
        subtitles_failed
    )

    logger.info(
        "Permission review required: %s",
        needs_review
    )

    logger.info(
        "Manually approved videos: %s",
        approved
    )

    logger.info(
        "Manually blocked videos: %s",
        blocked
    )

    logger.info("=" * 55)


# =====================================================
# اجرای اصلی
# =====================================================

def main():

    start_time = datetime.now(timezone.utc)

    logger.info("=" * 55)

    logger.info(
        "Starting %s",
        PROJECT_NAME
    )

    logger.info(
        "Version: %s",
        VERSION
    )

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

    # 3. ترجمه عنوان و توضیحات
    videos = run_translation(videos)

    # 4. اصلاح عنوان فارسی
    videos = run_title_normalization(videos)

    # 5. دریافت زیرنویس انگلیسی
    videos = run_transcript_download(videos)

    # 6. ترجمه زیرنویس فارسی
    videos = run_subtitle_translation(videos)

    # 7. دسته‌بندی
    videos = run_classification(videos)

    # 8. خلاصه‌سازی
    videos = run_summarization(videos)

    # 9. بررسی مجوز
    videos = run_license_check(videos)

    # 10. تولید محتوای آموزشی
    videos = run_content_creation(videos)

    # 11. ذخیره نهایی
    save_videos(videos)

    # 12. آرشیو
    run_archiving(videos)

    # 13. گزارش
    print_report(videos)

    duration = (
        datetime.now(timezone.utc) - start_time
    ).total_seconds()

    logger.info(
        "Execution completed in %.2f seconds.",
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
