import os
import logging
import traceback

from datetime import datetime, timezone

from config import (
    PROJECT_NAME,
    VERSION,
    DATA_DIR,
    LOG_FILE,
    LOG_LEVEL
)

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


# =====================================================
# LOGGING
# =====================================================

os.makedirs(DATA_DIR, exist_ok=True)

logging.basicConfig(

    level=getattr(
        logging,
        LOG_LEVEL.upper(),
        logging.INFO
    ),

    format=(
        "%(asctime)s | "
        "%(levelname)s | "
        "%(message)s"
    ),

    handlers=[

        logging.FileHandler(
            LOG_FILE,
            encoding="utf-8"
        ),

        logging.StreamHandler()

    ]

)

logger = logging.getLogger("SouthEducationAI")


# =====================================================
# SYSTEM INFORMATION
# =====================================================

def show_banner():

    logger.info("=" * 55)

    logger.info(PROJECT_NAME)

    logger.info("VERSION: %s", VERSION)

    logger.info(
        "START TIME: %s",
        datetime.now(timezone.utc).isoformat()
    )

    logger.info("=" * 55)


# =====================================================
# COLLECTION
# =====================================================

def run_collection():

    logger.info("STEP 1: Collecting new videos")

    try:

        new_videos = collect_all()

        logger.info(
            "New videos collected: %s",
            len(new_videos)
        )

        return new_videos

    except Exception:

        logger.exception("Collection failed")

        return []


# =====================================================
# TRANSLATION
# =====================================================

def run_translation(videos):

    logger.info("STEP 2: Translating videos")

    try:

        videos = translate_pending(videos)

        return videos

    except Exception:

        logger.exception("Translation failed")

        return videos


# =====================================================
# CLASSIFICATION
# =====================================================

def run_classification(videos):

    logger.info("STEP 3: Classifying videos")

    try:

        videos = classify_all(videos)

        return videos

    except Exception:

        logger.exception("Classification failed")

        return videos


# =====================================================
# SUMMARIZATION
# =====================================================

def run_summarization(videos):

    logger.info("STEP 4: Creating summaries")

    try:

        videos = summarize_all(videos)

        return videos

    except Exception:

        logger.exception("Summarization failed")

        return videos


# =====================================================
# LICENSE REVIEW
# =====================================================

def run_license_check(videos):

    logger.info("STEP 5: Checking content permissions")

    try:

        videos = check_all(videos)

        return videos

    except Exception:

        logger.exception("License checking failed")

        return videos


# =====================================================
# EDUCATIONAL CONTENT
# =====================================================

def run_content_creation(videos):

    logger.info("STEP 6: Creating educational drafts")

    try:

        videos = create_all_content(videos)

        return videos

    except Exception:

        logger.exception("Content creation failed")

        return videos


# =====================================================
# ARCHIVING
# =====================================================

def run_archiving(videos):

    logger.info("STEP 7: Archiving processed videos")

    try:

        count = archive_all(videos)

        logger.info(
            "Archived records: %s",
            count
        )

    except Exception:

        logger.exception("Archiving failed")


# =====================================================
# REPORT
# =====================================================

def show_report(videos):

    stats = get_archive_statistics()

    logger.info("=" * 55)

    logger.info("SOUTH EDUCATION AI REPORT")

    logger.info(
        "Videos in current database: %s",
        len(videos)
    )

    logger.info(
        "Total archived: %s",
        stats["total"]
    )

    logger.info(
        "Translated: %s",
        stats["translated"]
    )

    logger.info(
        "Classified: %s",
        stats["classified"]
    )

    logger.info(
        "Summarized: %s",
        stats["summarized"]
    )

    logger.info(
        "Permission reviews required: %s",
        stats["permission_review"]
    )

    logger.info("=" * 55)


# =====================================================
# MAIN
# =====================================================

def main():

    show_banner()

    try:

        # 1. Collect new videos
        run_collection()

        # 2. Load complete database
        videos = load_database()

        logger.info(
            "Total videos loaded: %s",
            len(videos)
        )

        # 3. Translation
        videos = run_translation(videos)

        # 4. Classification
        videos = run_classification(videos)

        # 5. Summarization
        videos = run_summarization(videos)

        # 6. License checking
        videos = run_license_check(videos)

        # 7. Educational content
        videos = run_content_creation(videos)

        # 8. Save database
        save_database(videos)

        # 9. Archive
        run_archiving(videos)

        # 10. Final report
        show_report(videos)

        logger.info(
            "South Education AI finished successfully."
        )

    except Exception:

        logger.critical(
            "Unexpected system error:\n%s",
            traceback.format_exc()
        )

        raise


# =====================================================
# ENTRY POINT
# =====================================================

if __name__ == "__main__":

    main()
