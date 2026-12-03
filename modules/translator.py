import re
import time
import logging
import requests

from config import (
    TRANSLATION_API,
    TRANSLATION_TIMEOUT,
    RETRY_COUNT,
    RETRY_DELAY,
    MAX_TRANSLATIONS_PER_RUN
)


logger = logging.getLogger(__name__)

LANGUAGE_PAIR = "en|fa"


# اصطلاحات و نام‌هایی که نباید ترجمه شوند
GLOSSARY = {
    "Stanford University": "Stanford University",
    "Stanford Online": "Stanford Online",
    "MIT OpenCourseWare": "MIT OpenCourseWare",
    "IBM Technology": "IBM Technology",
    "OpenAI": "OpenAI",
    "ChatGPT": "ChatGPT",
    "Python": "Python",
    "PyTorch": "PyTorch",
    "TensorFlow": "TensorFlow",
    "GitHub": "GitHub",
    "YouTube": "YouTube",
    "Transformer": "ترنسفورمر",
    "Large Language Model": "مدل زبانی بزرگ",
    "Large Language Models": "مدل‌های زبانی بزرگ",
    "Artificial Intelligence": "هوش مصنوعی",
    "Machine Learning": "یادگیری ماشین",
    "Deep Learning": "یادگیری عمیق",
    "Neural Network": "شبکه عصبی",
    "Neural Networks": "شبکه‌های عصبی",
    "Computer Vision": "بینایی ماشین",
    "Natural Language Processing": "پردازش زبان طبیعی",
    "Reinforcement Learning": "یادگیری تقویتی",
    "Diffusion Model": "مدل انتشار",
    "Diffusion Models": "مدل‌های انتشار",
    "Prompt Injection": "تزریق پرامپت",
    "Guardrails": "سازوکارهای حفاظتی",
}


def protect_terms(text):
    """Protect glossary terms and URLs before translation."""

    protected = {}
    result = text

    terms = sorted(
        GLOSSARY.keys(),
        key=len,
        reverse=True
    )

    patterns = terms + [
        r"https?://\S+",
        r"\b[\w.+-]+@[\w.-]+\.\w+\b"
    ]

    for index, pattern in enumerate(patterns):

        if pattern in GLOSSARY:
            regex = re.compile(
                re.escape(pattern),
                re.IGNORECASE
            )
        else:
            regex = re.compile(pattern)

        def replace(match):

            placeholder = f"ZXQTERM{len(protected)}QXZ"

            if pattern in GLOSSARY:
                replacement = GLOSSARY[pattern]
            else:
                replacement = match.group(0)

            protected[placeholder] = replacement

            return placeholder

        result = regex.sub(replace, result)

    return result, protected


def restore_terms(text, protected):
    """Restore protected terms after translation."""

    for placeholder, original in protected.items():

        text = re.sub(
            re.escape(placeholder),
            lambda _: original,
            text,
            flags=re.IGNORECASE
        )

    return text


def translate_text(text):

    if not text or not text.strip():
        return ""

    protected_text, protected = protect_terms(text)

    params = {
        "q": protected_text,
        "langpair": LANGUAGE_PAIR
    }

    for attempt in range(RETRY_COUNT):

        try:

            response = requests.get(
                TRANSLATION_API,
                params=params,
                timeout=TRANSLATION_TIMEOUT
            )

            response.raise_for_status()

            data = response.json()

            if data.get("responseStatus") != 200:
                raise ValueError(
                    "Translation service returned an error."
                )

            translated = data.get(
                "responseData",
                {}
            ).get(
                "translatedText",
                ""
            )

            if not translated:
                raise ValueError(
                    "Empty translation received."
                )

            translated = restore_terms(
                translated,
                protected
            )

            return translated.strip()

        except Exception as error:

            logger.warning(
                "Translation attempt %s failed: %s",
                attempt + 1,
                error
            )

            if attempt < RETRY_COUNT - 1:
                time.sleep(
                    RETRY_DELAY * (attempt + 1)
                )

    return ""


def basic_quality_check(original, translated):
    """Perform a basic translation quality check."""

    if not original or not translated:
        return False

    if translated == original:
        return False

    if len(translated.strip()) < 3:
        return False

    return True


def translate_video(video):

    if video.get("translation_status") == "completed":
        return video

    title = video.get("title", "")
    description = video.get("description", "")

    translated_title = translate_text(title)

    translated_description = translate_text(
        description
    )

    if not basic_quality_check(
        title,
        translated_title
    ):
        video["translation_status"] = "failed"
        video["translation_error"] = "Title translation failed."
        return video

    if description and not translated_description:

        video["translation_status"] = "partial"
        video["translation_error"] = (
            "Description translation failed."
        )

        video["persian_title"] = translated_title

        return video

    video["persian_title"] = translated_title

    video["persian_description"] = translated_description

    video["translation_status"] = "completed"

    video.pop("translation_error", None)

    return video


def translate_pending(videos):

    processed = 0

    for video in videos:

        if processed >= MAX_TRANSLATIONS_PER_RUN:
            break

        if video.get("translation_status") != "pending":
            continue

        translate_video(video)

        processed += 1

    logger.info(
        "Translation completed for %s videos.",
        processed
    )

    return videos
