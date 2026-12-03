```python
import re
import logging

logger = logging.getLogger(__name__)

VERSION = "6.1"


# =====================================================
# دسته‌بندی موضوعی
# =====================================================

CATEGORIES = {

    "هوش مصنوعی": [
        "artificial intelligence",
        "ai system",
        "ai agent",
        "intelligent agent",
        "generative ai",
        "large language model",
        "llm",
        "chatgpt",
        "prompt engineering",
        "prompt injection",
        "transformer",
        "diffusion model",
        "هوش مصنوعی",
        "عامل هوشمند",
        "مدل زبانی بزرگ",
        "مدل مولد",
        "مهندسی پرامپت",
        "ترنسفورمر"
    ],

    "یادگیری ماشین": [
        "machine learning",
        "supervised learning",
        "unsupervised learning",
        "reinforcement learning",
        "decision tree",
        "random forest",
        "classification",
        "regression",
        "clustering",
        "یادگیری ماشین",
        "یادگیری نظارت شده",
        "یادگیری بدون نظارت",
        "یادگیری تقویتی",
        "درخت تصمیم",
        "جنگل تصادفی",
        "خوشه بندی",
        "رگرسیون"
    ],

    "یادگیری عمیق": [
        "deep learning",
        "neural network",
        "convolutional neural network",
        "cnn",
        "recurrent neural network",
        "rnn",
        "deep neural network",
        "backpropagation",
        "یادگیری عمیق",
        "شبکه عصبی",
        "شبکه عصبی عمیق",
        "شبکه عصبی کانولوشنی",
        "پس انتشار خطا"
    ],

    "رباتیک": [
        "robotics",
        "robot",
        "autonomous robot",
        "robot control",
        "motion planning",
        "robot navigation",
        "computer vision robot",
        "رباتیک",
        "ربات",
        "ربات خودمختار",
        "کنترل ربات",
        "مسیریابی ربات",
        "برنامه ریزی حرکت"
    ],

    "مهندسی برق و الکترونیک": [
        "electrical engineering",
        "electronics",
        "circuit design",
        "analog circuit",
        "digital circuit",
        "power electronics",
        "signal processing",
        "control systems",
        "microcontroller",
        "embedded systems",
        "semiconductor",
        "مهندسی برق",
        "الکترونیک",
        "مدار الکتریکی",
        "طراحی مدار",
        "مدار آنالوگ",
        "مدار دیجیتال",
        "الکترونیک قدرت",
        "پردازش سیگنال",
        "سیستم کنترل",
        "میکروکنترلر",
        "سیستم نهفته",
        "نیمه هادی"
    ],

    "علوم کامپیوتر": [
        "computer science",
        "algorithm",
        "data structure",
        "operating system",
        "database",
        "software engineering",
        "programming",
        "python",
        "computer architecture",
        "distributed systems",
        "علوم کامپیوتر",
        "الگوریتم",
        "ساختمان داده",
        "سیستم عامل",
        "پایگاه داده",
        "مهندسی نرم افزار",
        "برنامه نویسی",
        "معماری کامپیوتر",
        "سیستم توزیع شده"
    ],

    "امنیت سایبری": [
        "cybersecurity",
        "cyber security",
        "network security",
        "information security",
        "cryptography",
        "vulnerability",
        "malware",
        "penetration testing",
        "security architecture",
        "guardrails",
        "امنیت سایبری",
        "امنیت شبکه",
        "امنیت اطلاعات",
        "رمزنگاری",
        "آسیب پذیری",
        "بدافزار",
        "تست نفوذ",
        "معماری امنیت"
    ],

    "ریاضیات": [
        "mathematics",
        "linear algebra",
        "calculus",
        "differential equation",
        "probability",
        "statistics",
        "optimization",
        "fourier",
        "geometry",
        "ریاضیات",
        "جبر خطی",
        "حساب دیفرانسیل",
        "معادله دیفرانسیل",
        "احتمال",
        "آمار",
        "بهینه سازی",
        "سری فوریه",
        "هندسه"
    ],

    "فیزیک": [
        "physics",
        "quantum physics",
        "quantum mechanics",
        "electromagnetism",
        "thermodynamics",
        "mechanics",
        "optics",
        "particle physics",
        "فیزیک",
        "فیزیک کوانتومی",
        "مکانیک کوانتومی",
        "الکترومغناطیس",
        "ترمودینامیک",
        "مکانیک",
        "نورشناسی",
        "فیزیک ذرات"
    ],

    "آموزش دانشگاهی": [
        "university course",
        "lecture",
        "course introduction",
        "classroom",
        "academic course",
        "tutorial",
        "lesson",
        "دوره دانشگاهی",
        "سخنرانی",
        "آموزش دانشگاهی",
        "کلاس درس",
        "درس آموزشی",
        "آموزش"
    ]
}


PERSIAN_CATEGORY_NAMES = {
    category: category
    for category in CATEGORIES
}


# =====================================================
# نرمال‌سازی متن
# =====================================================

def normalize_text(text):
    """Normalize Persian and English text."""

    text = str(text or "").lower()

    # یکسان‌سازی حروف فارسی و عربی
    text = text.replace("ي", "ی")
    text = text.replace("ك", "ک")

    # یکسان‌سازی اعداد فارسی و عربی
    translation_table = str.maketrans(
        "۰۱۲۳۴۵۶۷۸۹",
        "0123456789"
    )

    text = text.translate(
        translation_table
    )

    # حذف لینک‌ها
    text = re.sub(
        r"https?://\S+",
        " ",
        text
    )

    # حفظ حروف فارسی، انگلیسی و اعداد
    text = re.sub(
        r"[^a-z0-9آ-ی+#.\s]",
        " ",
        text
    )

    # یکسان‌سازی فاصله‌ها
    text = re.sub(
        r"\s+",
        " ",
        text
    )

    return text.strip()


# =====================================================
# محاسبه امتیاز دسته‌ها
# =====================================================

def calculate_category_scores(text):

    normalized = normalize_text(text)

    scores = {}

    for category, keywords in CATEGORIES.items():

        score = 0

        for keyword in keywords:

            keyword = normalize_text(
                keyword
            )

            if not keyword:
                continue

            pattern = (
                r"(?<![\w])"
                + re.escape(keyword)
                + r"(?![\w])"
            )

            matches = re.findall(
                pattern,
                normalized
            )

            if matches:

                # عبارت‌های چندکلمه‌ای وزن بیشتری دارند.
                weight = (
                    3 if " " in keyword else 1
                )

                score += len(matches) * weight

        scores[category] = score

    return scores


# =====================================================
# طبقه‌بندی یک ویدئو
# =====================================================

def classify_video(video):

    if video.get("permission_status") == "blocked":

        video["classification_status"] = "blocked_by_user"

        return video

    # جمع‌آوری متن‌های موجود
    text_fields = [
        "title",
        "description",
        "persian_title",
        "persian_description",
        "persian_summary",
        "persian_transcript"
    ]

    text_parts = []

    for field in text_fields:

        value = video.get(field)

        if isinstance(value, str) and value.strip():

            text_parts.append(value)

    text = " ".join(text_parts)

    if not text.strip():

        video["classification_status"] = "waiting_for_text"

        return video

    scores = calculate_category_scores(
        text
    )

    ranked = sorted(
        scores.items(),
        key=lambda item: item[1],
        reverse=True
    )

    matched = [
        category
        for category, score in ranked
        if score > 0
    ]

    if not matched:

        main_category = "سایر موضوعات"

    else:

        main_category = matched[0]

    video["category"] = main_category

    video["related_categories"] = matched[1:4]

    video["category_scores"] = scores

    video["classification_status"] = "completed"

    logger.info(
        "Video classified: %s | %s",
        video.get("id"),
        main_category
    )

    return video


# =====================================================
# طبقه‌بندی همه ویدئوها
# =====================================================

def classify_all(videos):

    for video in videos:

        if not isinstance(video, dict):
            continue

        if video.get("permission_status") == "blocked":

            video["classification_status"] = "blocked_by_user"

            continue

        if video.get("classification_status") == "completed":
            continue

        try:

            classify_video(video)

        except Exception:

            logger.exception(
                "Classification failed for %s",
                video.get("id")
            )

            video["classification_status"] = "failed"

    return videos
```
