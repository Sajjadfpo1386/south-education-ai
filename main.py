import os
import re
import json
import logging
import importlib

from datetime import datetime, timezone

import config

from modules.translator import translate_pending
from modules.title_normalizer import normalize_videos


# =====================================================
# SOUTH EDUCATION AI
# VERSION 6.2
# =====================================================

PROJECT_NAME = "South Education AI"
VERSION = "6.2"

DATA_DIR = getattr(config, "DATA_DIR", "data")

VIDEO_DATABASE = getattr(
    config,
    "VIDEO_DATABASE",
    "data/videos.json"
)

ARCHIVE_DATABASE = getattr(
    config,
    "ARCHIVE_DATABASE",
    "data/archive.json"
)

LOG_FILE = getattr(
    config,
    "LOG_FILE",
    "data/system.log"
)

SUBTITLE_DIR = "data/subtitles"

ORIGINAL_SUBTITLE_DIR = os.path.join(
    SUBTITLE_DIR,
    "original"
)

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
            "Could not load JSON file: %s",
            path
        )

        raise


def save_json(path, data):

    directory = os.path.dirname(path) or "."

    os.makedirs(
        directory,
        exist_ok=True
    )

    temporary_path = path + ".tmp"

    try:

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

            file.flush()

            os.fsync(
                file.fileno()
            )

        os.replace(
            temporary_path,
            path
        )

        logger.info(
            "Database saved: %s",
            path
        )

    except Exception:

        if os.path.exists(temporary_path):

            try:
                os.remove(temporary_path)
            except OSError:
                pass

        raise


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

    if not isinstance(videos, list):

        raise TypeError(
            "Videos must be a list."
        )

    save_json(
        VIDEO_DATABASE,
        videos
    )


def is_blocked(video):

    return video.get(
        "permission_status"
    ) == "blocked"


def is_approved(video):

    return video.get(
        "permission_status"
    ) == "approved"


def get_active_videos(videos):

    return [
        video
        for video in videos
        if not is_blocked(video)
    ]


def safe_video_id(video_id):

    if not video_id:
        return ""

    return re.sub(
        r"[^a-zA-Z0-9_-]",
        "",
        str(video_id)
    )


# =====================================================
# حفظ تصمیم‌های دستی مجوز
# =====================================================

def capture_manual_statuses(videos):

    statuses = {}

    for video in videos:

        video_id = video.get("id")

        status = video.get(
            "permission_status"
        )

        if video_id and status in MANUAL_STATUSES:

            statuses[video_id] = status

    return statuses


def restore_manual_statuses(
    videos,
    manual_statuses
):

    for video in videos:

        video_id = video.get("id")

        if video_id in manual_statuses:

            video["permission_status"] = (
                manual_statuses[video_id]
            )

        elif video.get(
            "permission_status"
        ) not in MANUAL_STATUSES:

            video["permission_status"] = "needs_review"

    return videos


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
# بارگذاری ماژول‌ها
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
# اجرای تابع یک ماژول روی ویدئو
# =====================================================

def run_video_module(
    module,
    function_names,
    video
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

        elif isinstance(result, str):

            video["module_result"] = result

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
        "Starting video collection..."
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

        logger.error(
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
            "Video collection failed."
        )


# =====================================================
# مرحله دوم: بررسی مجوزها
# =====================================================

def run_license_check(videos):

    if not getattr(
        config,
        "REQUIRE_LICENSE_CHECK",
        True
    ):

        logger.warning(
            "License checking disabled. "
            "All unapproved videos remain unavailable for publication."
        )

        for video in videos:

            if video.get(
                "permission_status"
            ) not in MANUAL_STATUSES:

                video["permission_status"] = "needs_review"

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
            "No automatic approval will occur."
        )

        for video in videos:

            if video.get(
                "permission_status"
            ) not in MANUAL_STATUSES:

                video["permission_status"] = "needs_review"

        save_videos(videos)

        return videos

    manual_statuses = capture_manual_statuses(
        videos
    )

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

            result = check_all(videos)

            if isinstance(result, list):

                videos = result

        elif callable(check_license):

            for video in videos:

                result = check_license(video)

                if isinstance(result, dict):

                    video.update(result)

        else:

            raise AttributeError(
                "No license checking function found."
            )

        if not isinstance(videos, list):

            raise TypeError(
                "License checker returned an invalid result."
            )

        # بازیابی تصمیم‌های دستی
        videos = restore_manual_statuses(
            videos,
            manual_statuses
        )

        save_videos(videos)

        logger.info(
            "License checks completed."
        )

    except Exception:

        logger.exception(
            "License checking failed."
        )

        # در صورت خطا، وضعیت‌های دستی حفظ شوند.
        videos = restore_manual_statuses(
            videos,
            manual_statuses
        )

    return videos


# =====================================================
# مرحله سوم: ترجمه عنوان و توضیحات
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

        result = translate_pending(videos)

        if isinstance(result, list):

            videos = result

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
# مرحله چهارم: اصلاح عنوان فارسی
# =====================================================

def run_title_normalization(videos):

    logger.info(
        "Starting Persian title normalization..."
    )

    active_videos = get_active_videos(
        videos
    )

    if not active_videos:
        return videos

    try:

        result = normalize_videos(
            active_videos
        )

        if isinstance(result, list):

            active_videos = result

        # تصمیم‌های دستی و ویدئوهای مسدودشده
        # از فهرست فعال جدا باقی می‌مانند.
        active_ids = {
            video.get("id")
            for video in active_videos
        }

        for index, video in enumerate(videos):

            if video.get("id") in active_ids:

                for updated_video in active_videos:

                    if (
                        updated_video.get("id")
                        == video.get("id")
                    ):

                        videos[index] = updated_video
                        break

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
# مرحله پنجم: دریافت زیرنویس انگلیسی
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

        result = download_function(
            videos
        )

        if isinstance(result, list):

            videos = result

        save_videos(videos)

        completed = sum(

            1

            for video in videos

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
            "Transcript download failed."
        )

    return videos


# =====================================================
# مرحله ششم: ترجمه زیرنویس فارسی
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
    skipped = 0

    for video in videos:

        # ویدئوی مسدودشده پردازش نمی‌شود.
        if is_blocked(video):

            skipped += 1
            continue

        if video.get(
            "subtitle_download_status"
        ) != "completed":

            continue

        video_id = video.get("id")

        original_path = video.get(
            "original_subtitle_path"
        )

        safe_id = safe_video_id(
            video_id
        )

        if not safe_id or not original_path:

            continue

        output_path = os.path.join(
            SUBTITLE_DIR,
            f"{safe_id}.fa.srt"
        )

        # اگر قبلاً ترجمه شده باشد، دوباره ترجمه نکن.
        if (

            video.get(
                "subtitle_translation_status"
            ) == "completed"

            and os.path.exists(output_path)

        ):

            skipped += 1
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

            if not isinstance(result, dict):

                raise RuntimeError(
                    "Invalid subtitle processing result."
                )

            actual_output = result.get(
                "output"
            )

            if (

                result.get("status") != "completed"

                or not actual_output

                or not os.path.exists(actual_output)

            ):

                raise RuntimeError(
                    "Persian subtitle output was not created."
                )

            video["subtitle_translation_status"] = (
                "completed"
            )

            video["subtitle_status"] = "completed"

            video["persian_subtitle_path"] = (
                actual_output
            )

            video["subtitle_translation_error"] = None

            video["subtitle_count"] = result.get(
                "subtitle_count",
                0
            )

            video["subtitle_version"] = result.get(
                "version",
                "unknown"
            )

            video["subtitle_translated_at"] = current_time()

            processed += 1

            logger.info(
                "Persian subtitle completed: %s",
                video_id
            )

        except Exception as error:

            video["subtitle_translation_status"] = (
                "failed"
            )

            video["subtitle_translation_error"] = str(
                error
            )

            failed += 1

            logger.exception(
                "Subtitle translation failed for %s",
                video_id
            )

    save_videos(videos)

    logger.info(
        "Subtitle translation finished. "
        "Successful: %s | Failed: %s | Skipped: %s",
        processed,
        failed,
        skipped
    )

    return videos


# =====================================================
# مرحله هفتم: دسته‌بندی
# =====================================================

def run_classification(videos):

    if not getattr(
        config,
        "AUTOMATIC_CLASSIFICATION",
        True
    ):

        logger.info(
            "Automatic classification disabled."
        )

        return videos

    logger.info(
        "Starting classification..."
    )

    classifier = load_module(
        "modules.classifier"
    )

    if classifier is None:
        return videos

    for video in videos:

        if is_blocked(video):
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
            video
        )

    save_videos(videos)

    logger.info(
        "Classification completed."
    )

    return videos


# =====================================================
# مرحله هشتم: خلاصه‌سازی
# =====================================================

def run_summarization(videos):

    if not getattr(
        config,
        "AUTOMATIC_SUMMARIZATION",
        True
    ):

        logger.info(
            "Automatic summarization disabled."
        )

        return videos

    logger.info(
        "Starting summarization..."
    )

    summarizer = load_module(
        "modules.summarizer"
    )

    if summarizer is None:
        return videos

    for video in videos:

        if is_blocked(video):
            continue

        if video.get(
            "summary_status"
        ) == "completed":

            continue

        # متن فارسی می‌تواند از توضیحات یا زیرنویس باشد.
        has_persian_text = any([

            video.get("persian_transcript"),

            video.get("persian_description"),

            video.get("persian_summary_source"),

        ])

        if not has_persian_text:
            continue

        video = run_video_module(
            summarizer,
            [
                "create_summary",
                "summarize_video",
                "summarize",
            ],
            video
        )

        # فقط با وجود خلاصه واقعی، completed شود.
        if (

            video.get("persian_summary")

            or video.get("summary")

        ):

            video["summary_status"] = "completed"

    save_videos(videos)

    logger.info(
        "Summarization completed."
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

        logger.info(
            "Automatic content creation disabled."
        )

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

        # فقط تصمیم دستی blocked
        if permission_status == "blocked":

            video["content_creation_status"] = (
                "blocked_by_user"
            )

            continue

        # فقط تصمیم دستی approved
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

            video["content_creation_status"] = (
                "waiting_for_persian_title"
            )

            continue

        if not video.get("persian_summary"):

            video["content_creation_status"] = (
                "waiting_for_summary"
            )

            continue

        try:

            result = create_function(
                video
            )

            if isinstance(result, dict):

                video.update(result)

        except Exception:

            video["content_creation_status"] = "failed"

            logger.exception(
                "Content creation failed for %s",
                video.get("id")
            )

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

        logger.info(
            "Automatic archiving disabled."
        )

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

        result = archive_function(
            videos
        )

        logger.info(
            "Archive completed. Result: %s",
            result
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

        1

        for video in videos

        if video.get(
            "translation_status"
        ) == "completed"

    )

    classified = sum(

        1

        for video in videos

        if video.get(
            "classification_status"
        ) == "completed"

    )

    summarized = sum(

        1

        for video in videos

        if video.get(
            "summary_status"
        ) == "completed"

    )

    subtitles_downloaded = sum(

        1

        for video in videos

        if video.get(
            "subtitle_download_status"
        ) == "completed"

    )

    subtitles_translated = sum(

        1

        for video in videos

        if video.get(
            "subtitle_translation_status"
        ) == "completed"

    )

    subtitles_failed = sum(

        1

        for video in videos

        if video.get(
            "subtitle_translation_status"
        ) == "failed"

    )

    needs_review = sum(

        1

        for video in videos

        if video.get(
            "permission_status"
        ) == "needs_review"

    )

    approved = sum(

        1

        for video in videos

        if is_approved(video)

    )

    blocked = sum(

        1

        for video in videos

        if is_blocked(video)

    )

    logger.info("=" * 55)

    logger.info(
        "%s | VERSION %s",
        PROJECT_NAME,
        VERSION
    )

    logger.info("=" * 55)

    logger.info(
        "Total videos: %s",
        total
    )

    logger.info(
        "Translated videos: %s",
        translated
    )

    logger.info(
        "Classified videos: %s",
        classified
    )

    logger.info(
        "Summarized videos: %s",
        summarized
    )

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

    start_time = datetime.now(
        timezone.utc
    )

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

    # 1. بررسی سلامت پروژه
    health_check()

    # 2. جمع‌آوری ویدئوها
    collect_videos()

    # 3. بارگذاری پایگاه داده
    videos = load_videos()

    logger.info(
        "Database loaded: %s videos",
        len(videos)
    )

    # 4. بررسی مجوزها
    videos = run_license_check(
        videos
    )

    # 5. ترجمه عنوان و توضیحات
    videos = run_translation(
        videos
    )

    # 6. اصلاح عنوان فارسی
    videos = run_title_normalization(
        videos
    )

    # 7. دریافت زیرنویس انگلیسی
    videos = run_transcript_download(
        videos
    )

    # 8. ترجمه زیرنویس فارسی
    videos = run_subtitle_translation(
        videos
    )

    # 9. دسته‌بندی
    videos = run_classification(
        videos
    )

    # 10. خلاصه‌سازی
    videos = run_summarization(
        videos
    )

    # 11. تولید محتوای آموزشی
    videos = run_content_creation(
        videos
    )

    # 12. ذخیره نهایی
    save_videos(videos)

    # 13. آرشیو
    run_archiving(videos)

    # 14. گزارش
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
