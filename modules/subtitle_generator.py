import os
import re
import logging
import tempfile

from modules.translator import translate_text

logger = logging.getLogger(__name__)

VERSION = "6.0"


# =====================================================
# تنظیمات
# =====================================================

SUBTITLE_DIRECTORY = "data/subtitles"

TIMESTAMP_PATTERN = re.compile(
    r"^\d{2}:\d{2}:\d{2},\d{3}\s+-->\s+"
    r"\d{2}:\d{2}:\d{2},\d{3}"
)


# =====================================================
# خواندن فایل
# =====================================================

def read_srt(file_path):

    with open(
        file_path,
        "r",
        encoding="utf-8-sig"
    ) as file:

        return file.read()


# =====================================================
# تجزیه فایل SRT
# =====================================================

def parse_srt(content):

    content = content.replace("\r\n", "\n")
    content = content.replace("\r", "\n")

    blocks = re.split(
        r"\n\s*\n",
        content.strip()
    )

    subtitles = []

    for block in blocks:

        lines = block.split("\n")

        if len(lines) < 3:
            continue

        number = lines[0].strip()
        timestamp = lines[1].strip()

        if not number.isdigit():
            continue

        if not TIMESTAMP_PATTERN.match(timestamp):
            continue

        text = "\n".join(lines[2:]).strip()

        if not text:
            continue

        subtitles.append({
            "number": number,
            "timestamp": timestamp,
            "text": text
        })

    return subtitles


# =====================================================
# اعتبارسنجی زمان
# =====================================================

def validate_timestamp(timestamp):

    if not TIMESTAMP_PATTERN.match(timestamp):
        return False

    return True


# =====================================================
# ترجمه هر زیرنویس
# =====================================================

def translate_subtitle(subtitle):

    original = subtitle["text"]

    try:

        translated = translate_text(original)

        if not translated.strip():
            raise ValueError(
                "Empty subtitle translation"
            )

        if re.search(
            r"ZXQ(?:KEEP|TERM)",
            translated,
            flags=re.IGNORECASE
        ):

            raise ValueError(
                "Internal placeholder detected"
            )

        subtitle["translated_text"] = translated
        subtitle["translation_status"] = "completed"

    except Exception as error:

        subtitle["translated_text"] = ""
        subtitle["translation_status"] = "failed"
        subtitle["translation_error"] = str(error)

        logger.error(
            "Subtitle translation failed: %s",
            error
        )

    return subtitle


# =====================================================
# ترجمه مجموعه زیرنویس‌ها
# =====================================================

def translate_subtitles(subtitles):

    translated = []

    for index, subtitle in enumerate(
        subtitles,
        start=1
    ):

        logger.info(
            "Translating subtitle %s/%s",
            index,
            len(subtitles)
        )

        result = translate_subtitle(subtitle)

        translated.append(result)

    return translated


# =====================================================
# ساخت محتوای SRT
# =====================================================

def build_srt(subtitles):

    output = []

    for subtitle in subtitles:

        if subtitle.get("translation_status") != "completed":
            raise ValueError(
                "Cannot export incomplete subtitles"
            )

        number = subtitle["number"]
        timestamp = subtitle["timestamp"]
        text = subtitle["translated_text"]

        if not validate_timestamp(timestamp):
            raise ValueError(
                "Invalid timestamp detected"
            )

        output.append(
            f"{number}\n{timestamp}\n{text}"
        )

    return "\n\n".join(output) + "\n"


# =====================================================
# ذخیره امن فایل
# =====================================================

def save_srt(content, output_path):

    directory = os.path.dirname(output_path)

    if directory:
        os.makedirs(
            directory,
            exist_ok=True
        )

    temp_path = None

    try:

        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8-sig",
            newline="\n",
            dir=directory or ".",
            delete=False
        ) as temp_file:

            temp_file.write(content)
            temp_path = temp_file.name

        os.replace(
            temp_path,
            output_path
        )

    except Exception:

        if temp_path and os.path.exists(temp_path):
            os.remove(temp_path)

        raise


# =====================================================
# تولید نام فایل خروجی
# =====================================================

def make_output_path(input_path):

    base, _ = os.path.splitext(input_path)

    return base + ".fa.srt"


# =====================================================
# پردازش فایل زیرنویس
# =====================================================

def process_srt_file(input_path, output_path=None):

    if not os.path.exists(input_path):
        raise FileNotFoundError(
            f"Subtitle file not found: {input_path}"
        )

    if output_path is None:
        output_path = make_output_path(input_path)

    logger.info(
        "Processing subtitle file: %s",
        input_path
    )

    content = read_srt(input_path)

    subtitles = parse_srt(content)

    if not subtitles:
        raise ValueError(
            "No valid subtitles found"
        )

    translated = translate_subtitles(subtitles)

    failed = [
        item
        for item in translated
        if item.get("translation_status") != "completed"
    ]

    if failed:
        raise RuntimeError(
            f"{len(failed)} subtitle segments failed"
        )

    result = build_srt(translated)

    save_srt(
        result,
        output_path
    )

    logger.info(
        "Persian subtitle created: %s",
        output_path
    )

    return {
        "status": "completed",
        "input": input_path,
        "output": output_path,
        "subtitle_count": len(translated),
        "version": VERSION
    }


# =====================================================
# پردازش زیرنویس ویدئو با شناسه
# =====================================================

def process_video_subtitle(video_id, input_path):

    os.makedirs(
        SUBTITLE_DIRECTORY,
        exist_ok=True
    )

    output_path = os.path.join(
        SUBTITLE_DIRECTORY,
        f"{video_id}.fa.srt"
    )

    return process_srt_file(
        input_path,
        output_path
    )


# =====================================================
# پردازش گروهی فایل‌ها
# =====================================================

def process_subtitle_directory(directory):

    if not os.path.isdir(directory):
        return []

    results = []

    for filename in os.listdir(directory):

        if not filename.lower().endswith(".srt"):
            continue

        if filename.lower().endswith(".fa.srt"):
            continue

        input_path = os.path.join(
            directory,
            filename
        )

        try:

            result = process_srt_file(
                input_path
            )

            results.append(result)

        except Exception as error:

            logger.error(
                "Subtitle processing failed for %s: %s",
                filename,
                error
            )

            results.append({
                "status": "failed",
                "input": input_path,
                "error": str(error)
            })

    return results
