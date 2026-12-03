# =====================================================
# SOUTH EDUCATION AI
# MAIN CONTROLLER
# VERSION 6.6
# =====================================================

import os
import re
import json
import logging
import importlib
import tempfile

from datetime import datetime, timezone

import config


# =====================================================
# CONFIGURATION
# =====================================================

PROJECT_NAME = getattr(
    config,
    "PROJECT_NAME",
    "South Education AI"
)

VERSION = "6.6"

DATA_DIR = getattr(
    config,
    "DATA_DIR",
    "data"
)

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

SUBTITLE_DIR = getattr(
    config,
    "SUBTITLE_DIRECTORY",
    "data/subtitles"
)

ORIGINAL_SUBTITLE_DIR = getattr(
    config,
    "ORIGINAL_SUBTITLE_DIRECTORY",
    os.path.join(SUBTITLE_DIR, "original")
)

MANUAL_STATUSES = {
    "approved",
    "blocked"
}

VALID_PERMISSION_STATUSES = {
    "needs_review",
    "approved",
    "blocked"
}


# =====================================================
# DIRECTORY SETUP
# =====================================================

os.makedirs(DATA_DIR, exist_ok=True)
os.makedirs(SUBTITLE_DIR, exist_ok=True)
os.makedirs(ORIGINAL_SUBTITLE_DIR, exist_ok=True)

os.makedirs(
    os.path.dirname(LOG_FILE) or ".",
    exist_ok=True
)


# =====================================================
# LOGGING
# =====================================================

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
# TIME
# =====================================================

def current_time():

    return datetime.now(
        timezone.utc
    ).isoformat()


# =====================================================
# JSON DATABASE
# =====================================================

def load_json(path, default=None):

    if default is None:
        default = []

    directory = os.path.dirname(path) or "."

    os.makedirs(
        directory,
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

        raise ValueError(
            f"Database JSON is corrupted: {path}"
        ) from error


def save_json(path, data):

    directory = os.path.dirname(path) or "."

    os.makedirs(
        directory,
        exist_ok=True
    )

    temporary_path = None

    try:

        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            dir=directory,
            suffix=".tmp",
            delete=False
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

            temporary_path = file.name

        os.replace(
            temporary_path,
            path
        )

    except Exception:

        if (
            temporary_path
            and os.path.exists(temporary_path)
        ):

            os.remove(temporary_path)

        raise


# =====================================================
# VIDEO DATABASE
# =====================================================

def load_videos():

    videos = load_json(
        VIDEO_DATABASE,
        []
    )

    if not isinstance(videos, list):

        raise ValueError(
            "Video database must be a list."
        )

    if any(
        not isinstance(item, dict)
        for item in videos
    ):

        raise ValueError(
            "Every video record must be a dictionary."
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


# =====================================================
# PERMISSION MANAGEMENT
# =====================================================

def is_blocked(video):

    return (
        video.get("permission_status")
        == "blocked"
    )


def is_approved(video):

    return (
        video.get("permission_status")
        == "approved"
    )


def get_active_videos(videos):

    return [
        video
        for video in videos
        if not is_blocked(video)
    ]


def capture_manual_statuses(videos):
    """Capture manual decisions from the live database and archive.

    The live database takes precedence. The archive is a recovery source
    when a record has lost its manual status during a merge or restore.
    """

    statuses = {}

    for video in videos:
        video_id = video.get("id")
        status = video.get("permission_status")
        if video_id and status in MANUAL_STATUSES:
            statuses[video_id] = status

    # Recover a missing manual decision from the archive without
    # overwriting a current manual decision in videos.json.
    try:
        archived = load_json(ARCHIVE_DATABASE, [])
        if isinstance(archived, list):
            for item in archived:
                if not isinstance(item, dict):
                    continue
                video_id = item.get("id")
                status = item.get("permission_status")
                if video_id and status in MANUAL_STATUSES:
                    statuses.setdefault(video_id, status)
    except Exception:
        logger.exception("Could not recover manual decisions from archive.")

    return statuses


def enforce_permission_policy(
    videos,
    manual_statuses
):

    """
    Preserve existing manual decisions.

    New or unknown records remain needs_review.
    No automatic approval or blocking is allowed.
    """

    for video in videos:

        video_id = video.get("id")

        if (
            video_id
            and video_id in manual_statuses
        ):

            video["permission_status"] = (
                manual_statuses[video_id]
            )

        else:

            status = video.get(
                "permission_status"
            )

            if status not in VALID_PERMISSION_STATUSES:

                video["permission_status"] = "needs_review"

            elif status in MANUAL_STATUSES:

                # A new record cannot become manually
                # approved or blocked automatically.

                video["permission_status"] = "needs_review"

    return videos


# =====================================================
# VIDEO ID
# =====================================================

def safe_video_id(video_id):

    return re.sub(
        r"[^a-zA-Z0-9_-]",
        "",
        str(video_id or "")
    )


# =====================================================
# HEALTH CHECK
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

    missing = [

        path

        for path in required_files

        if not os.path.isfile(path)

    ]

    if missing:

        raise FileNotFoundError(
            "Missing required files: "
            + ", ".join(missing)
        )

    logger.info(
        "Health check successful."
    )


# =====================================================
# MODULE LOADER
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
# GENERIC VIDEO MODULE
# =====================================================

def run_video_module(
    module,
    function_names,
    video
):

    if module is None:
        return video

    function = None

    for name in function_names:

        candidate = getattr(
            module,
            name,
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

    result = function(video)

    if isinstance(result, dict):

        video.update(result)

    return video


# =====================================================
# VIDEO COLLECTION
# =====================================================

def collect_videos():

    if not getattr(
        config,
        "AUTOMATIC_COLLECTION",
        True
    ):

        logger.info(
            "Automatic collection disabled."
        )

        return

    collector = load_module(
        "modules.collector"
    )

    if (
        collector is None
        or not callable(
            getattr(collector, "collect_all", None)
        )
    ):

        logger.error(
            "collector.collect_all is unavailable."
        )

        return

    try:

        new_videos = collector.collect_all()

        count = (
            len(new_videos)
            if isinstance(new_videos, list)
            else "unknown"
        )

        logger.info(
            "Collection completed. New videos: %s",
            count
        )

    except Exception:

        logger.exception(
            "Video collection failed."
        )


# =====================================================
# LICENSE CHECK
# =====================================================

def run_license_check(
    videos,
    manual_statuses
):

    if not getattr(
        config,
        "REQUIRE_LICENSE_CHECK",
        True
    ):

        logger.warning(
            "License checking disabled. "
            "Videos will remain under manual review."
        )

        return enforce_permission_policy(
            videos,
            manual_statuses
        )

    module = load_module(
        "modules.license_checker"
    )

    if module is None:

        logger.error(
            "License checker unavailable."
        )

        return enforce_permission_policy(
            videos,
            manual_statuses
        )

    try:

        check_all = getattr(
            module,
            "check_all",
            None
        )

        check_one = getattr(
            module,
            "check_license",
            None
        )

        if callable(check_all):

            result = check_all(videos)

            if isinstance(result, list):

                videos = result

        elif callable(check_one):

            for video in videos:

                result = check_one(video)

                if isinstance(result, dict):

                    video.update(result)

        else:

            raise AttributeError(
                "No license checking function found."
            )

    except Exception:

        logger.exception(
            "License checking failed."
        )

    videos = enforce_permission_policy(
        videos,
        manual_statuses
    )

    save_videos(videos)

    return videos


# =====================================================
# TRANSLATION
# =====================================================

def run_translation(
    videos,
    manual_statuses
):

    logger.info("Translation is permanently disabled in English-only mode.")
    return videos

    if not getattr(
        config,
        "AUTOMATIC_TRANSLATION",
        True
    ):

        logger.info(
            "Automatic translation disabled."
        )

        return videos

    module = load_module(
        "modules.translator"
    )

    function = (
        getattr(module, "translate_pending", None)
        if module else None
    )

    if not callable(function):

        logger.error(
            "translator.translate_pending is unavailable."
        )

        return videos

    try:

        result = function(videos)

        if isinstance(result, list):

            videos = result

        videos = enforce_permission_policy(
            videos,
            manual_statuses
        )

        save_videos(videos)

    except Exception:

        logger.exception(
            "Translation process failed."
        )

    return videos


# =====================================================
# TITLE NORMALIZATION
# =====================================================

def run_title_normalization(
    videos,
    manual_statuses
):

    if not getattr(
        config,
        "AUTOMATIC_TITLE_NORMALIZATION",
        True
    ):

        logger.info(
            "Automatic title normalization disabled."
        )

        return videos

    module = load_module(
        "modules.title_normalizer"
    )

    function = (
        getattr(module, "normalize_videos", None)
        if module else None
    )

    if not callable(function):

        logger.error(
            "title_normalizer.normalize_videos is unavailable."
        )

        return videos

    try:

        active = get_active_videos(videos)

        result = function(active)

        if isinstance(result, list):

            by_id = {
                item.get("id"): item
                for item in result
                if item.get("id")
            }

            for index, video in enumerate(videos):

                updated = by_id.get(
                    video.get("id")
                )

                if (
                    updated is not None
                    and not is_blocked(video)
                ):

                    videos[index] = updated

        videos = enforce_permission_policy(
            videos,
            manual_statuses
        )

        save_videos(videos)

    except Exception:

        logger.exception(
            "Title normalization failed."
        )

    return videos


# =====================================================
# TRANSCRIPT DOWNLOAD
# =====================================================

def run_transcript_download(
    videos,
    manual_statuses
):

    if not getattr(
        config,
        "AUTOMATIC_TRANSCRIPT_DOWNLOAD",
        True
    ):

        logger.info(
            "Automatic transcript download disabled."
        )

        return videos

    module = load_module(
        "modules.transcript_downloader"
    )

    function = (
        getattr(
            module,
            "download_pending_transcripts",
            None
        )
        if module else None
    )

    if not callable(function):

        logger.error(
            "Transcript downloader is unavailable."
        )

        return videos

    try:

        result = function(videos)

        if isinstance(result, list):

            videos = result

        videos = enforce_permission_policy(
            videos,
            manual_statuses
        )

        save_videos(videos)

    except Exception:

        logger.exception(
            "Transcript download failed."
        )

    return videos


# =====================================================
# SUBTITLE TRANSLATION
# =====================================================

def run_subtitle_translation(
    videos,
    manual_statuses
):

    logger.info("Subtitle translation is disabled; original English subtitles are retained.")
    return videos

    if not getattr(
        config,
        "AUTOMATIC_SUBTITLE_TRANSLATION",
        True
    ):

        logger.info(
            "Automatic subtitle translation disabled."
        )

        return videos

    module = load_module(
        "modules.subtitle_generator"
    )

    function = (
        getattr(
            module,
            "process_video_subtitle",
            None
        )
        if module else None
    )

    if not callable(function):

        logger.error(
            "subtitle_generator.process_video_subtitle is unavailable."
        )

        return videos

    for video in videos:

        if is_blocked(video):
            continue

        if (
            video.get("subtitle_download_status")
            != "completed"
        ):

            continue

        original_path = video.get(
            "original_subtitle_path"
        )

        video_id = video.get("id")

        if (
            not original_path
            or not os.path.isfile(original_path)
        ):

            video["subtitle_translation_status"] = "failed"

            video["subtitle_translation_error"] = (
                "Original subtitle file not found."
            )

            continue

        safe_id = safe_video_id(
            video_id
        )

        if not safe_id:

            video["subtitle_translation_status"] = "failed"

            video["subtitle_translation_error"] = (
                "Invalid video ID."
            )

            continue

        output_path = os.path.join(
            SUBTITLE_DIR,
            f"{safe_id}.fa.srt"
        )

        if (
            video.get("subtitle_translation_status")
            == "completed"
            and os.path.isfile(output_path)
        ):

            video["persian_subtitle_path"] = output_path

            continue

        try:

            result = function(
                video_id,
                original_path
            )

            if (
                not isinstance(result, dict)
                or result.get("status") != "completed"
            ):

                raise RuntimeError(
                    "Subtitle generator did not return a completed result."
                )

            actual_output = result.get(
                "output"
            )

            if (
                not actual_output
                or not os.path.isfile(actual_output)
            ):

                raise RuntimeError(
                    "Persian subtitle output was not found."
                )

            video.update({

                "subtitle_translation_status": "completed",

                "subtitle_status": "completed",

                "persian_subtitle_path": actual_output,

                "subtitle_translation_error": None,

                "subtitle_count": result.get(
                    "subtitle_count",
                    0
                ),

                "subtitle_version": result.get(
                    "version",
                    "unknown"
                ),

                "subtitle_translated_at": current_time(),

            })

        except Exception as error:

            video["subtitle_translation_status"] = "failed"

            video["subtitle_translation_error"] = str(
                error
            )

            logger.exception(
                "Subtitle translation failed for %s",
                video_id
            )

    videos = enforce_permission_policy(
        videos,
        manual_statuses
    )

    save_videos(videos)

    return videos


# =====================================================
# EXTRACT TEXT FROM SRT
# =====================================================

def extract_srt_text(path):

    encoding = getattr(
        config,
        "SUBTITLE_ENCODING",
        "utf-8-sig"
    )

    with open(
        path,
        "r",
        encoding=encoding
    ) as file:

        content = file.read().lstrip(
            "\ufeff"
        )

    blocks = re.split(
        r"\r?\n\s*\r?\n",
        content.strip()
    )

    parts = []

    timestamp_pattern = re.compile(
        r"^\s*\d{2,}:[0-5]\d:[0-5]\d,\d{3}"
        r"\s+-->\s+"
        r"\d{2,}:[0-5]\d:[0-5]\d,\d{3}.*$"
    )

    for block in blocks:

        lines = block.splitlines()

        for line in lines:

            line = line.strip()

            if not line:
                continue

            if line.isdigit():
                continue

            if timestamp_pattern.match(line):
                continue

            parts.append(line)

    return " ".join(parts).strip()


# =====================================================
# CLASSIFICATION
# =====================================================

def run_classification(
    videos,
    manual_statuses
):

    if not getattr(
        config,
        "AUTOMATIC_CLASSIFICATION",
        True
    ):

        logger.info(
            "Automatic classification disabled."
        )

        return videos

    module = load_module(
        "modules.classifier"
    )

    if module is None:
        return videos

    for index, video in enumerate(videos):

        if is_blocked(video):
            continue

        if (
            video.get("classification_status")
            == "completed"
        ):

            continue

        try:

            videos[index] = run_video_module(
                module,
                [
                    "classify_video",
                    "classify",
                    "classify_content"
                ],
                video
            )

        except Exception:

            logger.exception(
                "Classification failed for %s",
                video.get("id")
            )

    videos = enforce_permission_policy(
        videos,
        manual_statuses
    )

    save_videos(videos)

    return videos


# =====================================================
# SUMMARIZATION
# =====================================================

def run_summarization(
    videos,
    manual_statuses
):

    if not getattr(
        config,
        "AUTOMATIC_SUMMARIZATION",
        True
    ):

        logger.info(
            "Automatic summarization disabled."
        )

        return videos

    module = load_module(
        "modules.summarizer"
    )

    function = (
        getattr(module, "create_summary", None)
        if module else None
    )

    if not callable(function):

        logger.error(
            "summarizer.create_summary is unavailable."
        )

        return videos

    for index, video in enumerate(videos):

        if is_blocked(video):
            continue

        if (
            video.get("summary_status") == "completed"
            and video.get("summary")
        ):
            continue

        try:

            has_text = (
                video.get("transcript")
                or video.get("english_transcript")
                or video.get("description")
                or video.get("summary_source")
            )

            if not has_text:

                subtitle_path = video.get(
                    "original_subtitle_path"
                )

                if (
                    subtitle_path
                    and os.path.isfile(subtitle_path)
                ):

                    extracted = extract_srt_text(
                        subtitle_path
                    )

                    if extracted:

                        video["english_transcript"] = extracted

            has_text = (
                video.get("transcript")
                or video.get("english_transcript")
                or video.get("description")
                or video.get("summary_source")
            )

            if not has_text:
                continue

            result = function(video)

            if isinstance(result, dict):

                videos[index] = result

        except Exception:

            logger.exception(
                "Summarization failed for %s",
                video.get("id")
            )

    videos = enforce_permission_policy(
        videos,
        manual_statuses
    )

    save_videos(videos)

    return videos


# =====================================================
# CONTENT CREATION
# =====================================================

def run_content_creation(
    videos,
    manual_statuses
):

    if not getattr(
        config,
        "AUTOMATIC_CONTENT_CREATION",
        True
    ):

        logger.info(
            "Automatic content creation disabled."
        )

        return videos

    module = load_module(
        "modules.content_creator"
    )

    function = (
        getattr(
            module,
            "create_educational_content",
            None
        )
        if module else None
    )

    if not callable(function):

        logger.error(
            "content_creator.create_educational_content is unavailable."
        )

        return videos

    for video in videos:

        if is_blocked(video):

            video["content_creation_status"] = (
                "blocked_by_user"
            )

            continue

        if not is_approved(video):

            video["content_creation_status"] = (
                "waiting_for_license_approval"
            )

            continue

        if (
            video.get("content_creation_status") == "completed"
            and video.get("content_type_generated") == "approved_educational_content_en"
            and video.get("educational_content")
        ):
            continue

        try:

            result = function(video)

            if isinstance(result, dict):

                video.update(result)

        except Exception:

            video["content_creation_status"] = "failed"

            logger.exception(
                "Content creation failed for %s",
                video.get("id")
            )

    videos = enforce_permission_policy(
        videos,
        manual_statuses
    )

    save_videos(videos)

    return videos


# =====================================================
# ARCHIVING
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

    module = load_module(
        "modules.archive_manager"
    )

    function = (
        getattr(module, "archive_all", None)
        if module else None
    )

    if not callable(function):

        logger.error(
            "archive_manager.archive_all is unavailable."
        )

        return

    try:

        function(videos)

    except Exception:

        logger.exception(
            "Archive process failed."
        )


# =====================================================
# SYSTEM REPORT
# =====================================================

def print_report(videos):

    statuses = {}

    for video in videos:

        status = video.get(
            "permission_status",
            "needs_review"
        )

        statuses[status] = (
            statuses.get(status, 0) + 1
        )

    logger.info("=" * 55)

    logger.info(
        "%s | VERSION %s",
        PROJECT_NAME,
        VERSION
    )

    logger.info(
        "Total videos: %s",
        len(videos)
    )

    logger.info(
        "License needs_review: %s",
        statuses.get("needs_review", 0)
    )

    logger.info(
        "License approved: %s",
        statuses.get("approved", 0)
    )

    logger.info(
        "License blocked: %s",
        statuses.get("blocked", 0)
    )

    logger.info("Translation: disabled (English-only mode)")

    logger.info(
        "Downloaded subtitles: %s",
        sum(
            v.get("subtitle_download_status") == "completed"
            for v in videos
        )
    )

    logger.info("Subtitle translation: disabled (original English subtitles retained)")

    logger.info(
        "Summaries: %s",
        sum(
            v.get("summary_status") == "completed"
            for v in videos
        )
    )

    logger.info(
        "Educational drafts: %s",
        sum(
            v.get("content_creation_status") == "completed"
            for v in videos
        )
    )

    logger.info("=" * 55)


# =====================================================
# MAIN PIPELINE
# =====================================================

def main():

    started = datetime.now(
        timezone.utc
    )

    logger.info(
        "Starting %s version %s",
        PROJECT_NAME,
        VERSION
    )

    # 1. Check project structure

    health_check()

    # 2. Collect new videos

    collect_videos()

    # 3. Load database

    videos = load_videos()

    logger.info(
        "Loaded %s videos.",
        len(videos)
    )

    # Capture manual decisions before processing.

    manual_statuses = capture_manual_statuses(
        videos
    )

    # Set safe default for unknown records.

    videos = enforce_permission_policy(
        videos,
        manual_statuses
    )

    # 4. License checking

    videos = run_license_check(
        videos,
        manual_statuses
    )

    # 5. Translation intentionally disabled (English-only mode).

    # 6. Title normalization intentionally disabled (preserve source title).

    # 7. Download original subtitles

    videos = run_transcript_download(
        videos,
        manual_statuses
    )

    # 8. Subtitle translation intentionally disabled; keep original English SRT.

    # 9. Classification

    videos = run_classification(
        videos,
        manual_statuses
    )

    # 10. Summarization

    videos = run_summarization(
        videos,
        manual_statuses
    )

    # 11. Create educational content.
    # Only manually approved videos are eligible.

    videos = run_content_creation(
        videos,
        manual_statuses
    )

    # 12. Final permission enforcement

    videos = enforce_permission_policy(
        videos,
        manual_statuses
    )

    # 13. Save database

    save_videos(videos)

    # 14. Archive records

    run_archiving(videos)

    # 15. Report

    print_report(videos)

    elapsed = (
        datetime.now(timezone.utc) - started
    ).total_seconds()

    logger.info(
        "Execution completed in %.2f seconds.",
        elapsed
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
