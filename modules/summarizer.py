import re
import logging

from config import MAX_SUMMARY_LENGTH

logger = logging.getLogger(__name__)


STOP_WORDS = {
    "و", "در", "به", "از", "که", "را",
    "با", "برای", "این", "آن", "یک",
    "است", "هست", "می", "شود", "شده",
    "the", "and", "for", "with", "from",
    "this", "that", "are", "was", "were",
    "you", "your", "our", "will"
}


def clean_text(text):
    """Remove HTML tags and unnecessary whitespace."""

    text = re.sub(
        r"<[^>]+>",
        " ",
        str(text or "")
    )

    text = re.sub(
        r"https?://\S+",
        " ",
        text
    )

    text = re.sub(
        r"\s+",
        " ",
        text
    )

    return text.strip()


def split_sentences(text):
    """Split text into sentences."""

    sentences = re.split(
        r"(?<=[.!?؟])\s+",
        text
    )

    return [
        sentence.strip()
        for sentence in sentences
        if len(sentence.strip()) > 20
    ]


def extract_key_points(text, limit=5):
    """Extract useful sentences as key points."""

    sentences = split_sentences(text)

    if not sentences:
        return []

    keywords = [
        "artificial intelligence",
        "machine learning",
        "deep learning",
        "transformer",
        "robot",
        "circuit",
        "neural network",
        "هوش مصنوعی",
        "یادگیری ماشین",
        "یادگیری عمیق",
        "ترنسفورمر",
        "ربات",
        "مدار",
        "شبکه عصبی"
    ]

    scored = []

    for index, sentence in enumerate(sentences):

        lower = sentence.lower()

        score = 0

        for keyword in keywords:

            if keyword in lower:
                score += 2

        if len(sentence) > 45:
            score += 1

        # در صورت امتیاز برابر، ترتیب اصلی حفظ می‌شود.
        scored.append(
            (score, -index, sentence)
        )

    scored.sort(reverse=True)

    selected = [
        item[2]
        for item in scored[:limit]
    ]

    return selected


def create_summary(video):

    title = video.get(
        "persian_title",
        video.get("title", "")
    )

    description = video.get(
        "persian_description",
        ""
    )

    source_text = clean_text(description)

    if not source_text:

        video["summary_status"] = "waiting_for_description"

        return video

    sentences = split_sentences(source_text)

    if not sentences:

        video["summary_status"] = "failed"

        return video

    # خلاصه استخراجی است، نه تولیدشده توسط مدل زبانی.
    summary = " ".join(sentences[:3])

    summary = summary[:MAX_SUMMARY_LENGTH].strip()

    key_points = extract_key_points(
        source_text,
        limit=5
    )

    video["persian_summary"] = summary

    video["key_points"] = key_points

    video["summary_type"] = "extractive"

    video["summary_status"] = "completed"

    video["summary_title"] = title

    logger.info(
        "Summary created for video: %s",
        video.get("id")
    )

    return video


def summarize_all(videos):

    for video in videos:

        if video.get("summary_status") == "completed":
            continue

        try:

            create_summary(video)

        except Exception:

            logger.exception(
                "Summary failed for %s",
                video.get("id")
            )

            video["summary_status"] = "failed"

    return videos
