import re
import html


VERSION = "5.13"


TITLE_REPLACEMENTS = {
    r"\bStanford\b": "استنفورد",
    r"\bTransformers\b": "ترنسفورمرها",
    r"\bTransformer\b": "ترنسفورمر",
    r"\bLLMs\b": "مدل‌های زبانی بزرگ",
    r"\bLLM\b": "مدل زبانی بزرگ",
    r"\bDiffusion Language Models\b":
        "مدل‌های زبانی مبتنی بر انتشار",
    r"\bDiffusion LLMs\b":
        "مدل‌های زبانی بزرگ مبتنی بر انتشار",
    r"\bDiffusion\b": "انتشار",
    r"\bLecture\b": "جلسه",
    r"\bAutumn\b": "پاییز",
    r"\bFall\b": "پاییز",
    r"\bSpring\b": "بهار",
    r"\bSummer\b": "تابستان",
    r"\bWinter\b": "زمستان",
    r"\bIntroduction\b": "مقدمه",
    r"\bConclusion\b": "جمع‌بندی",
    r"\bDiscussion\b": "بحث و بررسی",
    r"\bTraining\b": "آموزش",
    r"\bInference\b": "استنتاج",
    r"\bMasking\b": "ماسک‌گذاری",
    r"\bContinuous\b": "پیوسته",
    r"\bDiscrete\b": "گسسته",
    r"\bObjective\b": "هدف",
    r"\bDerivation\b": "استخراج",
    r"\bLimitations\b": "محدودیت‌ها",
    r"\bMotivation\b": "انگیزه",
    r"\bSpeed\b": "سرعت",
    r"\bSignal\b": "سیگنال",
}


DIGITS = str.maketrans(
    "0123456789",
    "۰۱۲۳۴۵۶۷۸۹"
)


def normalize_digits(text):
    return text.translate(DIGITS)


def normalize_title(title):

    if not title:
        return ""

    title = html.unescape(str(title))

    # ترجمه عبارت‌های چندکلمه‌ای ابتدا انجام می‌شود
    title = re.sub(
        r"\bDiffusion\s+LLMs\b",
        "مدل‌های زبانی بزرگ مبتنی بر انتشار",
        title,
        flags=re.IGNORECASE
    )

    title = re.sub(
        r"\bDiffusion\s+Language\s+Models\b",
        "مدل‌های زبانی مبتنی بر انتشار",
        title,
        flags=re.IGNORECASE
    )

    title = re.sub(
        r"\bTransformers\s*&\s*LLMs\b",
        "ترنسفورمرها و مدل‌های زبانی بزرگ",
        title,
        flags=re.IGNORECASE
    )

    # جایگزینی واژه‌های عمومی
    for pattern, replacement in TITLE_REPLACEMENTS.items():
        title = re.sub(
            pattern,
            replacement,
            title,
            flags=re.IGNORECASE
        )

    # اصلاح عبارت‌های متداول
    title = re.sub(
        r"\bCME295\b",
        "CME295",
        title,
        flags=re.IGNORECASE
    )

    title = re.sub(
        r"\s*[|]\s*",
        " | ",
        title
    )

    title = re.sub(
        r"\s*-\s*",
        " ـ ",
        title
    )

    title = re.sub(
        r"\s+",
        " ",
        title
    )

    title = normalize_digits(title)

    return title.strip()


def normalize_video(video):

    original_title = video.get("title", "")

    translated_title = video.get(
        "persian_title",
        ""
    )

    if not translated_title:
        translated_title = original_title

    normalized = normalize_title(
        translated_title
    )

    video["persian_title"] = normalized

    video["title_normalization_status"] = "completed"

    video["title_normalization_version"] = VERSION

    return video


def normalize_videos(videos):

    for video in videos:
        normalize_video(video)

    return videos
