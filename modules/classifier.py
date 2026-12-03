import re
import logging

logger = logging.getLogger(__name__)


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
        "diffusion model"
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
        "clustering"
    ],

    "یادگیری عمیق": [
        "deep learning",
        "neural network",
        "convolutional neural network",
        "cnn",
        "recurrent neural network",
        "rnn",
        "deep neural network",
        "backpropagation"
    ],

    "رباتیک": [
        "robotics",
        "robot",
        "autonomous robot",
        "robot control",
        "motion planning",
        "robot navigation",
        "computer vision robot"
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
        "semiconductor"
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
        "distributed systems"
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
        "guardrails"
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
        "geometry"
    ],

    "فیزیک": [
        "physics",
        "quantum physics",
        "quantum mechanics",
        "electromagnetism",
        "thermodynamics",
        "mechanics",
        "optics",
        "particle physics"
    ],

    "آموزش دانشگاهی": [
        "university course",
        "lecture",
        "course introduction",
        "classroom",
        "academic course",
        "tutorial",
        "lesson"
    ]
}


PERSIAN_CATEGORY_NAMES = {
    "هوش مصنوعی": "هوش مصنوعی",
    "یادگیری ماشین": "یادگیری ماشین",
    "یادگیری عمیق": "یادگیری عمیق",
    "رباتیک": "رباتیک",
    "مهندسی برق و الکترونیک": "مهندسی برق و الکترونیک",
    "علوم کامپیوتر": "علوم کامپیوتر",
    "امنیت سایبری": "امنیت سایبری",
    "ریاضیات": "ریاضیات",
    "فیزیک": "فیزیک",
    "آموزش دانشگاهی": "آموزش دانشگاهی"
}


def normalize_text(text):

    text = str(text or "").lower()

    text = re.sub(
        r"https?://\S+",
        " ",
        text
    )

    text = re.sub(
        r"[^a-z0-9+#.\s]",
        " ",
        text
    )

    text = re.sub(
        r"\s+",
        " ",
        text
    )

    return text.strip()


def calculate_category_scores(text):

    normalized = normalize_text(text)

    scores = {}

    for category, keywords in CATEGORIES.items():

        score = 0

        for keyword in keywords:

            keyword = keyword.lower()

            pattern = (
                r"(?<![a-z0-9])"
                + re.escape(keyword)
                + r"(?![a-z0-9])"
            )

            matches = re.findall(
                pattern,
                normalized
            )

            if matches:

                # اصطلاحات چندکلمه‌ای امتیاز بیشتری دارند.
                weight = 3 if " " in keyword else 1

                score += len(matches) * weight

        scores[category] = score

    return scores


def classify_video(video):

    title = video.get("title", "")

    description = video.get(
        "description",
        ""
    )

    persian_title = video.get(
        "persian_title",
        ""
    )

    text = (
        title + " " +
        description + " " +
        persian_title
    )

    scores = calculate_category_scores(text)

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
        "Video classified: %s",
        main_category
    )

    return video


def classify_all(videos):

    for video in videos:

        if video.get(
            "classification_status"
        ) == "completed":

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
