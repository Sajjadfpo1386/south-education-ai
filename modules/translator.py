import re
import time
import html
import logging
import requests

from config import (
    MAX_TRANSLATIONS_PER_RUN,
    TRANSLATION_TIMEOUT,
    SOURCE_LANGUAGE,
    TARGET_LANGUAGE,
    RETRY_COUNT,
    RETRY_DELAY,
)

logger = logging.getLogger(__name__)

VERSION = "5.12"

GOOGLE_URL = "https://translate.googleapis.com/translate_a/single"
MYMEMORY_URL = "https://api.mymemory.translated.net/get"

HEADERS = {
    "User-Agent": "Mozilla/5.0 SouthEducationAI/5.12"
}

SESSION = requests.Session()
SESSION.headers.update(HEADERS)


# =====================================================
# واژه‌نامه تخصصی
# =====================================================

GLOSSARY = {
    "Large Language Models": "مدل‌های زبانی بزرگ",
    "Large Language Model": "مدل زبانی بزرگ",
    "Diffusion Language Models": "مدل‌های زبانی مبتنی بر انتشار",
    "Diffusion LLMs": "مدل‌های زبانی بزرگ مبتنی بر انتشار",
    "Autoregressive Paradigm": "الگوی خودرگرسیو",
    "Reinforcement Learning": "یادگیری تقویتی",
    "Natural Language Processing": "پردازش زبان طبیعی",
    "Computer Vision": "بینایی ماشین",
    "Machine Learning": "یادگیری ماشین",
    "Deep Learning": "یادگیری عمیق",
    "Artificial Intelligence": "هوش مصنوعی",
    "Neural Networks": "شبکه‌های عصبی",
    "Neural Network": "شبکه عصبی",
    "Transformer Architecture": "معماری ترنسفورمر",
    "Transformers": "ترنسفورمرها",
    "Transformer": "ترنسفورمر",
    "Inference Speed": "سرعت استنتاج",
    "Training Signal": "سیگنال آموزشی",
    "Training": "آموزش",
    "Inference": "استنتاج",
    "Continuous Diffusion": "انتشار پیوسته",
    "Discrete Diffusion": "انتشار گسسته",
    "Masked Diffusion": "انتشار مبتنی بر ماسک",
    "Masking": "ماسک‌گذاری",
    "Loss Function": "تابع زیان",
    "Objective Function": "تابع هدف",
    "Dataset": "مجموعه داده",
    "Algorithm": "الگوریتم",
    "Open Source": "متن‌باز",
    "Introduction": "مقدمه",
    "Conclusion": "جمع‌بندی",
    "Discussion": "بحث و بررسی",
    "Limitations": "محدودیت‌ها",
    "Motivation": "انگیزه",
    "Derivation": "استخراج ریاضی",
    "Lecture": "جلسه",
    "Autumn": "پاییز",
    "Fall": "پاییز",
    "Spring": "بهار",
    "Summer": "تابستان",
    "Winter": "زمستان",
    "Stanford University": "دانشگاه استنفورد",
    "MIT OpenCourseWare": "آموزش آزاد دانشگاه MIT",
}


# =====================================================
# تبدیل اعداد انگلیسی به فارسی
# =====================================================

DIGIT_MAP = str.maketrans(
    "0123456789",
    "۰۱۲۳۴۵۶۷۸۹"
)


def to_persian_digits(text):
    return str(text).translate(DIGIT_MAP)


# =====================================================
# پاک‌سازی متن
# =====================================================

def clean_text(text):
    if not text:
        return ""

    text = html.unescape(str(text))
    text = re.sub(r"<[^>]+>", " ", text)
    text = text.replace("\r\n", "\n")
    text = re.sub(r"[ \t]+", " ", text)

    return text.strip()


def is_persian(text):
    if not text:
        return False

    persian_count = len(
        re.findall(r"[\u0600-\u06FF]", text)
    )

    latin_count = len(
        re.findall(r"[A-Za-z]", text)
    )

    return (
        persian_count >= 3
        and persian_count > latin_count * 0.25
    )


# =====================================================
# جایگزینی اصطلاحات تخصصی
# =====================================================

def apply_glossary(text):
    for english, persian in sorted(
        GLOSSARY.items(),
        key=lambda item: len(item[0]),
        reverse=True
    ):
        pattern = re.compile(
            re.escape(english),
            re.IGNORECASE
        )

        text = pattern.sub(persian, text)

    return text


# =====================================================
# محافظت از لینک‌ها و زمان‌بندی‌ها
# =====================================================

PROTECTED_PATTERN = re.compile(
    r"https?://[^\s]+"
    r"|www\.[^\s]+"
    r"|\b\d{1,2}:\d{2}(?::\d{2})?\b"
    r"|\b[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}\b"
)


def protect_text(text):
    protected = {}

    def replace(match):
        key = f"ZXQKEEP{len(protected)}ZXQ"
        protected[key] = match.group(0)
        return key

    result = PROTECTED_PATTERN.sub(replace, text)

    return result, protected


def restore_text(text, protected):
    for key, value in protected.items():
        text = text.replace(key, value)

    return text


# =====================================================
# تقسیم متن به بخش‌های کوچک
# =====================================================

def split_text(text, max_length=300):
    if len(text) <= max_length:
        return [text]

    sentences = re.split(
        r"(?<=[.!?؟])\s+",
        text
    )

    chunks = []
    current = ""

    for sentence in sentences:

        if len(sentence) > max_length:

            if current:
                chunks.append(current)
                current = ""

            for i in range(0, len(sentence), max_length):
                chunks.append(
                    sentence[i:i + max_length]
                )

            continue

        candidate = (current + " " + sentence).strip()

        if len(candidate) <= max_length:
            current = candidate
        else:
            if current:
                chunks.append(current)

            current = sentence

    if current:
        chunks.append(current)

    return chunks


# =====================================================
# موتور اول: Google
# =====================================================

def translate_google(text):

    params = {
        "client": "gtx",
        "sl": SOURCE_LANGUAGE,
        "tl": TARGET_LANGUAGE,
        "dt": "t",
        "q": text,
    }

    response = SESSION.get(
        GOOGLE_URL,
        params=params,
        timeout=TRANSLATION_TIMEOUT
    )

    response.raise_for_status()

    data = response.json()

    translated = ""

    for item in data[0]:
        if item and item[0]:
            translated += item[0]

    if not translated.strip():
        raise ValueError("Google returned empty translation")

    return translated.strip()


# =====================================================
# موتور دوم: MyMemory
# =====================================================

def translate_mymemory(text):

    params = {
        "q": text,
        "langpair": (
            f"{SOURCE_LANGUAGE}|{TARGET_LANGUAGE}"
        )
    }

    response = SESSION.get(
        MYMEMORY_URL,
        params=params,
        timeout=TRANSLATION_TIMEOUT
    )

    response.raise_for_status()

    data = response.json()

    translated = data.get(
        "responseData", {}
    ).get("translatedText", "")

    translated = clean_text(translated)

    if not translated:
        raise ValueError("MyMemory returned empty translation")

    if "MYMEMORY WARNING" in translated.upper():
        raise ValueError("MyMemory warning")

    return translated


# =====================================================
# اجرای موتورهای ترجمه با تلاش مجدد
# =====================================================

def translate_chunk(text):

    engines = [
        ("Google", translate_google),
        ("MyMemory", translate_mymemory),
    ]

    last_error = None

    for engine_name, engine in engines:

        for attempt in range(RETRY_COUNT + 1):

            try:
                translated = engine(text)

                if not translated.strip():
                    raise ValueError("Empty result")

                logger.info(
                    "Translation successful: %s",
                    engine_name
                )

                return translated

            except Exception as error:

                last_error = error

                logger.warning(
                    "%s failed, attempt %s: %s",
                    engine_name,
                    attempt + 1,
                    error
                )

                if attempt < RETRY_COUNT:
                    time.sleep(
                        RETRY_DELAY * (attempt + 1)
                    )

    raise RuntimeError(
        f"Translation engines failed: {last_error}"
    )


# =====================================================
# ترجمه متن کامل
# =====================================================

def translate_text(text):

    text = clean_text(text)

    if not text:
        return ""

    if is_persian(text):
        return to_persian_digits(text)

    text = apply_glossary(text)

    protected_text, protected = protect_text(text)

    lines = protected_text.split("\n")

    translated_lines = []

    for line in lines:

        if not line.strip():
            translated_lines.append("")
            continue

        chunks = split_text(line)

        translated_chunks = []

        for chunk in chunks:

            if not chunk.strip():
                continue

            translated = translate_chunk(chunk)

            translated_chunks.append(translated)

            time.sleep(0.5)

        translated_lines.append(
            " ".join(translated_chunks)
        )

    result = "\n".join(translated_lines)

    result = restore_text(result, protected)

    result = to_persian_digits(result)

    return result.strip()


# =====================================================
# بررسی کیفیت ترجمه
# =====================================================

def validate_translation(original, translated):

    if not translated:
        return False

    if not original:
        return True

    if is_persian(original):
        return True

    if not is_persian(translated):
        return False

    if len(translated.strip()) < 2:
        return False

    return True


# =====================================================
# ترجمه ویدئو
# =====================================================

def translate_video(video):

    title = clean_text(
        video.get("title", "")
    )

    description = clean_text(
        video.get("description", "")
    )

    try:

        # ترجمه عنوان

        if title:
            if is_persian(title):
                persian_title = title
            else:
                persian_title = translate_text(title)

            if not validate_translation(
                title,
                persian_title
            ):
                raise ValueError(
                    "Title translation quality check failed"
                )

            video["persian_title"] = persian_title

        else:
            video["persian_title"] = ""

        # ترجمه توضیحات

        if description:

            if is_persian(description):
                persian_description = description
            else:
                persian_description = translate_text(
                    description
                )

            if not validate_translation(
                description,
                persian_description
            ):
                raise ValueError(
                    "Description translation quality check failed"
                )

            video["persian_description"] = (
                persian_description
            )

        else:
            video["persian_description"] = ""

        video["translation_status"] = "completed"
        video["translation_engine"] = "South Translator 5.12"
        video["translation_version"] = VERSION
        video["translation_error"] = None

        logger.info(
            "Translation completed: %s",
            video.get("title", "Unknown")
        )

    except Exception as error:

        video["translation_status"] = "partial"
        video["translation_error"] = str(error)

        logger.error(
            "Translation failed: %s",
            error
        )

    return video


# =====================================================
# ترجمه گروهی ویدئوها
# =====================================================

def translate_pending(videos):

    pending = [
        video
        for video in videos
        if video.get("translation_status") not in (
            "completed",
            "approved"
        )
    ]

    limit = max(
        0,
        int(MAX_TRANSLATIONS_PER_RUN)
    )

    selected = pending[:limit]

    logger.info(
        "Translation queue: %s pending, processing: %s",
        len(pending),
        len(selected)
    )

    for index, video in enumerate(
        selected,
        start=1
    ):

        logger.info(
            "Translating %s/%s: %s",
            index,
            len(selected),
            video.get("title", "Untitled")
        )

        translate_video(video)

        time.sleep(2)

    return videos
