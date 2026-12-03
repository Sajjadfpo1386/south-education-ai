import re
import time
import logging
import html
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

# حداکثر طول هر درخواست ترجمه
MAX_CHUNK_LENGTH = 450


# =====================================================
# واژه‌نامه تخصصی
# =====================================================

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
    "Transformers": "ترنسفورمرها",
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
    "Autoregressive": "خودرگرسیو",
    "Inference": "استنتاج",
    "Training": "آموزش",
    "Neural": "عصبی",
    "LLM": "مدل زبانی بزرگ",
    "LLMs": "مدل‌های زبانی بزرگ",
}


# =====================================================
# محافظت از اصطلاحات و لینک‌ها
# =====================================================

def protect_terms(text):

    protected = {}
    result = text

    terms = sorted(
        GLOSSARY.keys(),
        key=len,
        reverse=True
    )

    patterns = terms + [
        r"https?://[^\s<>]+",
        r"\b[\w.+-]+@[\w.-]+\.\w+\b"
    ]

    for pattern in patterns:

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

    for placeholder, original in protected.items():

        text = re.sub(
            re.escape(placeholder),
            lambda _: original,
            text,
            flags=re.IGNORECASE
        )

    return text


# =====================================================
# تقسیم متن طولانی به بخش‌های کوچک
# =====================================================

def split_text(text, max_length=MAX_CHUNK_LENGTH):

    if not text:
        return []

    sentences = re.split(
        r'(?<=[.!?؟])\s+|\n+',
        text
    )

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

            words = sentence.split()

            temporary = ""

            for word in words:

                if len(word) > max_length:

                    if temporary:
                        chunks.append(temporary)
                        temporary = ""

                    for index in range(
                        0,
                        len(word),
                        max_length
                    ):
                        chunks.append(
                            word[index:index + max_length]
                        )

                    continue

                candidate = (
                    temporary + " " + word
                    if temporary
                    else word
                )

                if len(candidate) <= max_length:
                    temporary = candidate
                else:
                    chunks.append(temporary)
                    temporary = word

            if temporary:
                chunks.append(temporary)

            continue

        candidate = (
            current + " " + sentence
            if current
            else sentence
        )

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
# ترجمه یک بخش
# =====================================================

def translate_chunk(text):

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

            status = data.get("responseStatus")

            if str(status) != "200":
                raise ValueError(
                    data.get(
                        "responseDetails",
                        "Translation service error."
                    )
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

            translated = html.unescape(translated)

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


# =====================================================
# ترجمه متن کامل
# =====================================================

def translate_text(text):

    if not text or not text.strip():
        return ""

    chunks = split_text(text)

    if not chunks:
        return ""

    translated_chunks = []

    for index, chunk in enumerate(chunks):

        logger.info(
            "Translating chunk %s of %s",
            index + 1,
            len(chunks)
        )

        translated = translate_chunk(chunk)

        if not translated:

            logger.error(
                "Translation failed at chunk %s",
                index + 1
            )

            return ""

        translated_chunks.append(translated)

        # جلوگیری از ارسال سریع درخواست‌های متوالی
        if index < len(chunks) - 1:
            time.sleep(1)

    return "\n\n".join(translated_chunks)


# =====================================================
# بررسی ابتدایی کیفیت ترجمه
# =====================================================

def basic_quality_check(original, translated):

    if not original or not translated:
        return False

    if translated == original:
        return False

    if len(translated.strip()) < 3:
        return False

    return True


# =====================================================
# ترجمه اطلاعات ویدئو
# =====================================================

def translate_video(video):

    if video.get("translation_status") == "completed":
        return video

    title = video.get("title", "")
    description = video.get("description", "")

    logger.info(
        "Translating video: %s",
        title
    )

    # ترجمه عنوان
    translated_title = translate_text(title)

    if not basic_quality_check(
        title,
        translated_title
    ):

        video["translation_status"] = "failed"
        video["translation_error"] = (
            "Title translation failed."
        )

        return video

    video["persian_title"] = translated_title

    # ترجمه توضیحات
    if description:

        translated_description = translate_text(
            description
        )

        if not basic_quality_check(
            description,
            translated_description
        ):

            video["translation_status"] = "partial"

            video["translation_error"] = (
                "Description translation failed."
            )

            return video

        video["persian_description"] = (
            translated_description
        )

    else:

        video["persian_description"] = ""

    video["translation_status"] = "completed"

    video.pop("translation_error", None)

    logger.info(
        "Translation successfully completed: %s",
        translated_title
    )

    return video


# =====================================================
# ترجمه ویدئوهای در انتظار یا ناموفق
# =====================================================

def translate_pending(videos):

    processed = 0

    retry_statuses = [
        "pending",
        "partial",
        "failed"
    ]

    for video in videos:

        if processed >= MAX_TRANSLATIONS_PER_RUN:
            break

        status = video.get(
            "translation_status",
            "pending"
        )

        if status not in retry_statuses:
            continue

        translate_video(video)

        processed += 1

    completed = sum(
        1 for video in videos
        if video.get("translation_status") == "completed"
    )

    failed = sum(
        1 for video in videos
        if video.get("translation_status") in retry_statuses
    )

    logger.info(
        "Translation run finished. Processed: %s | Completed: %s | Remaining/failed: %s",
        processed,
        completed,
        failed
    )

    return videos
