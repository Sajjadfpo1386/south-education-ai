import os
import re
import glob
import logging
import shutil

from youtube_transcript_api import YouTubeTranscriptApi
import yt_dlp

logger = logging.getLogger(__name__)

VERSION = "6.1"

OUTPUT_DIR = "data/subtitles/original"


def extract_video_id(url):
    patterns = [
        r"(?:youtube\.com/watch\?v=)([A-Za-z0-9_-]{11})",
        r"(?:youtu\.be/)([A-Za-z0-9_-]{11})",
        r"(?:youtube\.com/embed/)([A-Za-z0-9_-]{11})",
        r"(?:youtube\.com/shorts/)([A-Za-z0-9_-]{11})",
    ]

    for pattern in patterns:
        match = re.search(pattern, url)
        if match:
            return match.group(1)

    return None


def format_timestamp(seconds):
    milliseconds = int(round(seconds * 1000))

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


def transcript_to_srt(transcript):
    blocks = []

    for index, item in enumerate(transcript, start=1):
        start = float(item.start)
        duration = float(item.duration)
        end = start + duration

        text = str(item.text).strip()

        if not text:
            continue

        blocks.append(
            f"{index}\n"
            f"{format_timestamp(start)} --> "
            f"{format_timestamp(end)}\n"
            f"{text}"
        )

    return "\n\n".join(blocks) + "\n"


def save_transcript(video_id, transcript):
    os.makedirs(OUTPUT_DIR, exist_ok=True)

    output_path = os.path.join(
        OUTPUT_DIR,
        f"{video_id}.en.srt"
    )

    content = transcript_to_srt(transcript)

    with open(output_path, "w", encoding="utf-8-sig") as file:
        file.write(content)

    return output_path


# =====================================================
# METHOD 1: YOUTUBE TRANSCRIPT API
# =====================================================

def download_with_transcript_api(video_id):
    api = YouTubeTranscriptApi()

    transcript = api.fetch(
        video_id,
        languages=["en", "en-US", "en-GB"]
    )

    transcript = list(transcript)

    if not transcript:
        raise ValueError("Empty transcript")

    return save_transcript(video_id, transcript)


# =====================================================
# METHOD 2: YT-DLP FALLBACK
# =====================================================

def download_with_ytdlp(video_id):
    os.makedirs(OUTPUT_DIR, exist_ok=True)

    url = f"https://www.youtube.com/watch?v={video_id}"

    output_template = os.path.join(
        OUTPUT_DIR,
        "%(id)s.%(ext)s"
    )

    options = {
        "skip_download": True,
        "writesubtitles": True,
        "writeautomaticsub": True,
        "subtitleslangs": ["en", "en-US", "en-GB"],
        "subtitlesformat": "srt/best",
        "convertsubtitles": "srt",
        "outtmpl": output_template,
        "quiet": True,
        "no_warnings": True,
        "ignoreerrors": False,
        "socket_timeout": 30,
        "retries": 2,
        "fragment_retries": 2,
    }

    with yt_dlp.YoutubeDL(options) as downloader:
        downloader.download([url])

    possible_files = glob.glob(
        os.path.join(OUTPUT_DIR, f"{video_id}*.srt")
    )

    possible_files = [
        path for path in possible_files
        if ".en" in os.path.basename(path).lower()
    ]

    if not possible_files:
        raise FileNotFoundError(
            "yt-dlp could not find an English SRT subtitle."
        )

    source_path = possible_files[0]

    output_path = os.path.join(
        OUTPUT_DIR,
        f"{video_id}.en.srt"
    )

    if os.path.abspath(source_path) != os.path.abspath(output_path):
        shutil.move(source_path, output_path)

    if not os.path.getsize(output_path):
        raise ValueError("Downloaded subtitle file is empty.")

    return output_path


# =====================================================
# DOWNLOAD CONTROLLER
# =====================================================

def download_transcript(video_id):
    errors = []

    # First attempt
    try:
        logger.info(
            "Trying YouTube Transcript API: %s",
            video_id
        )

        return download_with_transcript_api(video_id)

    except Exception as error:
        errors.append(
            f"Transcript API: {error}"
        )

        logger.warning(
            "Transcript API failed for %s: %s",
            video_id,
            error
        )

    # Second attempt
    try:
        logger.info(
            "Trying yt-dlp fallback: %s",
            video_id
        )

        return download_with_ytdlp(video_id)

    except Exception as error:
        errors.append(
            f"yt-dlp: {error}"
        )

        logger.warning(
            "yt-dlp failed for %s: %s",
            video_id,
            error
        )

    raise RuntimeError(
        "\n".join(errors)
    )


# =====================================================
# VIDEO PROCESSOR
# =====================================================

def process_video(video):
    url = video.get("url", "")

    video_id = extract_video_id(url)

    if not video_id:
        video["subtitle_download_status"] = "failed"
        video["subtitle_download_error"] = "Invalid YouTube URL"
        return video

    output_path = os.path.join(
        OUTPUT_DIR,
        f"{video_id}.en.srt"
    )

    if os.path.exists(output_path) and os.path.getsize(output_path) > 0:
        video["subtitle_download_status"] = "completed"
        video["original_subtitle_path"] = output_path
        video["subtitle_download_error"] = None
        return video

    try:
        output_path = download_transcript(video_id)

        video["subtitle_download_status"] = "completed"
        video["original_subtitle_path"] = output_path
        video["subtitle_download_error"] = None

        logger.info(
            "Subtitle downloaded successfully: %s",
            video_id
        )

    except Exception as error:
        video["subtitle_download_status"] = "unavailable"
        video["subtitle_download_error"] = str(error)

        logger.warning(
            "All subtitle methods failed for %s: %s",
            video_id,
            error
        )

    return video


# =====================================================
# BATCH PROCESSOR
# =====================================================

def download_pending_transcripts(videos):
    for video in videos:

        if video.get("subtitle_download_status") == "completed":
            continue

        if video.get("permission_status") == "blocked":
            continue

        process_video(video)

    return videos
