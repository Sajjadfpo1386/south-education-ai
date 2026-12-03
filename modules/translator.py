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

GOOGLE_URL = "https://translate.googleapis.com/translate_a/single"
MYMEMORY_URL = "https://api.mymemory.translated.net/get"

HEADERS = {
    "User-Agent": "Mozilla/5.0 SouthEducationAI/5.11"
}

GLOSSARY = {
    "Machine Learning": "یادگیری ماشین",
    "Deep Learning": "یادگیری عمیق",
    "Artificial Intelligence": "هوش مصنوعی",
    "Neural Network": "شبکه عصبی",
    "Large Language Model": "مدل زبانی بزرگ",
    "Large Language Models": "مدل‌های زبانی بزرگ",
    "Transformer": "ترنسفورمر",
    "Transformers": "ترنسفورمرها",
    "Reinforcement Learning": "یادگیری تقویتی",
    "Computer Vision": "بینایی ماشین",
    "Natural Language Processing": "پردازش زبان طبیعی",
    "Robotics": "رباتیک",
    "Algorithm": "الگوریتم",
    "Dataset": "مجموعه داده",
    "Training": "آموزش",
    "Inference": "استنتاج",
    "Open Source": "متن‌باز",
    "Neural Networks": "شبکه‌های عصبی",
}


def clean_text(text):
    if not text:
        return ""

    text = html.unescape(str(text))
    text = re.sub(r"<[^>]+>", " ", text)
    text = re.sub(r"\s+", " ", text)

    return text.strip()


def is_persian(text):
    if not text:
        return False

    persian_chars = len(re.findall(r"[\u0600-\u06FF]", text))
    latin_chars = len(re.findall(r"[A-Za-z]", text))

    return persian_chars >= 3 and persian_chars > latin_chars * 0.25


def protect_terms(text):
    protected = {}
    counter = 0

    for english, persian in sorted(
        GLOSSARY.items(),
        key=lambda item: len(item[0]),
        reverse=True
    ):
        pattern = re.compile(re.escape(english), re.IGNORECASE)

        def replace(match):
            nonlocal counter

            key = f"ZXQTERM{counter}QXZ"
            protected[key] = persian
            counter += 1

            return key

        text = pattern.sub(replace, text)

    return text, protected


def restore_terms(text, protected):
    for key, value in protected.items():
        text = text.replace(key, value)

    return text


def split_text(text, max_length=350):
    text = clean_text(text)

    if not text:
        return []

    sentences = re.split(r"(?<=[.!?])\s+", text)

    chunks = []
    current = ""

    for sentence in sentences:
        if len(sentence) > max_length:
            if current:
                chunks.append(current)
                current = ""

            for index in range(0, len(sentence), max_length):
                chunks.append(sentence[index:index + max_length])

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


def translate_google(text):
    params = {
        "client": "gtx",
        "sl": SOURCE_LANGUAGE,
        "tl": TARGET_LANGUAGE,
        "dt": "t",
        "q": text,
    }

    response = requests.get(
        GOOGLE_URL,
        params=params,
        headers=HEADERS,
        timeout=TRANSLATION_TIMEOUT,
    )

    response.raise_for_status()

    data = response.json()

    translated = ""

    for item in data[0]:
        if item and item[0]:
            translated += item[0]

    if not translated.strip():
        raise ValueError("Google returned an empty translation")

    return translated.strip()


def translate_mymemory(text):
    params = {
        "q": text,
        "langpair": f"{SOURCE_LANGUAGE}|{TARGET_LANGUAGE}",
    }

    response = requests.get(
        MYMEMORY_URL,
        params=params,
        headers=HEADERS,
        timeout=TRANSLATION_TIMEOUT,
    )

    response.raise_for_status()

    data = response.json()

    translated = data.get("responseData", {}).get(
        "translatedText", ""
    )

    translated = clean_text(translated)

    if not translated:
        raise ValueError("MyMemory returned an empty translation")

    if "MYMEMORY WARNING" in translated.upper():
        raise ValueError("MyMemory returned a warning")

    return translated


def translate_chunk(text):
    protected_text, protected = protect_terms(text)

    engines = [
        ("Google", translate_google),
        ("MyMemory", translate_mymemory),
    ]

    last_error = None

    for engine_name, engine in engines:
        for attempt in range(RETRY_COUNT + 1):
            try:
                translated = engine(protected_text)
                translated = restore_terms(translated, protected)

                if not translated.strip():
                    raise ValueError("Empty translation")

                logger.info(
                    "Translation successful using %s",
                    engine_name
                )

                return translated

            except Exception as error:
                last_error = error

                logger.warning(
                    "%s translation failed, attempt %s: %s",
                    engine_name,
                    attempt + 1,
                    error,
                )

                if attempt < RETRY_COUNT:
                    time.sleep(RETRY_DELAY * (attempt + 1))

    raise RuntimeError(
        f"All translation engines failed: {last_error}"
    )


def translate_text(text):
    text = clean_text(text)

    if not text:
        return ""

    if is_persian(text):
        return text

    chunks = split_text(text)

    translated_chunks = []

    for chunk in chunks:
        translated = translate_chunk(chunk)
        translated_chunks.append(translated)

        time.sleep(1)

    return " ".join(translated_chunks).strip()


def translate_video(video):
    title = clean_text(video.get("title", ""))
    description = clean_text(video.get("description", ""))

    try:
        if title and not is_persian(title):
            video["persian_title"] = translate_text(title)
        else:
            video["persian_title"] = title

        if description and not is_persian(description):
            video["persian_description"] = translate_text(
                description
            )
        else:
            video["persian_description"] = description

        if video.get("persian_title"):
            video["translation_status"] = "completed"
            video["translation_engine"] = "Google/MyMemory"
            video["translation_error"] = None
        else:
            video["translation_status"] = "failed"
            video["translation_error"] = "Persian title is empty"

    except Exception as error:
        video["translation_status"] = "partial"
        video["translation_error"] = str(error)

        logger.error(
            "Translation failed for %s: %s",
            video.get("url", "unknown"),
            error,
        )

    return video


def translate_pending(videos):
    pending = [
        video
        for video in videos
        if video.get("translation_status") not in (
            "completed",
            "approved",
        )
    ]

    limit = max(0, int(MAX_TRANSLATIONS_PER_RUN))
    selected = pending[:limit]

    logger.info(
        "Translation queue: %s pending, processing: %s",
        len(pending),
        len(selected),
    )

    for index, video in enumerate(selected, start=1):
        logger.info(
            "Translating %s/%s: %s",
            index,
            len(selected),
            video.get("title", "Untitled"),
        )

        translate_video(video)

        time.sleep(2)

    return videos
