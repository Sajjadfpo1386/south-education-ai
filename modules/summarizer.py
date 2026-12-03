```python
import re
import html
import logging
from collections import Counter

from config import MAX_SUMMARY_LENGTH


logger = logging.getLogger(__name__)

VERSION = "6.1"


STOP_WORDS = {
    "و", "در", "به", "از", "که", "را",
    "با", "برای", "این", "آن", "یک",
    "است", "هست", "می", "شود", "شده",
    "های", "ها", "تا", "اما", "اگر",
    "بر", "نیز", "یا", "هم", "پس",
    "the", "and", "for", "with", "from",
    "this", "that", "are", "was", "were",
    "you", "your", "our", "will", "of",
    "to", "in", "on", "is", "it", "as"
}


MANUAL_STATUSES = {
    "approved",
    "blocked"
}


# =====================================================
# پاک‌سازی متن
# =====================================================

def clean_text(text):
    """Remove HTML tags and unnecessary content."""

    text = html.unescape(
        str(text or "")
    )

    text = re.sub(
        r"<script.*?</script>",
        " ",
        text,
        flags=re.IGNORECASE | re.DOTALL
    )

    text = re.sub(
        r"<style.*?</style>",
        " ",
        text,
        flags=re.IGNORECASE | re.DOTALL
    )

    text = re.sub(
        r"<[^>]+>",
        " ",
        text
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


# =====================================================
# تقسیم متن به جمله‌ها
# =====================================================

def split_sentences(text):
    """Split text into meaningful sentences."""

    sentences = re.split(
        r"(?<=[.!?؟])\s+",
        text
    )

    return [
        sentence.strip()
        for sentence in sentences
        if len(sentence.strip()) > 20
    ]


# =====================================================
# استخراج کلمات مهم
# =====================================================

def tokenize(text):
    """Extract meaningful words from text."""

    words = re.findall(
        r"[a-zA-Zآ-ی۰-۹0-9]+",
        text.lower()
    )

    return [
        word
        for word in words
        if len(word) > 2
        and word not in STOP_WORDS
    ]


# =====================================================
# امتیازدهی جمله‌ها
# =====================================================

def score_sentences(sentences):
    """Score sentences based on word importance."""

    word_frequency = Counter()

    sentence_words = []

    for sentence in sentences:

        words = tokenize(sentence)

        sentence_words.append(words)

        word_frequency.update(words)

    if not word_frequency:
        return []

    max_frequency = max(
        word_frequency.values()
    )

    scored = []

    for index, sentence in enumerate(sentences):

        words = sentence_words[index]

        if not words:
            continue

        score = sum(
            word_frequency[word] / max_frequency
            for word in words
        )

        # جمله‌های بسیار کوتاه امتیاز کمتری می‌گیرند.
        if len(sentence) < 45:
            score *= 0.7

        # جمله‌های بیش از حد طولانی جریمه می‌شوند.
        if len(sentence) > 350:
            score *= 0.8

        scored.append(
            (score, index, sentence)
        )

    return scored


# =====================================================
# استخراج نکات کلیدی
# =====================================================

def extract_key_points(text, limit=5):
    """Extract important sentences as key points."""

    sentences = split_sentences(text)

    if not sentences:
        return []

    scored = score_sentences(
        sentences
    )

    scored.sort(
        key=lambda item: item[0],
        reverse=True
    )

    selected = scored[:limit]

    # حفظ ترتیب اصلی جمله‌ها
    selected.sort(
        key=lambda item: item[1]
    )

    return [
        item[2]
        for item in selected
    ]


# =====================================================
# تولید خلاصه
# =====================================================

def create_summary(video):
    """Create an extractive Persian summary."""

    permission_status = video.get(
        "permission_status",
        "needs_review"
    )

    # ویدئوهای مسدودشده پردازش نمی‌شوند.
    if permission_status == "blocked":

        video["summary_status"] = "blocked_by_user"

        return video

    # عنوان فارسی
    title = video.get(
        "persian_title",
        video.get("title", "")
    )

    # فقط از متن فارسی استفاده می‌کنیم.
    source_text = (
        video.get("persian_transcript")
        or video.get("persian_description")
        or video.get("persian_summary_source")
        or ""
    )

    source_text = clean_text(
        source_text
    )

    if not source_text:

        video["summary_status"] = (
            "waiting_for_persian_text"
        )

        logger.info(
            "Persian text is not available for %s",
            video.get("id")
        )

        return video

    sentences = split_sentences(
        source_text
    )

    if not sentences:

        video["summary_status"] = "failed"

        return video

    # امتیازدهی جمله‌ها
    scored = score_sentences(
        sentences
    )

    if not scored:

        video["summary_status"] = "failed"

        return video

    # انتخاب جمله‌های مهم
    scored.sort(
        key=lambda item: item[0],
        reverse=True
    )

    selected = scored[:3]

    # حفظ ترتیب اصلی متن
    selected.sort(
        key=lambda item: item[1]
    )

    summary = " ".join(
        item[2]
        for item in selected
    )

    summary = summary[
        :MAX_SUMMARY_LENGTH
    ].strip()

    # استخراج نکات کلیدی
    key_points = extract_key_points(
        source_text,
        limit=5
    )

    if not summary:

        video["summary_status"] = "failed"

        return video

    video["persian_summary"] = summary

    video["key_points"] = key_points

    video["summary_type"] = "extractive"

    video["summary_status"] = "completed"

    video["summary_title"] = title

    video["summary_created_at"] = (
        __import__("datetime").datetime.now(
            __import__("datetime").timezone.utc
        ).isoformat()
    )

    logger.info(
        "Summary created for video: %s",
        video.get("id")
    )

    return video


# =====================================================
# خلاصه‌سازی همه ویدئوها
# =====================================================

def summarize_all(videos):
    """Summarize all eligible videos."""

    for video in videos:

        if not isinstance(video, dict):
            continue

        if video.get("permission_status") == "blocked":

            video["summary_status"] = "blocked_by_user"

            continue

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
```
