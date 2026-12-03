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
# SOUTH EDUCATION AI 2.5
# =====================================================

PROJECT_NAME = "South Education AI"
VERSION = "2.5"
TRANSLATION_VERSION = "2.5"

BASE_DIR = "data"
DATABASE_FILE = os.path.join(BASE_DIR, "videos.json")
LOG_FILE = os.path.join(BASE_DIR, "system.log")

TRANSLATION_API = "https://api.mymemory.translated.net/get"

MAX_TRANSLATIONS_PER_RUN = 5
MAX_DESCRIPTION_CHARS = 3500
MAX_CHUNK_BYTES = 400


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
# CATEGORY DATABASE
# =====================================================

# امتیاز موضوعات تخصصی بیشتر از موضوعات عمومی است.

CATEGORIES = {
    "هوش مصنوعی و یادگیری ماشین": {
        "weight": 5,
        "keywords": [
            "artificial intelligence",
            "machine learning",
            "deep learning",
            "neural network",
            "generative ai",
            "large language model",
            "llm",
            "prompt engineering",
            "prompt injection",
            "ai agents",
            "agentic ai",
            "computer vision",
            "reinforcement learning",
            "diffusion models",
            "transformers",
            "هوش مصنوعی",
            "یادگیری ماشین"
        ]
    },

    "مهندسی برق و الکترونیک": {
        "weight": 5,
        "keywords": [
            "electrical engineering",
            "electronics",
            "electric circuit",
            "semiconductor",
            "power system",
            "signal processing",
            "microelectronics",
            "مهندسی برق",
            "الکترونیک"
        ]
    },

    "کامپیوتر و برنامه نویسی": {
        "weight": 5,
        "keywords": [
            "computer science",
            "programming",
            "software engineering",
            "python",
            "algorithm",
            "database",
            "operating system",
            "computer architecture",
            "علوم کامپیوتر",
            "برنامه نویسی"
        ]
    },

    "رباتیک و مکاترونیک": {
        "weight": 5,
        "keywords": [
            "robotics",
            "robot",
            "automation",
            "mechatronics",
            "autonomous systems",
            "رباتیک",
            "ربات"
        ]
    },

    "فیزیک و نجوم": {
        "weight": 5,
        "keywords": [
            "physics",
            "astronomy",
            "quantum mechanics",
            "relativity",
            "cosmology",
            "astrophysics",
            "فیزیک",
            "نجوم"
        ]
    },

    "ریاضیات و آمار": {
        "weight": 5,
        "keywords": [
            "mathematics",
            "calculus",
            "algebra",
            "statistics",
            "probability",
            "linear algebra",
            "ریاضیات",
            "آمار"
        ]
    },

    "پزشکی و علوم زیستی": {
        "weight": 5,
        "keywords": [
            "medicine",
            "biology",
            "medical",
            "genetics",
            "biotechnology",
            "neuroscience",
            "پزشکی",
            "زیست شناسی"
        ]
    },

    "شیمی و علوم مواد": {
        "weight": 5,
        "keywords": [
            "chemistry",
            "chemical engineering",
            "materials science",
            "nanotechnology",
            "شیمی",
            "علوم مواد"
        ]
    },

    "مهندسی مکانیک و عمران": {
        "weight": 5,
        "keywords": [
            "mechanical engineering",
            "civil engineering",
            "thermodynamics",
            "fluid mechanics",
            "مهندسی مکانیک",
            "مهندسی عمران"
        ]
    },

    "محیط زیست و علوم زمین": {
        "weight": 5,
        "keywords": [
            "environment",
            "climate change",
            "geology",
            "earth science",
            "sustainability",
            "محیط زیست"
        ]
    },

    "اقتصاد و مدیریت": {
        "weight": 5,
        "keywords": [
            "economics",
            "management",
            "business",
            "finance",
            "marketing",
            "اقتصاد",
            "مدیریت"
        ]
    },

    "علوم انسانی و اجتماعی": {
        "weight": 5,
        "keywords": [
            "psychology",
            "sociology",
            "philosophy",
            "history",
            "روانشناسی",
            "جامعه شناسی",
            "فلسفه"
        ]
    },

    "فناوری های نوین": {
        "weight": 4,
        "keywords": [
            "technology",
            "innovation",
            "blockchain",
            "cybersecurity",
            "cloud computing",
            "quantum computing",
            "فناوری",
            "امنیت سایبری"
        ]
    },

    "آموزش دانشگاهی": {
        "weight": 1,
        "keywords": [
            "lecture",
            "course",
            "university",
            "education",
            "tutorial",
            "academic",
            "آموزش",
            "دانشگاه",
            "درس"
        ]
    }
}


# =====================================================
# SCIENTIFIC GLOSSARY
# =====================================================

GLOSSARY = {
    "Diffusion LLMs": "مدل‌های زبانی بزرگ مبتنی بر انتشار",
    "Diffusion LLM": "مدل زبانی بزرگ مبتنی بر انتشار",
    "large language models": "مدل‌های زبانی بزرگ",
    "large language model": "مدل زبانی بزرگ",
    "prompt engineering": "مهندسی پرامپت",
    "prompt injection": "تزریق پرامپت",
    "indirect prompt injection": "تزریق غیرمستقیم پرامپت",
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
    "transformers": "ترنسفورمرها",
    "transformer": "ترنسفورمر",
    "red teaming": "آزمون نفوذ",
    "red-teaming": "آزمون نفوذ",
    "sandboxing": "اجرای ایزوله",
    "sandbox": "محیط ایزوله",
    "permission models": "مدل‌های مجوزدهی",
    "privacy risks": "خطرات حریم خصوصی",
    "privacy": "حریم خصوصی",
    "human-in-the-loop": "نظارت انسانی در حلقه تصمیم‌گیری",
    "reward hacking": "دست‌کاری سازوکار پاداش",
    "dual-LLM": "معماری دو مدل زبانی بزرگ",
    "dual LLM": "معماری دو مدل زبانی بزرگ",
    "threat modeling": "مدل‌سازی تهدید",
    "secure design patterns": "الگوهای طراحی امن",
    "output guardrails": "سازوکارهای حفاظتی خروجی",
    "autonomous systems": "سیستم‌های خودمختار",
    "electrical engineering": "مهندسی برق",
    "signal processing": "پردازش سیگنال",
    "power systems": "سیستم‌های قدرت",
    "semiconductors": "نیمه‌رساناها",
    "integrated circuits": "مدارهای مجتمع",
    "computer science": "علوم کامپیوتر",
    "software engineering": "مهندسی نرم‌افزار",
    "programming language": "زبان برنامه‌نویسی",
    "database": "پایگاه داده",
    "algorithms": "الگوریتم‌ها",
    "data science": "علم داده",
    "robotics": "رباتیک",
    "automation": "اتوماسیون",
    "mechatronics": "مکاترونیک",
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
    "Lecture": "جلسه",
    "Autumn": "پاییز",
    "Fall": "پاییز",
    "Spring": "بهار",
    "Winter": "زمستان",
    "Summer": "تابستان",
    "Quiz Review": "مرور آزمون",
    "Stanford University": "دانشگاه استنفورد",
    "Stanford Online": "آموزش آنلاین استنفورد",
    "Stanford": "استنفورد",
    "MIT OpenCourseWare": "دروس آزاد دانشگاه MIT",
    "IBM Technology": "فناوری IBM",
    "YouTube": "یوتیوب",
    "GitHub": "گیت‌هاب",
    "Python": "پایتون",
    "TensorFlow": "تنسورفلو",
    "PyTorch": "پای‌تورچ",
    "ChatGPT": "چت‌جی‌پی‌تی"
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

    for category, settings in CATEGORIES.items():

        score = 0

        for keyword in settings["keywords"]:

            keyword = keyword.lower()

            if keyword in text:

                # امتیاز تخصصی بیشتر است
                score += settings["weight"]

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
# TEXT CLEANING
# =====================================================

def clean_title(text):

    if not text:
        return ""

    text = html.unescape(text)

    text = re.sub(
        r"<[^>]+>",
        "",
        text
    )

    return re.sub(
        r"\s+",
        " ",
        text
    ).strip()


def clean_description(text):

    if not text:
        return ""

    text = html.unescape(text)

    text = re.sub(
        r"<[^>]+>",
        "",
        text
    )

    lines = []

    for line in text.splitlines():

        line = line.strip()

        if not line:
            lines.append("")
            continue

        lower = line.lower()

        # حذف تبلیغات ابتدایی
        if lower.startswith((
            "browse ",
            "subscribe ",
            "follow us ",
            "follow along ",
            "for more information "
        )):
            continue

        # لینک‌ها و فصل‌بندی حذف نمی‌شوند.
        lines.append(line)

    text = "\n".join(lines)

    return text[:MAX_DESCRIPTION_CHARS].strip()


# =====================================================
# PERSIAN NORMALIZATION
# =====================================================

def normalize_persian(text):

    text = text.replace("ي", "ی")
    text = text.replace("ك", "ک")

    text = re.sub(
        r"[ \t]+",
        " ",
        text
    )

    text = re.sub(
        r" +([،؛.!؟:])",
        r"\1",
        text
    )

    return text.strip()


def persian_digits(text):

    return str(text).translate(
        str.maketrans(
            "0123456789",
            "۰۱۲۳۴۵۶۷۸۹"
        )
    )


# =====================================================
# PROTECT SPECIAL CONTENT
# =====================================================

def protect_special_content(text):

    protected = {}

    patterns = [
        r"https?://[^\s]+",
        r"\b(?:\d{1,2}:)?\d{1,2}:\d{2}\b",
        r"\b[A-Z]{2,}\d+[A-Z0-9]*\b"
    ]

    counter = 0

    for pattern in patterns:

        matches = list(
            re.finditer(pattern, text)
        )

        for match in reversed(matches):

            original = match.group(0)

            placeholder = (
                "ZXQKEEP"
                + str(counter)
                + "ZXQ"
            )

            counter += 1

            protected[placeholder] = original

            text = (
                text[:match.start()]
                + placeholder
                + text[match.end():]
            )

    return text, protected


def restore_special_content(text, protected):

    for placeholder, original in protected.items():

        text = text.replace(
            placeholder,
            original
        )

    return text


# =====================================================
# PROTECT GLOSSARY
# =====================================================

def protect_glossary(text):

    protected = {}

    terms = sorted(
        GLOSSARY.items(),
        key=lambda item: len(item[0]),
        reverse=True
    )

    for index, (english, persian) in enumerate(terms):

        placeholder = (
            "ZXQTERM"
            + str(index)
            + "ZXQ"
        )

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
# SPLIT TEXT
# =====================================================

def split_text(text):

    words = text.split()

    chunks = []
    current = ""

    for word in words:

        candidate = (
            current + " " + word
        ).strip()

        if len(candidate.encode("utf-8")) > MAX_CHUNK_BYTES:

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
            "User-Agent": "SouthEducationAI/2.5"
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

            if int(
                result.get("responseStatus", 0)
            ) != 200:

                raise RuntimeError(
                    "Translation API error"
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

            time.sleep(
                2 * (attempt + 1)
            )


# =====================================================
# TRANSLATION ENGINE
# =====================================================

def translate_text(text):

    if not text.strip():
        return ""

    # محافظت از لینک‌ها، زمان‌ها و کد درس
    text, special = protect_special_content(text)

    # محافظت از اصطلاحات تخصصی
    text, glossary = protect_glossary(text)

    chunks = split_text(text)

    translated_chunks = []

    for chunk in chunks:

        translated_chunks.append(
            translate_chunk(chunk)
        )

        time.sleep(1)

    result = " ".join(translated_chunks)

    result = restore_glossary(
        result,
        glossary
    )

    result = restore_special_content(
        result,
        special
    )

    return normalize_persian(result)


# =====================================================
# TITLE TRANSLATION
# =====================================================

def translate_title(title):

    title = clean_title(title)

    sections = [
        item.strip()
        for item in title.split("|")
        if item.strip()
    ]

    translated_sections = []

    for section in sections:

        match = re.match(
            r"^Lecture\s+(\d+)\s*[-:–]?\s*(.*)$",
            section,
            flags=re.IGNORECASE
        )

        if match:

            number = persian_digits(
                match.group(1)
            )

            remainder = match.group(2).strip()

            translated = "جلسه " + number

            if remainder:

                translated += " ـ " + translate_text(
                    remainder
                )

            translated_sections.append(translated)

        else:

            translated_sections.append(
                translate_text(section)
            )

    return normalize_persian(
        " | ".join(translated_sections)
    )


# =====================================================
# DESCRIPTION TRANSLATION
# =====================================================

def translate_description(description):

    description = clean_description(description)

    if not description:
        return ""

    translated_lines = []

    for line in description.splitlines():

        stripped = line.strip()

        if not stripped:

            translated_lines.append("")
            continue

        # فصل‌بندی با زمان
        chapter = re.match(
            r"^((?:\d{1,2}:)?\d{1,2}:\d{2})\s+(.*)$",
            stripped
        )

        if chapter:

            timestamp = chapter.group(1)
            chapter_text = chapter.group(2)

            translated = translate_text(
                chapter_text
            )

            translated_lines.append(
                timestamp + " " + translated
            )

            continue

        # حفظ Q و A
        qa = re.match(
            r"^([QA]):\s*(.*)$",
            stripped,
            flags=re.IGNORECASE
        )

        if qa:

            label = qa.group(1).upper()
            content = qa.group(2)

            translated = translate_text(content)

            if label == "Q":
                translated_lines.append(
                    "پرسش: " + translated
                )
            else:
                translated_lines.append(
                    "پاسخ: " + translated
                )

            continue

        translated_lines.append(
            translate_text(stripped)
        )

    return "\n".join(
        translated_lines
    )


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
            "User-Agent": "SouthEducationAI/2.5"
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

            print(
                "New video:",
                video["title"]
            )

            print(
                "Category:",
                processed["category"]
            )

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

        logging.info(
            "%s checked successfully. New videos: %s",
            channel["name"],
            new_count
        )

        print("New videos:", new_count)

    except Exception as error:

        logging.exception(
            "Channel error: %s",
            channel["name"]
        )

        print(
            "Channel error:",
            str(error)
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
    print("SOUTH TRANSLATION ENGINE", VERSION)
    print("Pending translations:", len(pending))
    print("=" * 50)

    selected = pending[:MAX_TRANSLATIONS_PER_RUN]

    translated_count = 0

    for video in selected:

        if translate_video(video):
            translated_count += 1

        # ذخیره پیشرفت بعد از هر ویدئو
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

        print(
            category,
            ":",
            count
        )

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

    # مرحله اول: دریافت ویدئوها

    for channel_key, channel in CHANNELS.items():

        update_channel(
            database,
            channel_key,
            channel
        )

        save_database(database)

    # مرحله دوم: اصلاح دسته‌بندی ویدئوهای قبلی

    for video in database["videos"].values():

        categories = detect_categories(
            video.get("title", ""),
            video.get("description", "")
        )

        video["category"] = categories["primary"]
        video["related_categories"] = categories["related"]
        video["category_scores"] = categories["scores"]

    # مرحله سوم: ترجمه

    translate_pending_videos(database)

    # مرحله چهارم: ذخیره

    save_database(database)

    # مرحله پنجم: گزارش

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

        print(
            "SYSTEM ERROR:",
            str(error)
        )

        raise
