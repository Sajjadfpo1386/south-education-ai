# =====================================================
# SOUTH EDUCATION AI
# VERSION 6.6
# =====================================================

PROJECT_NAME = "South Education AI"

VERSION = "6.6"

LANGUAGE = "en"

SOURCE_LANGUAGE = "en"

TARGET_LANGUAGE = "en"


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
# SUBTITLE STORAGE
# =====================================================

SUBTITLE_DIRECTORY = "data/subtitles"

ORIGINAL_SUBTITLE_DIRECTORY = (
    "data/subtitles/original"
)

ORIGINAL_SUBTITLE_DIRECTORY = (
    "data/subtitles/original"
)

SUBTITLE_LANGUAGE = "en"

SOURCE_SUBTITLE_LANGUAGE = "en"

SUBTITLE_FORMAT = "srt"

SUBTITLE_ENCODING = "utf-8-sig"

MAX_SUBTITLE_TRANSLATIONS_PER_RUN = 0


# =====================================================
# TRANSLATION
# =====================================================

AUTOMATIC_TRANSLATION = False
AUTOMATIC_TITLE_TRANSLATION = False
AUTOMATIC_DESCRIPTION_TRANSLATION = False
AUTOMATIC_SUBTITLE_TRANSLATION = False

# Translation is not part of the English-only pipeline.
TRANSLATION_ENGINE = None
TRANSLATION_FALLBACK_ENGINE = None

MAX_TRANSLATIONS_PER_RUN = 0

TRANSLATION_TIMEOUT = 30

MAX_TRANSLATION_CHUNK_LENGTH = 4000


# =====================================================
# CONTENT PROCESSING
# =====================================================

MAX_DESCRIPTION_LENGTH = 5000

MAX_SUMMARY_LENGTH = 1200

MAX_CONTENT_PER_RUN = 5


# =====================================================
# AUTOMATION
# =====================================================

AUTOMATIC_COLLECTION = True

AUTOMATIC_TRANSLATION = False

AUTOMATIC_CLASSIFICATION = True

AUTOMATIC_SUMMARIZATION = True

AUTOMATIC_ARCHIVING = True

AUTOMATIC_CONTENT_CREATION = True

# انتشار خودکار تا زمان ایجاد و بررسی
# فرایند مجاز و مطمئن غیرفعال باقی می‌ماند.
AUTOMATIC_PUBLISHING = False

AUTOMATIC_TITLE_NORMALIZATION = False
AUTOMATIC_SUBTITLE_TRANSLATION = False
AUTOMATIC_TRANSCRIPT_DOWNLOAD = True


# =====================================================
# CONTENT PERMISSIONS
# =====================================================

REQUIRE_LICENSE_CHECK = True

REQUIRE_MANUAL_LICENSE_APPROVAL = True

ALLOW_UNAUTHORIZED_REUPLOAD = False

# وضعیت‌های مجاز مجوز
PERMISSION_STATUSES = [
    "needs_review",
    "approved",
    "blocked"
]

# فقط کاربر می‌تواند این دو وضعیت را تعیین کند.
MANUAL_PERMISSION_STATUSES = [
    "approved",
    "blocked"
]

DEFAULT_PERMISSION_STATUS = "needs_review"


# =====================================================
# SYSTEM
# =====================================================

REQUEST_TIMEOUT = 40

RETRY_COUNT = 3

RETRY_DELAY = 3

LOG_LEVEL = "INFO"


# =====================================================
# SYSTEM SAFETY
# =====================================================

# در صورت خطای پایگاه داده، اطلاعات قبلی
# نباید با فهرست خالی جایگزین شوند.
PRESERVE_DATABASE_ON_ERROR = True

# تصمیم‌های دستی مجوز باید حفظ شوند.
PRESERVE_MANUAL_LICENSE_DECISIONS = True

# محتوای تأییدنشده اجازه انتشار ندارد.
BLOCK_UNAPPROVED_PUBLISHING = True

# ویدئوهای مسدودشده در آرشیو باقی می‌مانند.
KEEP_BLOCKED_VIDEOS_IN_ARCHIVE = True
