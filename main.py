import os
import re
import json
import time
import html
import logging
import urllib.request
import urllib.parse
import xml.etree.ElementTree as ET

from datetime import datetime, timezone


# =====================================================
# SOUTH EDUCATION AI 2.4
# =====================================================

PROJECT_NAME = "South Education AI"
VERSION = "2.4"
TRANSLATION_VERSION = "2.4"

BASE_DIR = "data"
DATABASE_FILE = os.path.join(BASE_DIR, "videos.json")
LOG_FILE = os.path.join(BASE_DIR, "system.log")

TRANSLATION_API = "https://api.mymemory.translated.net/get"

MAX_TRANSLATION_BYTES = 450
MAX_DESCRIPTION_CHARS = 1200
MAX_TRANSLATIONS_PER_RUN = 5


# =====================================================
# CHANNELS
# =====================================================

CHANNELS = {
    "stanford": {
        "name": "Stanford Online",
        "id": "UCBa5G_ESCn8Yd4vw5U-gIcg"
    },
    "mit": {
        "name": "MIT OpenCourseWare",
        "id": "UCEBb1b_L6zDS3xTUrIALZOw"
    },
    "ibm": {
        "name": "IBM Technology",
        "id": "UCKWaEZ-_VweaEx1j62do_vQ"
    }
}


NAMESPACES = {
    "atom": "http://www.w3.org/2005/Atom",
    "yt": "http://www.youtube.com/xml/schemas/2015",
    "media": "http://search.yahoo.com/mrss/"
}


# =====================================================
# SCIENTIFIC CATEGORIES
# =====================================================

CATEGORIES = {
    "هوش مصنوعی و یادگیری ماشین": [
        "artificial intelligence",
        "machine learning",
        "deep learning",
        "neural network",
        "generative ai",
        "large language model",
        "llm",
        "prompt engineering",
        "computer vision",
        "هوش مصنوعی",
        "یادگیری ماشین"
    ],

    "مهندسی برق و الکترونیک": [
        "electrical engineering",
        "electronics",
        "circuit",
        "semiconductor",
        "power system",
        "signal processing",
        "مهندسی برق",
        "الکترونیک",
        "مدار"
    ],

    "کامپیوتر و برنامه نویسی": [
        "computer science",
        "programming",
        "software engineering",
        "python",
        "algorithm",
        "database",
        "علوم کامپیوتر",
        "برنامه نویسی",
        "الگوریتم"
    ],

    "فیزیک و نجوم": [
        "physics",
        "astronomy",
        "quantum",
        "relativity",
        "cosmology",
        "فیزیک",
        "نجوم",
        "کوانتوم"
    ],

    "ریاضیات و آمار": [
        "mathematics",
        "calculus",
        "algebra",
        "statistics",
        "probability",
        "ریاضیات",
        "جبر",
        "آمار"
    ],

    "پزشکی و علوم زیستی": [
        "medicine",
        "biology",
        "medical",
        "genetics",
        "biotechnology",
        "neuroscience",
        "پزشکی",
        "زیست شناسی"
    ],

    "شیمی و علوم مواد": [
        "chemistry",
        "chemical engineering",
        "materials science",
        "nanotechnology",
        "شیمی",
        "علوم مواد"
    ],

    "مهندسی مکانیک و عمران": [
        "mechanical engineering",
        "civil engineering",
        "thermodynamics",
        "fluid mechanics",
        "مهندسی مکانیک",
        "مهندسی عمران"
    ],

    "رباتیک و مکاترونیک": [
        "robotics",
        "robot",
        "automation",
        "mechatronics",
        "autonomous systems",
        "رباتیک",
        "ربات"
    ],

    "محیط زیست و علوم زمین": [
        "environment",
        "climate change",
        "geology",
        "earth science",
        "sustainability",
        "محیط زیست"
    ],

    "اقتصاد و مدیریت": [
        "economics",
        "management",
        "business",
        "finance",
        "marketing",
        "اقتصاد",
        "مدیریت"
    ],

    "علوم انسانی و اجتماعی": [
        "psychology",
        "sociology",
        "philosophy",
        "history",
        "روانشناسی",
        "جامعه شناسی",
        "فلسفه"
    ],

    "آموزش دانشگاهی": [
        "lecture",
        "course",
        "university",
        "education",
        "tutorial",
        "academic",
        "آموزش",
        "دانشگاه",
        "درس"
    ],

    "فناوری های نوین": [
        "technology",
        "innovation",
        "blockchain",
        "cybersecurity",
        "cloud computing",
        "quantum computing",
        "فناوری",
        "امنیت سایبری"
    ]
}


# =====================================================
# SCIENTIFIC GLOSSARY
# =====================================================

GLOSSARY = {
    # Artificial Intelligence

    "Diffusion LLMs": "مدل‌های زبانی بزرگ مبتنی بر انتشار",
    "Diffusion LLM": "مدل زبانی بزرگ مبتنی بر انتشار",
    "large language models": "مدل‌های زبانی بزرگ",
    "large language model": "مدل زبانی بزرگ",
    "prompt engineering": "مهندسی پرامپت",
    "prompt injection": "تزریق پرامپت",
    "artificial intelligence": "هوش مصنوعی",
    "machine learning": "یادگیری ماشین",
    "deep learning": "یادگیری عمیق",
    "neural networks": "شبکه‌های عصبی",
    "neural network": "شبکه عصبی",
    "natural language processing": "پردازش زبان طبیعی",
    "computer vision": "بینایی ماشین",
    "reinforcement learning": "یادگیری تقویتی",
    "generative AI": "هوش مصنوعی مولد",
    "agent safety": "ایمنی عامل هوشمند",
    "AI agents": "عامل‌های هوش مصنوعی",
    "AI agent": "عامل هوش مصنوعی",
    "guardrails": "سازوکارهای حفاظتی",
    "hyperparameters": "ابرپارامترها",
    "hyperparameter": "ابرپارامتر",
    "optimization": "بهینه‌سازی",
    "predictions": "پیش‌بینی‌ها",
    "prediction": "پیش‌بینی",
    "transformers": "ترنسفورمرها",
    "transformer": "ترنسفورمر",
    "LLMs": "مدل‌های زبانی بزرگ",
    "LLM": "مدل زبانی بزرگ",

    # Electrical Engineering

    "electrical engineering": "مهندسی برق",
    "electronic engineering": "مهندسی الکترونیک",
    "signal processing": "پردازش سیگنال",
    "power systems": "سیستم‌های قدرت",
    "power system": "سیستم قدرت",
    "semiconductors": "نیمه‌رساناها",
    "semiconductor": "نیمه‌رسانا",
    "integrated circuits": "مدارهای مجتمع",
    "integrated circuit": "مدار مجتمع",
    "electric circuits": "مدارهای الکتریکی",
    "electric circuit": "مدار الکتریکی",

    # Computer Science

    "computer science": "علوم کامپیوتر",
    "software engineering": "مهندسی نرم‌افزار",
    "programming language": "زبان برنامه‌نویسی",
    "database": "پایگاه داده",
    "algorithms": "الگوریتم‌ها",
    "algorithm": "الگوریتم",
    "data science": "علم داده",
    "big data": "کلان‌داده",
    "cloud computing": "رایانش ابری",
    "cybersecurity": "امنیت سایبری",

    # Robotics and Science

    "robotics": "رباتیک",
    "automation": "اتوماسیون",
    "mechatronics": "مکاترونیک",
    "autonomous systems": "سیستم‌های خودمختار",
    "quantum computing": "رایانش کوانتومی",
    "quantum mechanics": "مکانیک کوانتومی",
    "thermodynamics": "ترمودینامیک",
    "fluid mechanics": "مکانیک سیالات",
    "physics": "فیزیک",
    "mathematics": "ریاضیات",
    "statistics": "آمار",
    "chemistry": "شیمی",
    "biology": "زیست‌شناسی",
    "engineering": "مهندسی",

    # Academic Terms

    "Lecture": "جلسه",
    "lecture": "جلسه",
    "Autumn": "پاییز",
    "autumn": "پاییز",
    "Fall": "پاییز",
    "Spring": "بهار",
    "Winter": "زمستان",
    "Summer": "تابستان",
    "Quiz Review": "مرور آزمون",
    "Course": "درس",
    "course": "درس",

    # Universities and Names

    "Stanford University": "دانشگاه استنفورد",
    "Stanford Online": "آموزش آنلاین استنفورد",
    "Stanford": "استنفورد",
    "MIT OpenCourseWare": "دروس آزاد دانشگاه MIT",
    "Massachusetts Institute of Technology": "مؤسسه فناوری ماساچوست",
    "IBM Technology": "فناوری IBM",
    "IBM": "آی‌بی‌ام",

    # Technologies

    "YouTube": "یوتیوب",
    "GitHub": "گیت‌هاب",
    "Python": "پایتون",
    "Java": "جاوا",
    "TensorFlow": "تنسورفلو",
    "PyTorch": "پای‌تورچ",
    "ChatGPT": "چت‌جی‌پی‌تی",
    "API": "API",

    # Course Codes and Names

    "CME295": "CME295",
    "CS329Z": "CS329Z",
    "Diyi Yang": "Diyi Yang",
    "Tatsunori Hashimoto": "Tatsunori Hashimoto"
}


# =====================================================
# INITIALIZATION
# =====================================================

os.makedirs(BASE_DIR, exist_ok=True)

logging.basicConfig(
    filename=LOG_FILE,
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
    encoding="utf-8"
)


# =====================================================
# DATABASE
# =====================================================

def empty_database():
    return {
        "project": PROJECT_NAME,
        "version": VERSION,
        "videos": {},
        "channels": {},
        "last_update": None
    }


def load_database():

    if not os.path.exists(DATABASE_FILE):
        return empty_database()

    with open(
        DATABASE_FILE,
        "r",
        encoding="utf-8"
    ) as file:
        data = json.load(file)

    if not isinstance(data, dict):
        raise RuntimeError("Invalid database format")

    if "videos" not in data:

        old_data = data
        data = empty_database()

        for key, value in old_data.items():

            if (
                isinstance(value, dict)
                and "video_id" in value
            ):
                data["videos"][key] = value

    data.setdefault("project", PROJECT_NAME)
    data.setdefault("version", VERSION)
    data.setdefault("videos", {})
    data.setdefault("channels", {})
    data.setdefault("last_update", None)

    if not isinstance(data["videos"], dict):
        data["videos"] = {}

    if not isinstance(data["channels"], dict):
        data["channels"] = {}

    return data


def save_database(database):

    database["version"] = VERSION

    database["last_update"] = datetime.now(
        timezone.utc
    ).isoformat()

    temporary_file = DATABASE_FILE + ".tmp"

    with open(
        temporary_file,
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(
            database,
            file,
            ensure_ascii=False,
            indent=2
        )

    os.replace(
        temporary_file,
        DATABASE_FILE
    )


# =====================================================
# CATEGORY DETECTION
# =====================================================

def detect_categories(title, description):

    text = (
        str(title) + " " + str(description)
    ).lower()

    scores = {}

    for category, keywords in CATEGORIES.items():

        score = 0

        for keyword in keywords:

            if keyword.lower() in text:
                score += 1

        if score:
            scores[category] = score

    sorted_scores = sorted(
        scores.items(),
        key=lambda item: item[1],
        reverse=True
    )

    if not sorted_scores:
        return {
            "primary": "دسته‌بندی نشده",
            "related": [],
            "scores": {}
        }

    return {
        "primary": sorted_scores[0][0],
        "related": [
            item[0]
            for item in sorted_scores[1:]
        ],
        "scores": dict(sorted_scores)
    }


# =====================================================
# CLEANING
# =====================================================

def clean_description(text):

    if not text:
        return ""

    text = html.unescape(text)

    text = re.sub(
        r"<[^>]+>",
        " ",
        text
    )

    result = []

    promotional_starts = (
        "for more information",
        "browse ",
        "subscribe",
        "follow us",
        "follow along",
        "visit our",
        "visit:",
        "learn more",
        "to learn more",
        "check out our"
    )

    for line in text.splitlines():

        line = line.strip()

        if not line:
            continue

        lower = line.lower()

        if any(
            lower.startswith(item)
            for item in promotional_starts
        ):
            continue

        # Remove lines containing only timestamps

        if re.match(
            r"^(?:\d{1,2}:)?\d{1,2}:\d{2}(?:\s+.*)?$",
            line
        ):
            continue

        # Remove URLs

        line = re.sub(
            r"https?://\S+|www\.\S+",
            "",
            line
        )

        result.append(line)

    text = " ".join(result)

    # Remove remaining timestamps

    text = re.sub(
        r"\b(?:\d{1,2}:)?\d{1,2}:\d{2}\b",
        "",
        text
    )

    text = re.sub(
        r"\s+",
        " ",
        text
    )

    return text.strip()


def clean_title(text):

    if not text:
        return ""

    text = html.unescape(text)

    text = re.sub(
        r"<[^>]+>",
        "",
        text
    )

    text = re.sub(
        r"\s+",
        " ",
        text
    )

    return text.strip()


# =====================================================
# PERSIAN NORMALIZATION
# =====================================================

def normalize_persian(text):

    if not text:
        return ""

    text = html.unescape(text)

    text = text.replace("ي", "ی")
    text = text.replace("ك", "ک")

    text = re.sub(
        r"\s+([،؛.!؟:])",
        r"\1",
        text
    )

    text = re.sub(
        r"([،؛.!؟:])(?=\S)",
        r"\1 ",
        text
    )

    text = re.sub(
        r"\s+",
        " ",
        text
    )

    return text.strip()


def convert_digits_to_persian(text):

    digits = str.maketrans(
        "0123456789",
        "۰۱۲۳۴۵۶۷۸۹"
    )

    return text.translate(digits)


# =====================================================
# GLOSSARY PROTECTION
# =====================================================

def protect_glossary(text):

    protected = {}

    terms = sorted(
        GLOSSARY.items(),
        key=lambda item: len(item[0]),
        reverse=True
    )

    for index, (english, persian) in enumerate(terms):

        placeholder = f"ZXQTERM{index:04d}ZXQ"

        pattern = re.compile(
            r"(?<![A-Za-z0-9])"
            + re.escape(english)
            + r"(?![A-Za-z0-9])",
            re.IGNORECASE
        )

        if pattern.search(text):

            text = pattern.sub(
                placeholder,
                text
            )

            protected[placeholder] = persian

    return text, protected


def restore_glossary(text, protected):

    for placeholder, persian in protected.items():

        text = re.sub(
            re.escape(placeholder),
            persian,
            text,
            flags=re.IGNORECASE
        )

    return text


# =====================================================
# TEXT SPLITTING
# =====================================================

def split_text(text, max_bytes=MAX_TRANSLATION_BYTES):

    words = text.split()

    chunks = []
    current = ""

    for word in words:

        candidate = (
            current + " " + word
        ).strip()

        if len(candidate.encode("utf-8")) > max_bytes:

            if current:
                chunks.append(current)

            current = word

        else:
            current = candidate

    if current:
        chunks.append(current)

    return chunks


# =====================================================
# TRANSLATION API
# =====================================================

def translate_chunk(chunk):

    params = urllib.parse.urlencode({
        "q": chunk,
        "langpair": "en|fa"
    })

    url = TRANSLATION_API + "?" + params

    request = urllib.request.Request(
        url,
        headers={
            "User-Agent": "SouthEducationAI/2.4"
        }
    )

    for attempt in range(3):

        try:

            with urllib.request.urlopen(
                request,
                timeout=30
            ) as response:

                result = json.loads(
                    response.read().decode("utf-8")
                )

            if int(result.get("responseStatus", 0)) != 200:
                raise RuntimeError(
                    "Translation API error: "
                    + str(result.get("responseStatus"))
                )

            translated = result.get(
                "responseData", {}
            ).get(
                "translatedText", ""
            )

            if not translated:
                raise RuntimeError("Empty translation")

            return html.unescape(translated)

        except Exception:

            if attempt == 2:
                raise

            time.sleep(2 * (attempt + 1))


# =====================================================
# TRANSLATION ENGINE
# =====================================================

def translate_text(text):

    if not text:
        return ""

    protected_text, protected_terms = protect_glossary(
        text
    )

    chunks = split_text(
        protected_text
    )

    translated_chunks = []

    for chunk in chunks:

        translated = translate_chunk(chunk)

        translated_chunks.append(translated)

        time.sleep(1)

    result = " ".join(translated_chunks)

    result = restore_glossary(
        result,
        protected_terms
    )

    result = normalize_persian(result)

    return result


# =====================================================
# TITLE TRANSLATION
# =====================================================

def translate_title(title):

    title = clean_title(title)

    if not title:
        return ""

    # Keep sections separated by vertical bars

    sections = [
        section.strip()
        for section in title.split("|")
        if section.strip()
    ]

    translated_sections = []

    for section in sections:

        # Handle Lecture 8, Lecture 14, etc.

        match = re.match(
            r"^(Lecture)\s+(\d+)\s*[-:–]?\s*(.*)$",
            section,
            flags=re.IGNORECASE
        )

        if match:

            number = match.group(2)
            remainder = match.group(3).strip()

            translated_remainder = ""

            if remainder:
                translated_remainder = translate_text(
                    remainder
                )

            translated_section = (
                "جلسه "
                + convert_digits_to_persian(number)
            )

            if translated_remainder:
                translated_section += " ـ " + translated_remainder

            translated_sections.append(
                translated_section
            )

        else:

            translated_sections.append(
                translate_text(section)
            )

    result = " | ".join(translated_sections)

    return normalize_persian(result)


# =====================================================
# DESCRIPTION TRANSLATION
# =====================================================

def translate_description(description):

    cleaned = clean_description(description)

    if not cleaned:
        return ""

    cleaned = cleaned[:MAX_DESCRIPTION_CHARS]

    return translate_text(cleaned)


# =====================================================
# VIDEO TRANSLATION
# =====================================================

def translate_video(video):

    if (
        video.get("translation_status") == "completed"
        and video.get("translation_engine_version")
        == TRANSLATION_VERSION
    ):
        return True

    try:

        print(
            "Translating:",
            video.get("title", "")
        )

        video["persian_title"] = translate_title(
            video.get("title", "")
        )

        video["persian_description"] = translate_description(
            video.get("description", "")
        )

        video["translation_status"] = "completed"

        video["translation_engine_version"] = (
            TRANSLATION_VERSION
        )

        video["translated_at"] = datetime.now(
            timezone.utc
        ).isoformat()

        video.pop(
            "translation_error",
            None
        )

        print(
            "Translation completed:",
            video["persian_title"]
        )

        return True

    except Exception as error:

        video["translation_status"] = "pending"

        video["translation_error"] = str(error)

        logging.exception(
            "Translation failed: %s",
            video.get("video_id")
        )

        print(
            "Translation failed:",
            str(error)
        )

        return False


# =====================================================
# YOUTUBE RSS
# =====================================================

def fetch_channel(channel):

    url = (
        "https://www.youtube.com/feeds/videos.xml"
        "?channel_id="
        + urllib.parse.quote(channel["id"])
    )

    request = urllib.request.Request(
        url,
        headers={
            "User-Agent": "SouthEducationAI/2.4"
        }
    )

    with urllib.request.urlopen(
        request,
        timeout=40
    ) as response:

        content = response.read()

    root = ET.fromstring(content)

    videos = []

    entries = root.findall(
        "atom:entry",
        NAMESPACES
    )

    for entry in entries:

        video_id = entry.findtext(
            "yt:videoId",
            default="",
            namespaces=NAMESPACES
        )

        title = entry.findtext(
            "atom:title",
            default="",
            namespaces=NAMESPACES
        )

        published = entry.findtext(
            "atom:published",
            default="",
            namespaces=NAMESPACES
        )

        author = entry.findtext(
            "atom:author/atom:name",
            default="",
            namespaces=NAMESPACES
        )

        description = entry.findtext(
            "media:group/media:description",
            default="",
            namespaces=NAMESPACES
        )

        if not video_id:
            continue

        videos.append({
            "video_id": video_id,
            "title": title,
            "description": description,
            "published": published,
            "author": author,
            "url": (
                "https://www.youtube.com/watch?v="
                + video_id
            )
        })

    return videos


# =====================================================
# VIDEO PROCESSING
# =====================================================

def process_video(video, channel_key, channel_name):

    categories = detect_categories(
        video["title"],
        video["description"]
    )

    return {
        "video_id": video["video_id"],
        "title": video["title"],
        "description": video["description"],
        "published": video["published"],
        "author": video["author"],
        "url": video["url"],

        "channel_key": channel_key,
        "channel_name": channel_name,

        "category": categories["primary"],
        "related_categories": categories["related"],
        "category_scores": categories["scores"],

        "translation_status": "pending",
        "translation_engine_version": None,

        "persian_title": None,
        "persian_description": None,
        "translated_at": None,

        "summary_status": "pending",
        "persian_summary": None,

        "permission_status": "not_checked",
        "status": "discovered",

        "discovered_at": datetime.now(
            timezone.utc
        ).isoformat()
    }


# =====================================================
# CHANNEL MANAGER
# =====================================================

def update_channel(database, channel_key, channel):

    print()
    print("=" * 50)
    print("Checking:", channel["name"])
    print("=" * 50)

    try:

        videos = fetch_channel(channel)

        new_count = 0

        for video in videos:

            video_id = video["video_id"]

            if video_id in database["videos"]:
                continue

            processed = process_video(
                video,
                channel_key,
                channel["name"]
            )

            database["videos"][video_id] = processed

            new_count += 1

            print("New video:", video["title"])
            print("Category:", processed["category"])

        database["channels"][channel_key] = {
            "name": channel["name"],
            "channel_id": channel["id"],
            "last_check": datetime.now(
                timezone.utc
            ).isoformat(),
            "videos_found": len(videos),
            "new_videos": new_count,
            "status": "success"
        }

        print("New videos:", new_count)

        logging.info(
            "%s checked successfully. New videos: %s",
            channel["name"],
            new_count
        )

    except Exception as error:

        print("Channel error:", str(error))

        logging.exception(
            "Channel error: %s",
            channel["name"]
        )

        database["channels"][channel_key] = {
            "name": channel["name"],
            "channel_id": channel["id"],
            "last_check": datetime.now(
                timezone.utc
            ).isoformat(),
            "status": "failed",
            "error": str(error)
        }


# =====================================================
# TRANSLATION QUEUE
# =====================================================

def translate_pending_videos(database):

    pending = []

    for video in database["videos"].values():

        if (
            video.get("translation_status") != "completed"
            or video.get("translation_engine_version")
            != TRANSLATION_VERSION
        ):
            pending.append(video)

    print()
    print("=" * 50)
    print("SOUTH TRANSLATION ENGINE", TRANSLATION_VERSION)
    print("Pending translations:", len(pending))
    print("=" * 50)

    selected = pending[:MAX_TRANSLATIONS_PER_RUN]

    translated_count = 0

    for video in selected:

        if translate_video(video):
            translated_count += 1

        # Save progress after each video

        save_database(database)

    print()
    print("Translated this run:", translated_count)
    print(
        "Remaining:",
        max(0, len(pending) - len(selected))
    )
    print("=" * 50)


# =====================================================
# STATISTICS
# =====================================================

def show_statistics(database):

    videos = database["videos"]

    category_counts = {}

    completed = 0
    pending = 0

    for video in videos.values():

        category = video.get(
            "category",
            "دسته‌بندی نشده"
        )

        category_counts[category] = (
            category_counts.get(category, 0) + 1
        )

        if (
            video.get("translation_status") == "completed"
            and video.get("translation_engine_version")
            == TRANSLATION_VERSION
        ):
            completed += 1
        else:
            pending += 1

    print()
    print("=" * 50)
    print("SOUTH EDUCATION AI STATISTICS")
    print("=" * 50)

    print("Total videos:", len(videos))
    print("Translations completed:", completed)
    print("Translations pending:", pending)

    print()
    print("Categories:")

    for category, count in sorted(
        category_counts.items(),
        key=lambda item: item[1],
        reverse=True
    ):
        print(category, ":", count)

    print("=" * 50)


# =====================================================
# MAIN
# =====================================================

def main():

    print()
    print("=" * 50)
    print(PROJECT_NAME)
    print("Version:", VERSION)
    print("=" * 50)

    database = load_database()

    # 1. Discover new videos

    for channel_key, channel in CHANNELS.items():

        update_channel(
            database,
            channel_key,
            channel
        )

        save_database(database)

    # 2. Translate videos

    translate_pending_videos(database)

    # 3. Save database

    save_database(database)

    # 4. Show statistics

    show_statistics(database)

    print()
    print("Database saved successfully.")
    print("South Education AI finished.")


# =====================================================
# START
# =====================================================

if __name__ == "__main__":

    try:
        main()

    except Exception as error:

        logging.exception(
            "Fatal system error"
        )

        print("SYSTEM ERROR:", str(error))

        raise
