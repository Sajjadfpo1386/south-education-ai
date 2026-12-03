```python
import re
import time
import logging
import requests

from config import (
    VIDEO_DATABASE,
    MAX_TRANSLATIONS_PER_RUN,
    TRANSLATION_TIMEOUT,
    LANGUAGE_SOURCE,
    LANGUAGE_TARGET
)

logger = logging.getLogger(__name__)

GOOGLE_URL = "https://translate.googleapis.com/translate_a/single"
MYMEMORY_URL = "https://api.mymemory.translated.net/get"

SESSION = requests.Session()

SESSION.headers.update({
    "User-Agent": "SouthEducationAI/5.10"
})

REQUEST_DELAY = 1.5
MAX_RETRIES = 2
CHUNK_SIZE = 350

PERSIAN_RE = re.compile(r"[\u0600-\u06FF]")


# =====================================================
# واژه‌نامه تخصصی
# =====================================================

GLOSSARY = {
    "Artificial Intelligence": "هوش مصنوعی",
    "Machine Learning": "یادگیری ماشین",
    "Deep Learning": "یادگیری عمیق",
    "Neural Network": "شبکه عصبی",
    "Neural Networks": "شبکه‌های عصبی",
    "Large Language Models": "مدل‌های زبانی بزرگ",
    "Large Language Model": "مدل زبانی بزرگ",
    "Transformer": "ترنسفورمر",
    "Transformers": "ترنسفورمرها",
    "Diffusion Models": "مدل‌های انتشار",
    "Diffusion Model": "مدل انتشار",
    "Prompt Injection": "تزریق پرامپت",
    "AI Agents": "عامل‌های هوش مصنوعی",
    "AI Agent": "عامل هوش مصنوعی",
    "Robotics": "رباتیک",
    "Computer Vision": "بینایی ماشین",
    "Natural Language Processing": "پردازش زبان طبیعی",
    "Reinforcement Learning": "یادگیری تقویتی",
    "Optimization": "بهینه‌سازی",
    "Algorithm": "الگوریتم",
    "Algorithms": "الگوریتم‌ها",
    "Dataset": "مجموعه داده",
    "Datasets": "مجموعه داده‌ها",
    "Training": "آموزش",
    "Inference": "استنتاج",
    "Fine-tuning": "تنظیم دقیق",
    "Open Source": "متن‌باز",
    "Deep Neural Network": "شبکه عصبی عمیق",
    "Edge of Stability": "مرز پایداری",
    "Flat Minima": "کمینه‌های تخت",
    "Sharpness": "تیزی",
    "SWE-bench": "بنچمارک SWE",
    "Stanford": "استنفورد",
    "MIT": "ام‌آی‌تی",
    "IBM": "آی‌بی‌ام",
}


# =====================================================
# ابزارهای عمومی
# =====================================================

def contains_persian(text):
    return bool(PERSIAN_RE.search(str(text or "")))


def is_valid_translation(original, translated):
    if not translated or not translated.strip():
        return False

    if contains_persian(translated):
        return True

    # متن‌های کوتاه یا نام‌های تخصصی ممکن است ترجمه نشوند.
    if original and original.strip() == translated.strip():
        return True

    return False


def protect_text(text):
    """
    محافظت از لینک‌ها، زمان‌ها و واژه‌های تخصصی.
    """

    protected = {}
    result = str(text or "")

    patterns = [
        r"https?://\S+",
        r"\b\d{1,2}:\d{2}(?::\d{2})?\b",
        r"\b[\w.+-]+@[\w.-]+\.[a-zA-Z]{2,}\b"
    ]

    def replace_match(match):
        key = f"SOUTHPLACEHOLDER{len(protected)}END"
        protected[key] = match.group(0)
        return key

    for pattern in patterns:
        result = re.sub(pattern, replace_match, result)

    for english, persian in sorted(
        GLOSSARY.items(),
        key=lambda item: len(item[0]),
        reverse=True
    ):
        pattern = re.compile(
            re.escape(english),
            re.IGNORECASE
        )

        def glossary_replace(match):
            key = f"SOUTHPLACEHOLDER{len(protected)}END"
            protected[key] = persian
            return key

        result = pattern.sub(glossary_replace, result)

    return result, protected


def restore_text(text, protected):
    result = str(text or "")

    for key, value in protected.items():
        result = result.replace(key, value)

    return result


# =====================================================
# تقسیم متن به بخش‌های کوچک
# =====================================================

def split_text(text, max_length=CHUNK_SIZE):

    text = str(text or "").strip()

    if not text:
        return []

    if len(text) <= max_length:
        return [text]

    sentences = re.split(r"(?<=[.!?؟])\s+", text)

    chunks = []
    current = ""

    for sentence in sentences:

        sentence = sentence.strip()

        if not sentence:
            continue

        if len(sentence) > max_length:

            if current:
                chunks.append(current)
                current = ""

            for i in range(0, len(sentence), max_length):
                chunks.append(
                    sentence[i:i + max_length]
                )

            continue

        candidate = (
            current + " " + sentence
        ).strip()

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
# موتور اول: Google Translate
# =====================================================

def translate_google(text):

    params = {
        "client": "gtx",
        "sl": LANGUAGE_SOURCE,
        "tl": LANGUAGE_TARGET,
        "dt": "t",
        "q": text
    }

    response = SESSION.get(
        GOOGLE_URL,
        params=params,
        timeout=TRANSLATION_TIMEOUT
    )

    response.raise_for_status()

    data = response.json()

    translated = "".join(
        part[0]
        for part in data[0]
        if part and part[0]
    )

    if not is_valid_translation(text, translated):
        raise ValueError(
            "Google returned an invalid translation."
        )

    return translated.strip()


# =====================================================
# موتور دوم: MyMemory
# =====================================================

def translate_mymemory(text):

    params = {
        "q": text,
        "langpair": (
            f"{LANGUAGE_SOURCE}|{LANGUAGE_TARGET}"
        )
    }

    response = SESSION.get(
        MYMEMORY_URL,
        params=params,
        timeout=TRANSLATION_TIMEOUT
    )

    response.raise_for_status()

    data = response.json()

    if data.get("responseStatus") != 200:
        raise ValueError(
            data.get(
                "responseDetails",
                "MyMemory translation failed."
            )
        )

    translated = (
        data.get("responseData", {})
        .get("translatedText", "")
    )

    if not is_valid_translation(text, translated):
        raise ValueError(
            "MyMemory returned an invalid translation."
        )

    return translated.strip()


# =====================================================
# ترجمه با چند موتور
# =====================================================

def translate_chunk(text):

    if not text.strip():
        return ""

    if contains_persian(text) and not re.search(
        r"[a-zA-Z]{4,}",
        text
    ):
        return text

    protected_text, protected_items = protect_text(text)

    engines = [
        ("Google", translate_google),
        ("MyMemory", translate_mymemory)
    ]

    for engine_name, engine in engines:

        for attempt in range(1, MAX_RETRIES + 1):

            try:

                translated = engine(protected_text)

                translated = restore_text(
                    translated,
                    protected_items
                )

                if not is_valid_translation(
                    text,
                    translated
                ):
                    raise ValueError(
                        "Translation validation failed."
                    )

                logger.info(
                    "Translation successful using %s",
                    engine_name
                )

                time.sleep(REQUEST_DELAY)

                return translated

            except Exception as error:

                logger.warning(
                    "%s translation attempt %s failed: %s",
                    engine_name,
                    attempt,
                    str(error)[:250]
                )

                if attempt < MAX_RETRIES:
                    time.sleep(2 * attempt)

        logger.warning(
            "Switching translation engine after %s failure.",
            engine_name
        )

    return None


# =====================================================
# ترجمه متن کامل
# =====================================================

def translate_text(text):

    text = str(text or "").strip()

    if not text:
        return None

    chunks = split_text(text)

    translated_chunks = []

    for index, chunk in enumerate(chunks, start=1):

        logger.info(
            "Translating chunk %s of %s",
            index,
            len(chunks)
        )

        translated = translate_chunk(chunk)

        if not translated:
            logger.error(
                "Translation failed for chunk %s",
                index
            )
            return None

        translated_chunks.append(translated)

    return "\n".join(translated_chunks)


# =====================================================
# ترجمه عنوان
# =====================================================

def translate_title(video):

    original = video.get("title", "").strip()

    existing = video.get("persian_title", "").strip()

    if existing and contains_persian(existing):
        return existing

    translated = translate_text(original)

    if translated:
        return translated

    return None


# =====================================================
# ترجمه توضیحات
# =====================================================

def translate_description(video):

    original = video.get("description", "").strip()

    existing = video.get(
        "persian_description",
        ""
    ).strip()

    if existing and contains_persian(existing):
        return existing

    if not original:
        return ""

    translated = translate_text(original)

    if translated:
        return translated

    return None


# =====================================================
# پردازش هر ویدئو
# =====================================================

def translate_video(video):

    logger.info(
        "Processing translation: %s",
        video.get("title", "Unknown")
    )

    title = translate_title(video)

    if title:
        video["persian_title"] = title
        video["title_translation_status"] = "completed"
        video.pop("title_translation_error", None)
    else:
        video["title_translation_status"] = "failed"
        video["title_translation_error"] = (
            "Title translation failed."
        )

    description = translate_description(video)

    if description is not None:
        video["persian_description"] = description

        video["description_translation_status"] = (
            "completed"
        )

        video.pop(
            "description_translation_error",
            None
        )

    else:
        video["description_translation_status"] = (
            "failed"
        )

        video["description_translation_error"] = (
            "Description translation failed."
        )

    title_done = (
        video.get("title_translation_status")
        == "completed"
    )

    description_done = (
        video.get("description_translation_status")
        == "completed"
    )

    if title_done and description_done:
        video["translation_status"] = "completed"
        video.pop("translation_error", None)

    elif title_done or description_done:
        video["translation_status"] = "partial"
        video["translation_error"] = (
            "Some translation sections are incomplete."
        )

    else:
        video["translation_status"] = "failed"
        video["translation_error"] = (
            "Title and description translation failed."
        )

    video["translation_engine"] = (
        "Google Translate / MyMemory"
    )

    return video


# =====================================================
# پردازش صف ترجمه
# =====================================================

def translate_pending(videos):

    processed = 0
    completed = 0
    partial = 0
    failed = 0

    for video in videos:

        if processed >= MAX_TRANSLATIONS_PER_RUN:
            break

        status = video.get(
            "translation_status",
            "pending"
        )

        title_status = video.get(
            "title_translation_status"
        )

        description_status = video.get(
            "description_translation_status"
        )

        needs_translation = (
            status in ("pending", "partial", "failed")
            or title_status != "completed"
            or description_status != "completed"
        )

        if not needs_translation:
            continue

        processed += 1

        try:

            translate_video(video)

        except Exception as error:

            logger.exception(
                "Unexpected translation error: %s",
                str(error)
            )

            video["translation_status"] = "failed"
            video["translation_error"] = str(error)

        final_status = video.get(
            "translation_status"
        )

        if final_status == "completed":
            completed += 1

        elif final_status == "partial":
            partial += 1

        else:
            failed += 1

    logger.info(
        "Translation report | Processed: %s | "
        "Completed: %s | Partial: %s | Failed: %s",
        processed,
        completed,
        partial,
        failed
    )

    return videos
```
