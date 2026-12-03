# ============================================================
# SOUTH EDUCATION AI
# VERSION 5.10
# MAIN SYSTEM
# ============================================================

import os
import sys
import logging
import traceback

from datetime import datetime, timezone


# ============================================================
# CONFIGURATION
# ============================================================

from config import (
    PROJECT_NAME,
    VERSION,
    DATA_DIR,
    LOG_FILE,
    LOG_LEVEL,
    AUTOMATIC_COLLECTION,
    AUTOMATIC_TRANSLATION,
    AUTOMATIC_CLASSIFICATION,
    AUTOMATIC_SUMMARIZATION,
    AUTOMATIC_ARCHIVING,
    AUTOMATIC_CONTENT_CREATION,
    REQUIRE_LICENSE_CHECK,
    MAX_CONTENT_PER_RUN
)


# ============================================================
# MODULE IMPORTS
# ============================================================

from modules.collector import (
    collect_all,
    load_database,
    save_database
)

from modules.translator import (
    translate_pending
)

from modules.classifier import (
    classify_all
)

from modules.summarizer import (
    summarize_all
)

from modules.license_checker import (
    check_all
)

from modules.content_creator import (
    create_all_content
)

from modules.archive_manager import (
    archive_all,
    get_archive_statistics
)


# ============================================================
# DIRECTORY SETUP
# ============================================================

os.makedirs(DATA_DIR, exist_ok=True)

os.makedirs(
    "data/subtitles",
    exist_ok=True
)


# ============================================================
# LOGGING SYSTEM
# ============================================================

logging.basicConfig(

    level=getattr(
        logging,
        LOG_LEVEL.upper(),
        logging.INFO
    ),

    format=(
        "%(asctime)s | "
        "%(levelname)s | "
        "%(name)s | "
        "%(message)s"
    ),

    handlers=[

        logging.FileHandler(
            LOG_FILE,
            encoding="utf-8"
        ),

        logging.StreamHandler(sys.stdout)

    ],

    force=True

)

logger = logging.getLogger("SouthEducationAI")


# ============================================================
# SYSTEM BANNER
# ============================================================

def show_banner():

    logger.info("=" * 65)

    logger.info("SOUTH EDUCATION AI")

    logger.info("VERSION: %s", VERSION)

    logger.info("PROJECT: %s", PROJECT_NAME)

    logger.info(
        "START TIME: %s",
        datetime.now(timezone.utc).isoformat()
    )

    logger.info("=" * 65)


# ============================================================
# SAFE EXECUTION
# ============================================================

def safe_execute(function, videos, step_name):

    try:

        logger.info(
            "Starting: %s",
            step_name
        )

        result = function(videos)

        logger.info(
            "Completed: %s",
            step_name
        )

        return result

    except Exception:

        logger.exception(
            "Error in step: %s",
            step_name
        )

        return videos


# ============================================================
# STEP 1
# COLLECTOR
# ============================================================

def run_collection():

    if not AUTOMATIC_COLLECTION:

        logger.info(
            "Automatic collection disabled."
        )

        return []

    logger.info(
        "Collecting videos from configured channels."
    )

    try:

        new_videos = collect_all()

        logger.info(
            "New videos collected: %s",
            len(new_videos)
        )

        return new_videos

    except Exception:

        logger.exception(
            "Collection failed."
        )

        return []


# ============================================================
# STEP 2
# LOAD DATABASE
# ============================================================

def run_database():

    logger.info(
        "Loading video database."
    )

    videos = load_database()

    if not isinstance(videos, list):

        logger.error(
            "Invalid database format."
        )

        return []

    logger.info(
        "Database records: %s",
        len(videos)
    )

    return videos


# ============================================================
# STEP 3
# TRANSLATION
# ============================================================

def run_translation(videos):

    if not AUTOMATIC_TRANSLATION:

        logger.info(
            "Automatic translation disabled."
        )

        return videos

    return safe_execute(
        translate_pending,
        videos,
        "PERSIAN TRANSLATION"
    )


# ============================================================
# STEP 4
# CLASSIFICATION
# ============================================================

def run_classification(videos):

    if not AUTOMATIC_CLASSIFICATION:

        logger.info(
            "Automatic classification disabled."
        )

        return videos

    return safe_execute(
        classify_all,
        videos,
        "TOPIC CLASSIFICATION"
    )


# ============================================================
# STEP 5
# SUMMARIZATION
# ============================================================

def run_summarization(videos):

    if not AUTOMATIC_SUMMARIZATION:

        logger.info(
            "Automatic summarization disabled."
        )

        return videos

    return safe_execute(
        summarize_all,
        videos,
        "PERSIAN SUMMARIZATION"
    )


# ============================================================
# STEP 6
# LICENSE CHECKING
# ============================================================

def run_license_check(videos):

    if not REQUIRE_LICENSE_CHECK:

        logger.warning(
            "License checking is disabled."
        )

        return videos

    return safe_execute(
        check_all,
        videos,
        "LICENSE REVIEW"
    )


# ============================================================
# STEP 7
# EDUCATIONAL CONTENT
# ============================================================

def run_content_creation(videos):

    if not AUTOMATIC_CONTENT_CREATION:

        logger.info(
            "Automatic content creation disabled."
        )

        return videos

    return safe_execute(
        create_all_content,
        videos,
        "EDUCATIONAL CONTENT CREATION"
    )


# ============================================================
# STEP 8
# SAVE DATABASE
# ============================================================

def run_save_database(videos):

    try:

        save_database(videos)

        logger.info(
            "Database saved successfully."
        )

    except Exception:

        logger.exception(
            "Database saving failed."
        )

        raise


# ============================================================
# STEP 9
# ARCHIVE
# ============================================================

def run_archiving(videos):

    if not AUTOMATIC_ARCHIVING:

        logger.info(
            "Automatic archiving disabled."
        )

        return

    try:

        archived = archive_all(videos)

        logger.info(
            "Archive updated: %s records.",
            archived
        )

    except Exception:

        logger.exception(
            "Archiving failed."
        )


# ============================================================
# STEP 10
# STATISTICS
# ============================================================

def show_statistics(videos):

    try:

        stats = get_archive_statistics()

        logger.info("=" * 65)

        logger.info(
            "SOUTH EDUCATION AI STATISTICS"
        )

        logger.info(
            "Current database: %s",
            len(videos)
        )

        logger.info(
            "Total archived: %s",
            stats.get("total", 0)
        )

        logger.info(
            "Translated: %s",
            stats.get("translated", 0)
        )

        logger.info(
            "Classified: %s",
            stats.get("classified", 0)
        )

        logger.info(
            "Summarized: %s",
            stats.get("summarized", 0)
        )

        logger.info(
            "Permission reviews: %s",
            stats.get("permission_review", 0)
        )

        logger.info("=" * 65)

    except Exception:

        logger.exception(
            "Statistics generation failed."
        )


# ============================================================
# STEP 11
# SYSTEM HEALTH
# ============================================================

def system_health():

    required_directories = [
        "data",
        "modules"
    ]

    required_files = [
        "config.py",
        "requirements.txt",
        "modules/collector.py",
        "modules/translator.py",
        "modules/classifier.py",
        "modules/summarizer.py",
        "modules/license_checker.py",
        "modules/content_creator.py",
        "modules/subtitle_generator.py",
        "modules/archive_manager.py"
    ]

    errors = []

    for directory in required_directories:

        if not os.path.isdir(directory):

            errors.append(
                f"Missing directory: {directory}"
            )

    for file_path in required_files:

        if not os.path.isfile(file_path):

            errors.append(
                f"Missing file: {file_path}"
            )

    if errors:

        for error in errors:

            logger.error(error)

        return False

    logger.info(
        "System structure verification passed."
    )

    return True


# ============================================================
# STEP 12
# MAIN PIPELINE
# ============================================================

def main():

    show_banner()

    started_at = datetime.now(
        timezone.utc
    )

    try:

        # SYSTEM HEALTH

        if not system_health():

            raise RuntimeError(
                "System health verification failed."
            )

        # COLLECT NEW VIDEOS

        run_collection()

        # LOAD ALL VIDEOS

        videos = run_database()

        logger.info(
            "Total records available: %s",
            len(videos)
        )

        # LIMIT PROCESSING PER RUN

        pending_videos = [
            video
            for video in videos
            if video.get("translation_status") == "pending"
        ]

        if len(pending_videos) > MAX_CONTENT_PER_RUN:

            logger.info(
                "Processing queue contains %s pending translations.",
                len(pending_videos)
            )

        # TRANSLATION

        videos = run_translation(videos)

        # CLASSIFICATION

        videos = run_classification(videos)

        # SUMMARIZATION

        videos = run_summarization(videos)

        # LICENSE REVIEW

        videos = run_license_check(videos)

        # CONTENT CREATION

        videos = run_content_creation(videos)

        # SAVE

        run_save_database(videos)

        # ARCHIVE

        run_archiving(videos)

        # STATISTICS

        show_statistics(videos)

        finished_at = datetime.now(
            timezone.utc
        )

        duration = (
            finished_at - started_at
        ).total_seconds()

        logger.info(
            "Execution completed successfully."
        )

        logger.info(
            "Execution duration: %.2f seconds",
            duration
        )

    except Exception:

        logger.critical(
            "MAIN SYSTEM ERROR"
        )

        logger.critical(
            traceback.format_exc()
        )

        raise

    finally:

        logger.info(
            "SOUTH EDUCATION AI SHUTDOWN"
        )


# ============================================================
# ENTRY POINT
# ============================================================

if __name__ == "__main__":

    main()
