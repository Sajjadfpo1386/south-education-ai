# =====================================================
# SOUTH EDUCATION AI
# TRANSCRIPT DOWNLOADER
# VERSION 6.2
# =====================================================

import os
import re
import glob
import logging
import tempfile
import shutil

from urllib.parse import urlparse, parse_qs

from youtube_transcript_api import YouTubeTranscriptApi
import yt_dlp

from config import (
    ORIGINAL_SUBTITLE_DIRECTORY,
    SOURCE_SUBTITLE_LANGUAGE,
    SUBTITLE_ENCODING,
    REQUEST_TIMEOUT,
    RETRY_COUNT,
    RETRY_DELAY,
)

logger = logging.getLogger(__name__)

VERSION = "6.2"

OUTPUT_DIR = ORIGINAL_SUBTITLE_DIRECTORY


# =====================================================
# CONSTANTS
# =====================================================

VIDEO_ID_PATTERN = re.compile(
    r"^[A-Za-z0-9_-]{11}$"
)

TIMESTAMP_PATTERN = re.compile(
    r"^(\d{2,}):([0-5]\d):([0-5]\d),(\d{3})$"
)

SUPPORTED_LANGUAGES = [
    SOURCE_SUBTITLE_LANGUAGE,
    "en-US",
    "en-GB",
]


# =====================================================
# DIRECTORY
# =====================================================

def prepare_directory():

    os.makedirs(
        OUTPUT_DIR,
        exist_ok=True
    )


# =====================================================
# VIDEO ID EXTRACTION
# =====================================================

def extract_video_id(url):

    if not isinstance(url, str):

        return None

    url = url.strip()

    if not url:

        return None

    try:

        parsed = urlparse(url)

        hostname = (
            parsed.hostname or ""
        ).lower()

        video_id = None

        if hostname in (
            "youtube.com",
            "www.youtube.com",
            "m.youtube.com",
            "music.youtube.com"
        ):

            if parsed.path == "/watch":

                video_id = parse_qs(
                    parsed.query
                ).get("v", [None])[0]

            else:

                match = re.match(
                    r"^/(?:embed|shorts|live)/([A-Za-z0-9_-]{11})",
                    parsed.path
                )

                if match:

                    video_id = match.group(1)

        elif hostname in (
            "youtu.be",
            "www.youtu.be"
        ):

            video_id = parsed.path.strip(
                "/"
            ).split("/")[0]

        if (
            video_id
            and VIDEO_ID_PATTERN.fullmatch(video_id)
        ):

            return video_id

    except Exception as error:

        logger.warning(
            "Video ID extraction failed: %s",
            error
        )

    return None


# =====================================================
# TIMESTAMP
# =====================================================

def format_timestamp(seconds):

    milliseconds = int(
        round(float(seconds) * 1000)
    )

    if milliseconds < 0:

        raise ValueError(
            "Timestamp cannot be negative."
        )

    hours = milliseconds // 3600000

    milliseconds %= 3600000

    minutes = milliseconds // 60000

    milliseconds %= 60000

    secs = milliseconds // 1000

    milliseconds %= 1000

    return (
        f"{hours:02}:"
        f"{minutes:02}:"
        f"{secs:02},"
        f"{milliseconds:03}"
    )


def timestamp_to_milliseconds(timestamp):

    match = TIMESTAMP_PATTERN.fullmatch(
        timestamp.strip()
    )

    if not match:

        raise ValueError(
            f"Invalid timestamp: {timestamp}"
        )

    hours, minutes, seconds, milliseconds = (
        map(int, match.groups())
    )

    return (
        hours * 3600000
        + minutes * 60000
        + seconds * 1000
        + milliseconds
    )


# =====================================================
# TRANSCRIPT ITEM ACCESS
# =====================================================

def get_item_value(item, key):

    if isinstance(item, dict):

        return item.get(key)

    return getattr(
        item,
        key,
        None
    )


# =====================================================
# TRANSCRIPT TO SRT
# =====================================================

def transcript_to_srt(transcript):

    blocks = []

    for item in transcript:

        start = get_item_value(
            item,
            "start"
        )

        duration = get_item_value(
            item,
            "duration"
        )

        text = get_item_value(
            item,
            "text"
        )

        if start is None or duration is None:

            raise ValueError(
                "Transcript item has no timing information."
            )

        start = float(start)

        duration = float(duration)

        if start < 0 or duration <= 0:

            raise ValueError(
                "Invalid transcript timing."
            )

        end = start + duration

        text = str(
            text or ""
        ).strip()

        if not text:

            continue

        index = len(blocks) + 1

        blocks.append(

            f"{index}\n"
            f"{format_timestamp(start)} --> "
            f"{format_timestamp(end)}\n"
            f"{text}"

        )

    if not blocks:

        raise ValueError(
            "Transcript contains no usable subtitle segments."
        )

    return "\n\n".join(blocks) + "\n"


# =====================================================
# VALIDATE SRT
# =====================================================

def validate_srt_content(content):

    if not isinstance(content, str):

        return False

    content = content.lstrip(
        "\ufeff"
    ).strip()

    if not content:

        return False

    content = content.replace(
        "\r\n",
        "\n"
    ).replace(
        "\r",
        "\n"
    )

    blocks = re.split(
        r"\n[ \t]*\n+",
        content
    )

    if not blocks:

        return False

    for index, block in enumerate(
        blocks,
        start=1
    ):

        lines = block.split("\n")

        if len(lines) < 3:

            logger.warning(
                "Invalid SRT block: %s",
                index
            )

            return False

        if not lines[0].strip().isdigit():

            return False

        timestamp_line = lines[1].strip()

        parts = timestamp_line.split(
            "-->"
        )

        if len(parts) != 2:

            return False

        try:

            start = timestamp_to_milliseconds(
                parts[0].strip()
            )

            end = timestamp_to_milliseconds(
                parts[1].strip()
            )

        except ValueError:

            return False

        if end <= start:

            return False

        subtitle_text = "\n".join(
            lines[2:]
        ).strip()

        if not subtitle_text:

            return False

    return True


# =====================================================
# SAFE SAVE
# =====================================================

def save_transcript(video_id, transcript):

    if not VIDEO_ID_PATTERN.fullmatch(
        str(video_id)
    ):

        raise ValueError(
            "Invalid YouTube video ID."
        )

    prepare_directory()

    content = transcript_to_srt(
        transcript
    )

    if not validate_srt_content(content):

        raise ValueError(
            "Generated SRT failed validation."
        )

    output_path = os.path.join(
        OUTPUT_DIR,
        f"{video_id}.en.srt"
    )

    temp_path = None

    try:

        with tempfile.NamedTemporaryFile(

            mode="w",

            encoding=SUBTITLE_ENCODING,

            newline="\n",

            dir=OUTPUT_DIR,

            delete=False

        ) as temp_file:

            temp_file.write(content)

            temp_file.flush()

            os.fsync(
                temp_file.fileno()
            )

            temp_path = temp_file.name

        os.replace(
            temp_path,
            output_path
        )

    except Exception:

        if (
            temp_path
            and os.path.exists(temp_path)
        ):

            os.remove(temp_path)

        raise

    logger.info(
        "Transcript saved: %s",
        output_path
    )

    return output_path


# =====================================================
# FIND EXISTING ENGLISH SUBTITLE
# =====================================================

def find_existing_subtitle(video_id):

    prepare_directory()

    patterns = [
        os.path.join(
            OUTPUT_DIR,
            f"{video_id}.en.srt"
        ),

        os.path.join(
            OUTPUT_DIR,
            f"{video_id}.en-US.srt"
        ),

        os.path.join(
            OUTPUT_DIR,
            f"{video_id}.en-GB.srt"
        ),

        os.path.join(
            OUTPUT_DIR,
            f"{video_id}.en-orig.srt"
        ),
    ]

    for path in patterns:

        if (
            os.path.isfile(path)
            and os.path.getsize(path) > 0
        ):

            try:

                with open(
                    path,
                    "r",
                    encoding=SUBTITLE_ENCODING
                ) as file:

                    content = file.read()

                if validate_srt_content(content):

                    return path

            except Exception as error:

                logger.warning(
                    "Existing subtitle is invalid: %s",
                    error
                )

    return None


# =====================================================
# METHOD 1: YOUTUBE TRANSCRIPT API
# =====================================================

def download_with_transcript_api(video_id):

    logger.info(
        "Using YouTube Transcript API: %s",
        video_id
    )

    api = YouTubeTranscriptApi()

    transcript = api.fetch(
        video_id,
        languages=SUPPORTED_LANGUAGES
    )

    transcript = list(transcript)

    if not transcript:

        raise ValueError(
            "YouTube transcript is empty."
        )

    return save_transcript(
        video_id,
        transcript
    )


# =====================================================
# METHOD 2: YT-DLP FALLBACK
# =====================================================

def download_with_ytdlp(video_id):

    prepare_directory()

    url = (
        f"https://www.youtube.com/watch?v={video_id}"
    )

    output_template = os.path.join(
        OUTPUT_DIR,
        "%(id)s.%(ext)s"
    )

    options = {

        "skip_download": True,

        "writesubtitles": True,

        "writeautomaticsub": True,

        "subtitleslangs": SUPPORTED_LANGUAGES,

        "subtitlesformat": "srt/best",

        "outtmpl": output_template,

        "quiet": True,

        "no_warnings": True,

        "ignoreerrors": False,

        "socket_timeout": REQUEST_TIMEOUT,

        "retries": RETRY_COUNT,

        "fragment_retries": RETRY_COUNT,

        "sleep_interval": RETRY_DELAY,

        "overwrites": False,

    }

    logger.info(
        "Using yt-dlp fallback: %s",
        video_id
    )

    with yt_dlp.YoutubeDL(options) as downloader:

        downloader.download([
            url
        ])

    # بررسی نام‌های احتمالی خروجی

    possible_files = glob.glob(
        os.path.join(
            OUTPUT_DIR,
            f"{video_id}.*.srt"
        )
    )

    language_priority = [
        ".en.srt",
        ".en-US.srt",
        ".en-GB.srt",
        ".en-orig.srt",
    ]

    selected_file = None

    for suffix in language_priority:

        for path in possible_files:

            if path.endswith(suffix):

                try:

                    with open(
                        path,
                        "r",
                        encoding=SUBTITLE_ENCODING
                    ) as file:

                        content = file.read()

                    if validate_srt_content(content):

                        selected_file = path

                        break

                except Exception:

                    continue

        if selected_file:

            break

    if not selected_file:

        raise FileNotFoundError(
            "No valid English SRT subtitle was downloaded."
        )

    output_path = os.path.join(
        OUTPUT_DIR,
        f"{video_id}.en.srt"
    )

    if os.path.abspath(
        selected_file
    ) != os.path.abspath(
        output_path
    ):

        os.replace(
            selected_file,
            output_path
        )

    return output_path


# =====================================================
# DOWNLOAD CONTROLLER
# =====================================================

def download_transcript(video_id):

    if not VIDEO_ID_PATTERN.fullmatch(
        str(video_id)
    ):

        raise ValueError(
            "Invalid YouTube video ID."
        )

    errors = []

    # بررسی فایل موجود

    existing = find_existing_subtitle(
        video_id
    )

    if existing:

        canonical_path = os.path.join(
            OUTPUT_DIR,
            f"{video_id}.en.srt"
        )

        if os.path.abspath(
            existing
        ) != os.path.abspath(
            canonical_path
        ):

            shutil.copy2(
                existing,
                canonical_path
            )

        return canonical_path

    # روش اول

    try:

        return download_with_transcript_api(
            video_id
        )

    except Exception as error:

        errors.append(
            f"Transcript API: {error}"
        )

        logger.warning(
            "Transcript API failed: %s",
            error
        )

    # روش دوم

    try:

        return download_with_ytdlp(
            video_id
        )

    except Exception as error:

        errors.append(
            f"yt-dlp: {error}"
        )

        logger.warning(
            "yt-dlp failed: %s",
            error
        )

    raise RuntimeError(
        "\n".join(errors)
    )


# =====================================================
# VIDEO PROCESSOR
# =====================================================

def process_video(video):

    if not isinstance(video, dict):

        raise TypeError(
            "Video must be a dictionary."
        )

    # تصمیم دستی مسدودسازی حفظ می‌شود.

    if video.get(
        "permission_status"
    ) == "blocked":

        logger.info(
            "Video skipped because it was blocked by user."
        )

        return video

    url = video.get(
        "url",
        ""
    )

    video_id = extract_video_id(
        url
    )

    if not video_id:

        video["subtitle_download_status"] = "failed"

        video["subtitle_download_error"] = (
            "Invalid or unsupported YouTube URL."
        )

        return video

    try:

        output_path = download_transcript(
            video_id
        )

        video["subtitle_download_status"] = "completed"

        video["original_subtitle_path"] = output_path

        video["subtitle_download_error"] = None

        logger.info(
            "Subtitle downloaded successfully: %s",
            video_id
        )

    except Exception as error:

        video["subtitle_download_status"] = "unavailable"

        video["subtitle_download_error"] = str(
            error
        )

        logger.warning(
            "Subtitle download unavailable for %s: %s",
            video_id,
            error
        )

    return video


# =====================================================
# BATCH PROCESSOR
# =====================================================

def download_pending_transcripts(videos):

    if not isinstance(videos, list):

        raise TypeError(
            "Videos must be a list."
        )

    prepare_directory()

    for video in videos:

        if not isinstance(video, dict):

            continue

        # فقط ویدئوهای مسدودشده حذف می‌شوند.
        # needs_review همچنان قابل پردازش داخلی است.

        if video.get(
            "permission_status"
        ) == "blocked":

            continue

        if video.get(
            "subtitle_download_status"
        ) == "completed":

            existing_path = video.get(
                "original_subtitle_path"
            )

            if (
                existing_path
                and os.path.isfile(existing_path)
                and os.path.getsize(existing_path) > 0
            ):

                continue

        process_video(
            video
        )

    return videos


# =====================================================
# STATISTICS
# =====================================================

def get_download_statistics(videos):

    completed = 0

    unavailable = 0

    failed = 0

    blocked = 0

    for video in videos:

        if not isinstance(video, dict):

            continue

        status = video.get(
            "subtitle_download_status"
        )

        if video.get(
            "permission_status"
        ) == "blocked":

            blocked += 1

        elif status == "completed":

            completed += 1

        elif status == "unavailable":

            unavailable += 1

        elif status == "failed":

            failed += 1

    return {

        "total": len(videos),

        "completed": completed,

        "unavailable": unavailable,

        "failed": failed,

        "blocked": blocked,

        "version": VERSION

    }
