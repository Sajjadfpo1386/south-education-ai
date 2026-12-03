import os
import re
import logging

from youtube_transcript_api import YouTubeTranscriptApi

logger = logging.getLogger(__name__)

VERSION = "6.0"

OUTPUT_DIR = "data/subtitles/original"


# =====================================================
# استخراج شناسه ویدئو
# =====================================================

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


# =====================================================
# تبدیل ثانیه به زمان SRT
# =====================================================

def format_timestamp(seconds):

    milliseconds = int(
        round(seconds * 1000)
    )

    hours = milliseconds // 3600000
    milliseconds %= 3600000

    minutes = milliseconds // 60000
    milliseconds %= 60000

    secs = milliseconds // 1000
    milliseconds %= 1000

    return (
        f"{hours:02}:{minutes:02}:"
        f"{secs:02},{milliseconds:03}"
    )


# =====================================================
# تبدیل متن به SRT
# =====================================================

def transcript_to_srt(transcript):

    blocks = []

    for index, item in enumerate(
        transcript,
        start=1
    ):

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


# =====================================================
# ذخیره زیرنویس
# =====================================================

def save_transcript(video_id, transcript):

    os.makedirs(
        OUTPUT_DIR,
        exist_ok=True
    )

    output_path = os.path.join(
        OUTPUT_DIR,
        f"{video_id}.en.srt"
    )

    content = transcript_to_srt(transcript)

    with open(
        output_path,
        "w",
        encoding="utf-8-sig"
    ) as file:

        file.write(content)

    return output_path


# =====================================================
# دریافت زیرنویس انگلیسی
# =====================================================

def download_transcript(video_id):

    api = YouTubeTranscriptApi()

    transcript = api.fetch(
        video_id,
        languages=["en"]
    )

    return list(transcript)


# =====================================================
# پردازش یک ویدئو
# =====================================================

def process_video(video):

    url = video.get("url", "")

    video_id = extract_video_id(url)

    if not video_id:

        video["subtitle_download_status"] = "failed"

        video["subtitle_download_error"] = (
            "Invalid YouTube URL"
        )

        return video

    output_path = os.path.join(
        OUTPUT_DIR,
        f"{video_id}.en.srt"
    )

    if os.path.exists(output_path):

        video["subtitle_download_status"] = "completed"
        video["original_subtitle_path"] = output_path

        return video

    try:

        transcript = download_transcript(video_id)

        if not transcript:

            raise ValueError(
                "Empty transcript"
            )

        output_path = save_transcript(
            video_id,
            transcript
        )

        video["subtitle_download_status"] = "completed"
        video["original_subtitle_path"] = output_path
        video["subtitle_download_error"] = None

        logger.info(
            "Transcript downloaded: %s",
            video_id
        )

    except Exception as error:

        video["subtitle_download_status"] = "unavailable"
        video["subtitle_download_error"] = str(error)

        logger.warning(
            "Transcript unavailable for %s: %s",
            video_id,
            error
        )

    return video


# =====================================================
# پردازش گروهی
# =====================================================

def download_pending_transcripts(videos):

    for video in videos:

        if video.get(
            "subtitle_download_status"
        ) == "completed":

            continue

        if video.get(
            "permission_status"
        ) == "blocked":

            continue

        process_video(video)

    return videos
