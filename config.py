# =====================================================
# SOUTH EDUCATION AI
# VERSION 5.10
# =====================================================

PROJECT_NAME = "South Education AI"

VERSION = "5.10"

LANGUAGE = "fa"

SOURCE_LANGUAGE = "en"

TARGET_LANGUAGE = "fa"


# =====================================================
# CHANNELS
# =====================================================

CHANNELS = {
    "stanford": {
        "name": "Stanford Online",
        "id": "UCBa5G_ESCn8Yd4vw5U-gIcg"
    },

    "mit": {
        "name": "MIT OpenCourseWare",
        "id": "UCEBb1b_L6zDS3xTUrIALZOw"
    },

    "ibm": {
        "name": "IBM Technology",
        "id": "UCKWaEZ-_VweaEx1j62do_vQ"
    }
}


# =====================================================
# STORAGE
# =====================================================

DATA_DIR = "data"

VIDEO_DATABASE = "data/videos.json"

ARTICLE_DATABASE = "data/articles.json"

ARCHIVE_DATABASE = "data/archive.json"

LOG_FILE = "data/system.log"


# =====================================================
# TRANSLATION
# =====================================================

TRANSLATION_ENGINE = "MyMemory"

TRANSLATION_API = (
    "https://api.mymemory.translated.net/get"
)

MAX_TRANSLATIONS_PER_RUN = 5

TRANSLATION_TIMEOUT = 30


# =====================================================
# CONTENT PROCESSING
# =====================================================

MAX_DESCRIPTION_LENGTH = 5000

MAX_SUMMARY_LENGTH = 1200

MAX_CONTENT_PER_RUN = 5


# =====================================================
# SUBTITLES
# =====================================================

SUBTITLE_LANGUAGE = "fa"

SUBTITLE_FORMAT = "srt"


# =====================================================
# AUTOMATION
# =====================================================

AUTOMATIC_COLLECTION = True

AUTOMATIC_TRANSLATION = True

AUTOMATIC_CLASSIFICATION = True

AUTOMATIC_SUMMARIZATION = True

AUTOMATIC_ARCHIVING = True

AUTOMATIC_CONTENT_CREATION = True

AUTOMATIC_PUBLISHING = False


# =====================================================
# CONTENT PERMISSIONS
# =====================================================

REQUIRE_LICENSE_CHECK = True

ALLOW_UNAUTHORIZED_REUPLOAD = False


# =====================================================
# SYSTEM
# =====================================================

REQUEST_TIMEOUT = 40

RETRY_COUNT = 3

RETRY_DELAY = 3

LOG_LEVEL = "INFO"
