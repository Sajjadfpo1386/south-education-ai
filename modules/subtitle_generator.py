import re
import logging
from pathlib import Path

from modules.translator import translate_text

logger = logging.getLogger(__name__)


TIMESTAMP_PATTERN = re.compile(
    r"(\d{2}:\d{2}:\d{2},\d{3})\s*-->\s*"
    r"(\d{2}:\d{2}:\d{2},\d{3})"
)


def parse_srt(content):
    """Parse SRT content into subtitle entries."""

    blocks = re.split(
        r"\n\s*\n",
        content.strip()
    )

    entries = []

    for block in blocks:

        lines = block.strip().splitlines()

        if len(lines) < 3:
            continue

        timestamp_index = None

        for index, line in enumerate(lines):

            if TIMESTAMP_PATTERN.search(line):
                timestamp_index = index
                break

        if timestamp_index is None:
            continue

        match = TIMESTAMP_PATTERN.search(
            lines[timestamp_index]
        )

        start_time = match.group(1)
        end_time = match.group(2)

        text = "\n".join(
            lines[timestamp_index + 1:]
        ).strip()

        if not text:
            continue

        entries.append({
            "start": start_time,
            "end": end_time,
            "text": text
        })

    return entries


def generate_persian_srt(english_srt):

    if not english_srt:
        return None

    entries = parse_srt(english_srt)

    if not entries:
        logger.warning("No valid SRT entries found.")
        return None

    output = []

    for index, entry in enumerate(entries, start=1):

        translated = translate_text(
            entry["text"]
        )

        if not translated:

            logger.warning(
                "Subtitle translation failed at entry %s",
                index
            )

            return None

        output.append(
            str(index)
        )

        output.append(
            f"{entry['start']} --> {entry['end']}"
        )

        output.append(
            translated
        )

        output.append("")

    return "\n".join(output).strip() + "\n"


def save_persian_srt(video_id, english_srt):

    persian_srt = generate_persian_srt(
        english_srt
    )

    if not persian_srt:
        return None

    output_dir = Path("data/subtitles")

    output_dir.mkdir(
        parents=True,
        exist_ok=True
    )

    output_file = output_dir / f"{video_id}.fa.srt"

    output_file.write_text(
        persian_srt,
        encoding="utf-8"
    )

    logger.info(
        "Persian subtitle saved: %s",
        output_file
    )

    return str(output_file)


def process_video_subtitle(video, english_srt=None):

    if not english_srt:

        video["subtitle_status"] = "waiting_for_transcript"

        return video

    output_file = save_persian_srt(
        video.get("id", "unknown"),
        english_srt
    )

    if output_file:

        video["subtitle_status"] = "completed"

        video["persian_subtitle_file"] = output_file

    else:

        video["subtitle_status"] = "failed"

    return video
