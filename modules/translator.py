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
    MAX_TRANSLATION_CHUNK_LENGTH,
    TRANSLATION_API,
    TRANSLATION_FALLBACK_API,
)

logger = logging.getLogger(__name__)

VERSION = "6.2"

GOOGLE_URL = TRANSLATION_API
MYMEMORY_URL = TRANSLATION_FALLBACK_API

HEADERS = {
    "User-Agent": "SouthEducationAI/6.2"
}

SESSION = requests.Session()
SESSION.headers.update(HEADERS)


# =====================================================
# واژه‌نامه تخصصی
# =====================================================

GLOSSARY = {
    # هوش مصنوعی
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
    "Continuous Diffusion": "انتشار پیوسته",
    "Discrete Diffusion": "انتشار گسسته",
    "Masked Diffusion": "انتشار مبتنی بر ماسک",
    "Remasking": "ماسک‌گذاری مجدد",
    "Masking": "ماسک‌گذاری",
    "Loss Function": "تابع زیان",
    "Objective Function": "تابع هدف",
    "Prompt Engineering": "مهندسی پرامپت",
    "Generative AI": "هوش مصنوعی مولد",
    "Artificial Neural Network": "شبکه عصبی مصنوعی",
    "Backpropagation": "پس‌انتشار خطا",
    "Dataset": "مجموعه داده",

    # برق و الکترونیک
    "Electrical Engineering": "مهندسی برق",
    "Electronics": "الکترونیک",
    "Circuit Analysis": "تحلیل مدار",
    "Circuit Design": "طراحی مدار",
    "Electric Circuit": "مدار الکتریکی",
    "Analog Electronics": "الکترونیک آنالوگ",
    "Digital Electronics": "الکترونیک دیجیتال",
    "Power Electronics": "الکترونیک قدرت",
    "Control Systems": "سیستم‌های کنترل",
    "Signal Processing": "پردازش سیگنال",
    "Microcontroller": "میکروکنترلر",
    "Embedded Systems": "سیستم‌های نهفته",
    "Semiconductor": "نیمه‌رسانا",
    "Operational Amplifier": "تقویت‌کننده عملیاتی",
    "Op Amp": "آپ‌امپ",
    "Kirchhoff's Laws": "قوانین کیرشهف",
    "Ohm's Law": "قانون اهم",
    "Voltage": "ولتاژ",
    "Current": "جریان الکتریکی",
    "Resistance": "مقاومت",
    "Capacitance": "ظرفیت خازنی",
    "Inductance": "اندوکتانس",
    "Power Supply": "منبع تغذیه",
    "Frequency Response": "پاسخ فرکانسی",
    "Fourier Transform": "تبدیل فوریه",
    "Digital Signal Processing": "پردازش سیگنال دیجیتال",
    "Direct Current": "جریان مستقیم",
    "Alternating Current": "جریان متناوب",
    "Voltage Source": "منبع ولتاژ",
    "Current Source": "منبع جریان",
    "Resistor": "مقاومت",
    "Capacitor": "خازن",
    "Inductor": "سلف",
    "Impedance": "امپدانس",
    "Admittance": "ادمیتانس",
    "Power Factor": "ضریب توان",
    "Maximum Power Transfer": "انتقال حداکثر توان",
    "Thevenin's Theorem": "قضیه تونن",
    "Norton's Theorem": "قضیه نورتون",
    "Kirchhoff's Current Law": "قانون جریان کیرشهف",
    "Kirchhoff's Voltage Law": "قانون ولتاژ کیرشهف",
    "Mesh Analysis": "تحلیل مش",
    "Nodal Analysis": "تحلیل گره‌ای",
    "Operational Amplifiers": "تقویت‌کننده‌های عملیاتی",
    "Integrated Circuit": "مدار مجتمع",
    "Printed Circuit Board": "برد مدار چاپی",

    # علوم کامپیوتر
    "Computer Science": "علوم کامپیوتر",
    "Data Structure": "ساختمان داده",
    "Operating System": "سیستم‌عامل",
    "Software Engineering": "مهندسی نرم‌افزار",
    "Computer Architecture": "معماری کامپیوتر",
    "Distributed Systems": "سیستم‌های توزیع‌شده",
    "Programming Language": "زبان برنامه‌نویسی",
    "Source Code": "کد منبع",
    "Open Source": "متن‌باز",
    "Database": "پایگاه داده",
    "Algorithm": "الگوریتم",

    # ریاضی و فیزیک
    "Linear Algebra": "جبر خطی",
    "Differential Equation": "معادله دیفرانسیل",
    "Partial Differential Equation": "معادله دیفرانسیل جزئی",
    "Calculus": "حساب دیفرانسیل و انتگرال",
    "Probability Theory": "نظریه احتمال",
    "Statistics": "آمار",
    "Optimization": "بهینه‌سازی",
    "Quantum Mechanics": "مکانیک کوانتومی",
    "Electromagnetism": "الکترومغناطیس",
    "Thermodynamics": "ترمودینامیک",

    # آموزش
    "Introduction": "مقدمه",
    "Conclusion": "جمع‌بندی",
    "Discussion": "بحث و بررسی",
    "Limitations": "محدودیت‌ها",
    "Motivation": "انگیزه",
    "Derivation": "استخراج ریاضی",
    "Inference": "استنتاج",
    "Training": "آموزش",
    "Lecture": "جلسه آموزشی",
    "Autumn": "پاییز",
    "Fall": "پاییز",
    "Spring": "بهار",
    "Summer": "تابستان",
    "Winter": "زمستان",

    # منابع
    "Stanford University": "دانشگاه استنفورد",
    "Stanford": "استنفورد",
    "MIT OpenCourseWare": "آموزش آزاد دانشگاه MIT",
    "MIT": "مؤسسه فناوری ماساچوست",
    "IBM Technology": "فناوری IBM",
    "CME295": "درس CME295",
}


# =====================================================
# الگوهای محافظت از اطلاعات
# =====================================================

PRESERVE_PATTERN = re.compile(
    r"https?://[^\s<>]+"
    r"|www\.[^\s<>]+"
    r"|\b[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}\b"
    # زمان کامل SRT با میلی‌ثانیه
    r"|\b\d{1,2}:\d{2}:\d{2},\d{1,3}\b"
    # زمان‌های معمولی
    r"|\b\d{1,2}:\d{2}(?::\d{2})?\b"
)


# =====================================================
# پاک‌سازی متن
# =====================================================

def clean_text(text):
    """Clean HTML and normalize whitespace."""

    if text is None:
        return ""

    text = html.unescape(str(text))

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
        r"<br\s*/?>",
        "\n",
        text,
        flags=re.IGNORECASE
    )

    text = re.sub(
        r"</p\s*>",
        "\n",
        text,
        flags=re.IGNORECASE
    )

    text = re.sub(
        r"<[^>]+>",
        " ",
        text
    )

    text = text.replace("\r\n", "\n")
    text = text.replace("\r", "\n")

    text = re.sub(
        r"[ \t]+",
        " ",
        text
    )

    text = re.sub(
        r"\n{3,}",
        "\n\n",
        text
    )

    return text.strip()


# =====================================================
# تشخیص فارسی بودن
# =====================================================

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


def is_mostly_persian(text):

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
        and persian_count >= latin_count
    )


# =====================================================
# اعمال واژه‌نامه
# =====================================================

def apply_glossary(text):
    """Replace known technical terms."""

    terms = sorted(
        GLOSSARY.items(),
        key=lambda item: len(item[0]),
        reverse=True
    )

    for english, persian in terms:

        pattern = re.compile(
            r"(?<![A-Za-z0-9])"
            + re.escape(english)
            + r"(?![A-Za-z0-9])",
            re.IGNORECASE
        )

        text = pattern.sub(
            lambda match: persian,
            text
        )

    return text


# =====================================================
# تقسیم متن
# =====================================================

def split_text(text, max_length=None):

    if max_length is None:
        max_length = MAX_TRANSLATION_CHUNK_LENGTH

    max_length = max(100, int(max_length))

    if len(text) <= max_length:
        return [text]

    sentences = re.split(
        r"(?<=[.!?؟])\s+",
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

            for index in range(
                0,
                len(sentence),
                max_length
            ):
                chunks.append(
                    sentence[index:index + max_length]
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
# ترجمه با Google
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

    if not data or not data[0]:
        raise ValueError(
            "Google returned an invalid response."
        )

    translated = "".join(
        item[0]
        for item in data[0]
        if item and item[0]
    )

    if not translated.strip():
        raise ValueError(
            "Google returned an empty translation."
        )

    return translated.strip()


# =====================================================
# ترجمه با MyMemory
# =====================================================

def translate_mymemory(text):

    params = {
        "q": text,
        "langpair": f"{SOURCE_LANGUAGE}|{TARGET_LANGUAGE}"
    }

    response = SESSION.get(
        MYMEMORY_URL,
        params=params,
        timeout=TRANSLATION_TIMEOUT
    )

    response.raise_for_status()

    data = response.json()

    translated = data.get(
        "responseData",
        {}
    ).get(
        "translatedText",
        ""
    )

    translated = html.unescape(
        str(translated)
    ).strip()

    if not translated:
        raise ValueError(
            "MyMemory returned an empty translation."
        )

    if "MYMEMORY WARNING" in translated.upper():
        raise ValueError(
            "MyMemory returned a warning."
        )

    return translated


# =====================================================
# اجرای موتورهای ترجمه
# =====================================================

def translate_chunk(text):

    engines = [
        ("Google", translate_google),
        ("MyMemory", translate_mymemory),
    ]

    last_error = None

    retry_count = max(
        0,
        int(RETRY_COUNT)
    )

    retry_delay = max(
        1,
        int(RETRY_DELAY)
    )

    for engine_name, engine in engines:

        for attempt in range(retry_count + 1):

            try:

                translated = engine(text)

                if not translated.strip():
                    raise ValueError(
                        "Empty translation."
                    )

                logger.info(
                    "Translation successful using %s.",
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

                if attempt < retry_count:
                    time.sleep(
                        retry_delay * (attempt + 1)
                    )

    raise RuntimeError(
        f"All translation engines failed: {last_error}"
    )


# =====================================================
# ترجمه بخش متنی
# =====================================================

def translate_plain_segment(text):

    if not text.strip():
        return text

    text = apply_glossary(text)

    if is_mostly_persian(text):
        return text

    chunks = split_text(text)

    translated_chunks = []

    for chunk in chunks:

        if not chunk.strip():
            continue

        translated = translate_chunk(chunk)

        translated_chunks.append(
            translated
        )

        time.sleep(0.3)

    return " ".join(translated_chunks)


# =====================================================
# ترجمه با حفظ اطلاعات حساس
# =====================================================

def translate_preserving_items(text):

    parts = []
    last_position = 0

    for match in PRESERVE_PATTERN.finditer(text):

        start, end = match.span()

        normal_text = text[last_position:start]

        if normal_text:
            parts.append(
                translate_plain_segment(normal_text)
            )

        parts.append(match.group(0))

        last_position = end

    remaining = text[last_position:]

    if remaining:
        parts.append(
            translate_plain_segment(remaining)
        )

    return "".join(parts)


# =====================================================
# ترجمه متن کامل
# =====================================================

def translate_text(text):

    text = clean_text(text)

    if not text:
        return ""

    translated_lines = []

    for line in text.split("\n"):

        if not line.strip():
            translated_lines.append("")
            continue

        translated = translate_preserving_items(line)

        translated_lines.append(translated)

    result = "\n".join(translated_lines)

    # عمداً ارقام را به فارسی تبدیل نمی‌کنیم.
    # این کار برای حفظ زمان‌بندی SRT و فرمول‌ها ضروری است.

    if re.search(
        r"ZXQ(?:KEEP|TERM)",
        result,
        flags=re.IGNORECASE
    ):
        raise ValueError(
            "Unexpected internal placeholder detected."
        )

    return result.strip()


# =====================================================
# اعتبارسنجی ترجمه
# =====================================================

def validate_translation(original, translated):

    if not translated or not translated.strip():
        return False

    if not original:
        return True

    if is_mostly_persian(original):
        return True

    if not is_persian(translated):
        return False

    if len(translated.strip()) < 2:
        return False

    if re.search(
        r"ZXQ(?:KEEP|TERM)",
        translated,
        flags=re.IGNORECASE
    ):
        return False

    return True


# =====================================================
# ترجمه عنوان
# =====================================================

def translate_title(video):

    title = clean_text(
        video.get("title", "")
    )

    if not title:

        video["title_translation_status"] = "not_available"

        return False

    try:

        if is_mostly_persian(title):
            translated = title
        else:
            translated = translate_text(title)

        if not validate_translation(title, translated):
            raise ValueError(
                "Title translation validation failed."
            )

        video["persian_title"] = translated
        video["title_translation_status"] = "completed"
        video["title_translation_error"] = None

        return True

    except Exception as error:

        video["title_translation_status"] = "failed"
        video["title_translation_error"] = str(error)

        logger.exception(
            "Title translation failed for %s",
            video.get("id")
        )

        return False


# =====================================================
# ترجمه توضیحات
# =====================================================

def translate_description(video):

    description = clean_text(
        video.get("description", "")
    )

    if not description:

        video["description_translation_status"] = "not_available"
        video["description_translation_error"] = None
        video["persian_description"] = ""

        return True

    try:

        if is_mostly_persian(description):
            translated = description
        else:
            translated = translate_text(description)

        if not validate_translation(description, translated):
            raise ValueError(
                "Description translation validation failed."
            )

        video["persian_description"] = translated
        video["description_translation_status"] = "completed"
        video["description_translation_error"] = None

        return True

    except Exception as error:

        video["description_translation_status"] = "failed"
        video["description_translation_error"] = str(error)

        logger.exception(
            "Description translation failed for %s",
            video.get("id")
        )

        return False


# =====================================================
# ترجمه یک ویدئو
# =====================================================

def translate_video(video):

    if not isinstance(video, dict):
        raise TypeError(
            "Video must be a dictionary."
        )

    if video.get("permission_status") == "blocked":

        video["translation_status"] = "blocked_by_user"

        logger.info(
            "Translation skipped for blocked video: %s",
            video.get("id")
        )

        return video

    title_success = translate_title(video)
    description_success = translate_description(video)

    video["translation_version"] = VERSION
    video["translation_engine"] = "Google / MyMemory"

    if title_success and description_success:

        video["translation_status"] = "completed"
        video["translation_error"] = None

    else:

        video["translation_status"] = "partial"

        errors = []

        if not title_success:
            errors.append("Title translation failed")

        if not description_success:
            errors.append("Description translation failed")

        video["translation_error"] = "; ".join(errors)

    return video


# =====================================================
# ترجمه گروهی
# =====================================================

def translate_pending(videos):

    if not isinstance(videos, list):
        raise TypeError(
            "Videos must be a list."
        )

    pending = [
        video
        for video in videos
        if isinstance(video, dict)
        and video.get("permission_status") != "blocked"
        and video.get("translation_status") not in (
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

    for index, video in enumerate(selected, start=1):

        logger.info(
            "Translating %s/%s: %s",
            index,
            len(selected),
            video.get("title", "Untitled")
        )

        try:

            translate_video(video)

        except Exception:

            logger.exception(
                "Translation failed for %s",
                video.get("id")
            )

            video["translation_status"] = "failed"

        time.sleep(2)

    return videos
