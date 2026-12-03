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
MAX_CHUNK_LENGTH = 450


# =====================================================
# واژه‌نامه تخصصی
# =====================================================

GLOSSARY = {
    "Stanford University": "دانشگاه استنفورد",
    "Stanford Online": "آموزش آنلاین استنفورد",
    "MIT OpenCourseWare": "آموزش آزاد دانشگاه MIT",
    "IBM Technology": "فناوری IBM",
    "OpenAI": "OpenAI",
    "ChatGPT": "ChatGPT",
    "Python": "پایتون (Python)",
    "PyTorch": "پایتورچ (PyTorch)",
    "TensorFlow": "تنسورفلو (TensorFlow)",
    "GitHub": "گیت‌هاب (GitHub)",
    "YouTube": "یوتیوب (YouTube)",

    "Transformers": "ترنسفورمرها (Transformers)",
    "Transformer": "ترنسفورمر (Transformer)",
    "Large Language Models": "مدل‌های زبانی بزرگ (LLMs)",
    "Large Language Model": "مدل زبانی بزرگ (LLM)",
    "Artificial Intelligence": "هوش مصنوعی (AI)",
    "Machine Learning": "یادگیری ماشین (Machine Learning)",
    "Deep Learning": "یادگیری عمیق (Deep Learning)",
    "Neural Networks": "شبکه‌های عصبی (Neural Networks)",
    "Neural Network": "شبکه عصبی (Neural Network)",
    "Computer Vision": "بینایی ماشین (Computer Vision)",
    "Natural Language Processing": "پردازش زبان طبیعی (NLP)",
    "Reinforcement Learning": "یادگیری تقویتی (Reinforcement Learning)",
    "Diffusion Models": "مدل‌های انتشار (Diffusion Models)",
    "Diffusion Model": "مدل انتشار (Diffusion Model)",
    "Prompt Injection": "تزریق پرامپت (Prompt Injection)",
    "Guardrails": "سازوکارهای حفاظتی (Guardrails)",
    "Autoregressive": "خودرگرسیو (Autoregressive)",
    "Inference": "استنتاج (Inference)",
    "Training": "آموزش (Training)",
    "Fine-tuning": "تنظیم دقیق (Fine-tuning)",
    "Gradient Descent": "نزول گرادیان (Gradient Descent)",
    "Computer Science": "علوم کامپیوتر (Computer Science)",
    "Data Science": "علم داده (Data Science)",
    "Robotics": "رباتیک (Robotics)",
    "Cybersecurity": "امنیت سایبری (Cybersecurity)",
    "Neural": "عصبی (Neural)",
    "LLMs": "مدل‌های زبانی بزرگ (LLMs)",
    "LLM": "مدل زبانی بزرگ (LLM)",
}


# =====================================================
# تشخیص متن فارسی
# =====================================================

def contains_persian(text):

    if not text:
        return False

    return bool(
        re.search(r"[\u0600-\u06FF]", text)
    )


def translation_is_valid(original, translated):

    if not original or not translated:
        return False

    if not translated.strip():
        return False

    # اگر متن اصلی فارسی باشد، نیازی به ترجمه ندارد.
    if contains_persian(original):
        return True

    # برای متن انگلیسی، وجود حروف فارسی بررسی می‌شود.
    return contains_persian(translated)


# =====================================================
# محافظت از اصطلاحات و لینک‌ها
# =====================================================

def protect_terms(text):

    protected = {}
    result = text

    patterns = sorted(
        GLOSSARY.keys(),
        key=len,
        reverse=True
    )

    patterns += [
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

            placeholder = (
                f"ZXQTERM{len(protected)}QXZ"
            )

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
# تقسیم متن طولانی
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

                candidate = (
                    temporary + " " + word
                    if temporary
                    else word
                )

                if len(candidate) <= max_length:

                    temporary = candidate

                else:

                    if temporary:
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

            if str(data.get("responseStatus")) != "200":

                raise ValueError(
                    data.get(
                        "responseDetails",
                        "Translation service error"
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
                    "Empty translation received"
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
            return ""

        translated_chunks.append(translated)

        if index < len(chunks) - 1:
            time.sleep(1)

    return "\n\n".join(translated_chunks)


# =====================================================
# ترجمه عنوان
# =====================================================

def translate_title(video):

    original = video.get("title", "")

    existing = video.get("persian_title", "")

    # حفظ ترجمه معتبر قبلی
    if translation_is_valid(original, existing):

        video["title_translation_status"] = "completed"

        return video

    translated = translate_text(original)

    if translation_is_valid(original, translated):

        video["persian_title"] = translated

        video["title_translation_status"] = "completed"

        video.pop("title_translation_error", None)

    else:

        video["title_translation_status"] = "failed"

        video["title_translation_error"] = (
            "Title translation failed."
        )

    return video


# =====================================================
# ترجمه توضیحات
# =====================================================

def translate_description(video):

    original = video.get("description", "")

    existing = video.get("persian_description", "")

    if not original.strip():

        video["persian_description"] = ""

        video["description_translation_status"] = "completed"

        return video

    # حفظ ترجمه معتبر قبلی
    if translation_is_valid(original, existing):

        video["description_translation_status"] = "completed"

        return video

    translated = translate_text(original)

    if translation_is_valid(original, translated):

        video["persian_description"] = translated

        video["description_translation_status"] = "completed"

        video.pop("description_translation_error", None)

    else:

        video["description_translation_status"] = "failed"

        video["description_translation_error"] = (
            "Description translation failed."
        )

    return video


# =====================================================
# ترجمه کامل ویدئو
# =====================================================

def translate_video(video):

    logger.info(
        "Processing translation: %s",
        video.get("title", "Unknown")
    )

    translate_title(video)

    translate_description(video)

    title_status = video.get(
        "title_translation_status"
    )

    description_status = video.get(
        "description_translation_status"
    )

    if (
        title_status == "completed"
        and description_status == "completed"
    ):

        video["translation_status"] = "completed"

        video.pop("translation_error", None)

    elif (
        title_status == "completed"
        or description_status == "completed"
    ):

        video["translation_status"] = "partial"

        video["translation_error"] = (
            "Some translation sections are incomplete."
        )

    else:

        video["translation_status"] = "failed"

        video["translation_error"] = (
            "Title and description translation failed."
        )

    return video


# =====================================================
# پردازش ترجمه‌های در انتظار و ناموفق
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

        title_status = video.get(
            "title_translation_status"
        )

        description_status = video.get(
            "description_translation_status"
        )

        overall_status = video.get(
            "translation_status",
            "pending"
        )

        # تشخیص رکوردهای قدیمی
        if (
            overall_status == "completed"
            and title_status is None
            and description_status is None
        ):
            continue

        needs_translation = (
            overall_status in retry_statuses
            or title_status in retry_statuses
            or description_status in retry_statuses
            or title_status is None
            or description_status is None
        )

        if not needs_translation:
            continue

        translate_video(video)

        processed += 1

    completed = sum(
        1 for video in videos
        if video.get("translation_status") == "completed"
    )

    partial = sum(
        1 for video in videos
        if video.get("translation_status") == "partial"
    )

    failed = sum(
        1 for video in videos
        if video.get("translation_status") == "failed"
    )

    logger.info(
        "Translation report | Processed: %s | Completed: %s | Partial: %s | Failed: %s",
        processed,
        completed,
        partial,
        failed
    )

    return videos
