import re
import html
import logging

from datetime import datetime, timezone
from collections import Counter

from config import MAX_SUMMARY_LENGTH


logger = logging.getLogger(__name__)

VERSION = "6.2"


# =====================================================
# تنظیمات
# =====================================================

SUMMARY_SENTENCE_LIMIT = 3
KEY_POINTS_LIMIT = 5
MIN_SENTENCE_LENGTH = 20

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

    text = html.unescape(str(text or ""))

    text = re.sub(
        r"<script\b[^>]*>.*?</script>",
        " ",
        text,
        flags=re.IGNORECASE | re.DOTALL
    )

    text = re.sub(
        r"<style\b[^>]*>.*?</style>",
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

    text = clean_text(text)

    if not text:
        return []

    raw_sentences = re.split(
        r"(?<=[.!?؟])\s+",
        text
    )

    sentences = []

    for sentence in raw_sentences:

        sentence = sentence.strip()

        if len(sentence) >= MIN_SENTENCE_LENGTH:
            sentences.append(sentence)

    # اگر متن جمله‌بندی مشخصی نداشته باشد،
    # کل متن را به‌عنوان یک جمله در نظر می‌گیریم.
    if not sentences and len(text) >= MIN_SENTENCE_LENGTH:
        sentences = [text]

    return sentences


# =====================================================
# استخراج کلمات مهم
# =====================================================

def tokenize(text):
    """Extract meaningful words from text."""

    words = re.findall(
        r"[a-zA-Zآ-ی۰-۹0-9]+",
        str(text or "").lower()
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

    if not sentences:
        return []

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

        # جمله‌های بسیار کوتاه
        if len(sentence) < 45:
            score *= 0.7

        # جمله‌های بسیار طولانی
        if len(sentence) > 350:
            score *= 0.8

        scored.append(
            (score, index, sentence)
        )

    return scored


# =====================================================
# استخراج نکات کلیدی
# =====================================================

def extract_key_points(text, limit=KEY_POINTS_LIMIT):
    """Extract important sentences as key points."""

    sentences = split_sentences(text)

    if not sentences:
        return []

    scored = score_sentences(sentences)

    if not scored:
        return []

    scored.sort(
        key=lambda item: item[0],
        reverse=True
    )

    selected = []
    seen = set()

    for item in scored:

        sentence = item[2]
        normalized = sentence.lower()

        if normalized in seen:
            continue

        seen.add(normalized)
        selected.append(item)

        if len(selected) >= limit:
            break

    # حفظ ترتیب اصلی متن
    selected.sort(
        key=lambda item: item[1]
    )

    return [
        item[2]
        for item in selected
    ]


# =====================================================
# انتخاب جمله‌های خلاصه
# =====================================================

def select_summary_sentences(
    scored,
    sentence_limit=SUMMARY_SENTENCE_LIMIT
):
    """Select important sentences while preserving original order."""

    if not scored:
        return []

    ranked = sorted(
        scored,
        key=lambda item: item[0],
        reverse=True
    )

    selected = ranked[:sentence_limit]

    selected.sort(
        key=lambda item: item[1]
    )

    return [
        item[2]
        for item in selected
    ]


# =====================================================
# محدودسازی طول خلاصه
# =====================================================

def limit_summary_length(summary):
    """Limit summary to configured maximum length."""

    try:
        max_length = int(MAX_SUMMARY_LENGTH)
    except (TypeError, ValueError):
        max_length = 1200

    if max_length <= 0:
        max_length = 1200

    summary = str(summary or "").strip()

    if len(summary) <= max_length:
        return summary

    summary = summary[:max_length]

    # جلوگیری از باقی ماندن نیمه یک کلمه
    last_space = summary.rfind(" ")

    if last_space > max_length * 0.7:
        summary = summary[:last_space]

    return summary.strip()


# =====================================================
# تولید خلاصه
# =====================================================

def create_summary(video):
    """Create an extractive Persian summary for one video."""

    if not isinstance(video, dict):
        logger.error(
            "Invalid video data received by summarizer."
        )

        return video

    video_id = video.get("id", "unknown")

    permission_status = video.get(
        "permission_status",
        "needs_review"
    )

    # =================================================
    # جلوگیری از پردازش ویدئوی مسدودشده
    # =================================================

    if permission_status == "blocked":

        video["summary_status"] = "blocked_by_user"

        logger.info(
            "Summary skipped for blocked video: %s",
            video_id
        )

        return video

    # =================================================
    # جلوگیری از خلاصه‌سازی تکراری
    # =================================================

    if video.get("summary_status") == "completed":
        return video

    # =================================================
    # دریافت عنوان
    # =================================================

    title = (
        video.get("persian_title")
        or video.get("title")
        or ""
    )

    # =================================================
    # انتخاب منبع فارسی
    # =================================================

    source_text = (
        video.get("persian_transcript")
        or video.get("persian_description")
        or video.get("persian_summary_source")
        or ""
    )

    source_text = clean_text(source_text)

    if not source_text:

        video["summary_status"] = (
            "waiting_for_persian_text"
        )

        logger.info(
            "Persian text is not available for %s",
            video_id
        )

        return video

    # =================================================
    # تقسیم متن
    # =================================================

    sentences = split_sentences(source_text)

    if not sentences:

        video["summary_status"] = "failed"

        logger.warning(
            "No valid sentences found for %s",
            video_id
        )

        return video

    # =================================================
    # امتیازدهی
    # =================================================

    scored = score_sentences(sentences)

    if not scored:

        video["summary_status"] = "failed"

        logger.warning(
            "Sentence scoring failed for %s",
            video_id
        )

        return video

    # =================================================
    # انتخاب جمله‌های مهم
    # =================================================

    selected_sentences = select_summary_sentences(
        scored,
        sentence_limit=SUMMARY_SENTENCE_LIMIT
    )

    summary = " ".join(
        selected_sentences
    )

    summary = limit_summary_length(summary)

    if not summary:

        video["summary_status"] = "failed"

        return video

    # =================================================
    # استخراج نکات کلیدی
    # =================================================

    key_points = extract_key_points(
        source_text,
        limit=KEY_POINTS_LIMIT
    )

    # =================================================
    # ذخیره نتیجه
    # =================================================

    video["persian_summary"] = summary

    video["key_points"] = key_points

    video["summary_type"] = "extractive"

    video["summary_status"] = "completed"

    video["summary_title"] = title

    video["summary_created_at"] = (
        datetime.now(timezone.utc).isoformat()
    )

    logger.info(
        "Summary created successfully for video: %s",
        video_id
    )

    return video


# =====================================================
# خلاصه‌سازی همه ویدئوها
# =====================================================

def summarize_all(videos):
    """Summarize all eligible videos."""

    if not isinstance(videos, list):

        logger.error(
            "Invalid videos list received by summarizer."
        )

        return []

    for video in videos:

        if not isinstance(video, dict):
            continue

        permission_status = video.get(
            "permission_status",
            "needs_review"
        )

        # ویدئوهای مسدودشده
        if permission_status == "blocked":

            video["summary_status"] = "blocked_by_user"

            continue

        # خلاصه‌های قبلی دوباره تولید نمی‌شوند.
        if video.get("summary_status") == "completed":
            continue

        try:

            create_summary(video)

        except Exception:

            logger.exception(
                "Summary failed for video: %s",
                video.get("id", "unknown")
            )

            video["summary_status"] = "failed"

    return videos


# =====================================================
# آمار خلاصه‌سازی
# =====================================================

def get_summary_statistics(videos):
    """Return summary processing statistics."""

    if not isinstance(videos, list):
        videos = []

    statistics = {
        "total": len(videos),
        "completed": 0,
        "waiting_for_text": 0,
        "blocked": 0,
        "failed": 0,
        "pending": 0
    }

    for video in videos:

        if not isinstance(video, dict):
            continue

        status = video.get(
            "summary_status",
            "pending"
        )

        if status == "completed":
            statistics["completed"] += 1

        elif status == "waiting_for_persian_text":
            statistics["waiting_for_text"] += 1

        elif status == "blocked_by_user":
            statistics["blocked"] += 1

        elif status == "failed":
            statistics["failed"] += 1

        else:
            statistics["pending"] += 1

    return statistics
