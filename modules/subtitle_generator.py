import os
import re
import logging
import tempfile

from datetime import timedelta

from modules.translator import translate_text


logger = logging.getLogger(__name__)

VERSION = "6.1"


# =====================================================
# تنظیمات
# =====================================================

SUBTITLE_DIRECTORY = "data/subtitles"

ORIGINAL_SUBTITLE_DIRECTORY = os.path.join(
    SUBTITLE_DIRECTORY,
    "original"
)

PERSIAN_SUBTITLE_DIRECTORY = SUBTITLE_DIRECTORY


# =====================================================
# الگوهای شناسایی
# =====================================================

TIMESTAMP_PATTERN = re.compile(
    r"^"
    r"(?P<start_hours>\d{2,}):"
    r"(?P<start_minutes>[0-5]\d):"
    r"(?P<start_seconds>[0-5]\d),"
    r"(?P<start_milliseconds>\d{3})"
    r"\s+-->\s+"
    r"(?P<end_hours>\d{2,}):"
    r"(?P<end_minutes>[0-5]\d):"
    r"(?P<end_seconds>[0-5]\d),"
    r"(?P<end_milliseconds>\d{3})"
    r"(?:\s+.*)?"
    r"$"
)

SUBTITLE_NUMBER_PATTERN = re.compile(
    r"^\d+$"
)

INTERNAL_PLACEHOLDER_PATTERN = re.compile(
    r"ZXQ(?:KEEP|TERM)",
    re.IGNORECASE
)


# =====================================================
# خواندن فایل SRT
# =====================================================

def read_srt(file_path):

    if not os.path.isfile(file_path):
        raise FileNotFoundError(
            f"Subtitle file not found: {file_path}"
        )

    with open(
        file_path,
        "r",
        encoding="utf-8-sig"
    ) as file:

        return file.read()


# =====================================================
# تبدیل زمان SRT به میلی‌ثانیه
# =====================================================

def timestamp_to_milliseconds(timestamp):

    match = TIMESTAMP_PATTERN.fullmatch(
        timestamp.strip()
    )

    if not match:
        raise ValueError(
            f"Invalid timestamp format: {timestamp}"
        )

    groups = match.groupdict()

    start = (
        int(groups["start_hours"]) * 3600000
        + int(groups["start_minutes"]) * 60000
        + int(groups["start_seconds"]) * 1000
        + int(groups["start_milliseconds"])
    )

    end = (
        int(groups["end_hours"]) * 3600000
        + int(groups["end_minutes"]) * 60000
        + int(groups["end_seconds"]) * 1000
        + int(groups["end_milliseconds"])
    )

    return start, end


# =====================================================
# اعتبارسنجی زمان
# =====================================================

def validate_timestamp(timestamp):

    try:

        start, end = timestamp_to_milliseconds(
            timestamp
        )

        return end > start

    except (ValueError, TypeError):

        return False


# =====================================================
# تجزیه فایل SRT
# =====================================================

def parse_srt(content):

    if not isinstance(content, str):
        raise TypeError(
            "SRT content must be a string"
        )

    content = content.replace(
        "\r\n",
        "\n"
    )

    content = content.replace(
        "\r",
        "\n"
    )

    content = content.lstrip("\ufeff").strip()

    if not content:
        return []

    blocks = re.split(
        r"\n[ \t]*\n+",
        content
    )

    subtitles = []

    invalid_blocks = 0

    for block in blocks:

        lines = [
            line.rstrip()
            for line in block.split("\n")
        ]

        if len(lines) < 3:
            invalid_blocks += 1
            continue

        number = lines[0].strip()

        timestamp = lines[1].strip()

        if not SUBTITLE_NUMBER_PATTERN.fullmatch(
            number
        ):

            invalid_blocks += 1
            continue

        if not validate_timestamp(timestamp):

            invalid_blocks += 1

            logger.warning(
                "Invalid subtitle timestamp: %s",
                timestamp
            )

            continue

        text = "\n".join(
            lines[2:]
        ).strip()

        if not text:

            invalid_blocks += 1
            continue

        subtitles.append({

            "number": number,

            "timestamp": timestamp,

            "text": text

        })

    if invalid_blocks:

        logger.warning(
            "%s invalid subtitle blocks were ignored",
            invalid_blocks
        )

    logger.info(
        "Parsed %s valid subtitle blocks",
        len(subtitles)
    )

    return subtitles


# =====================================================
# ترجمه هر زیرنویس
# =====================================================

def translate_subtitle(subtitle):

    original = subtitle.get(
        "text",
        ""
    )

    original = original.strip()

    if not original:

        subtitle["translated_text"] = ""

        subtitle["translation_status"] = "failed"

        subtitle["translation_error"] = (
            "Original subtitle is empty"
        )

        return subtitle

    try:

        translated = translate_text(
            original
        )

        if not isinstance(translated, str):

            raise TypeError(
                "Translation result must be a string"
            )

        translated = translated.strip()

        if not translated:

            raise ValueError(
                "Empty subtitle translation"
            )

        if INTERNAL_PLACEHOLDER_PATTERN.search(
            translated
        ):

            raise ValueError(
                "Internal placeholder detected"
            )

        subtitle["translated_text"] = translated

        subtitle["translation_status"] = "completed"

        subtitle.pop(
            "translation_error",
            None
        )

    except Exception as error:

        subtitle["translated_text"] = ""

        subtitle["translation_status"] = "failed"

        subtitle["translation_error"] = str(
            error
        )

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

    total = len(subtitles)

    for index, subtitle in enumerate(
        subtitles,
        start=1
    ):

        logger.info(
            "Translating subtitle %s/%s",
            index,
            total
        )

        result = translate_subtitle(
            subtitle.copy()
        )

        translated.append(
            result
        )

    return translated


# =====================================================
# بررسی کامل زیرنویس‌های ترجمه‌شده
# =====================================================

def validate_translated_subtitles(subtitles):

    if not subtitles:
        return False

    for subtitle in subtitles:

        if subtitle.get(
            "translation_status"
        ) != "completed":

            return False

        translated_text = subtitle.get(
            "translated_text",
            ""
        )

        if not isinstance(
            translated_text,
            str
        ):

            return False

        if not translated_text.strip():

            return False

        if INTERNAL_PLACEHOLDER_PATTERN.search(
            translated_text
        ):

            return False

        if not validate_timestamp(
            subtitle.get(
                "timestamp",
                ""
            )
        ):

            return False

    return True


# =====================================================
# ساخت محتوای SRT
# =====================================================

def build_srt(subtitles):

    if not validate_translated_subtitles(
        subtitles
    ):

        raise ValueError(
            "Cannot export incomplete or invalid subtitles"
        )

    output = []

    for subtitle in subtitles:

        number = subtitle["number"]

        timestamp = subtitle["timestamp"]

        text = subtitle["translated_text"]

        output.append(
            f"{number}\n{timestamp}\n{text}"
        )

    return "\n\n".join(
        output
    ) + "\n"


# =====================================================
# ذخیره امن فایل
# =====================================================

def save_srt(content, output_path):

    if not isinstance(content, str):

        raise TypeError(
            "SRT content must be a string"
        )

    if not output_path:

        raise ValueError(
            "Output path cannot be empty"
        )

    directory = os.path.dirname(
        output_path
    )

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

            temp_file.flush()

            os.fsync(
                temp_file.fileno()
            )

            temp_path = temp_file.name

        os.replace(
            temp_path,
            output_path
        )

    except Exception:

        if (
            temp_path
            and os.path.exists(temp_path)
        ):

            os.remove(
                temp_path
            )

        raise


# =====================================================
# تولید نام فایل خروجی
# =====================================================

def make_output_path(input_path):

    base, extension = os.path.splitext(
        input_path
    )

    if extension.lower() != ".srt":

        raise ValueError(
            "Input file must have .srt extension"
        )

    return base + ".fa.srt"


# =====================================================
# جلوگیری از ترجمه مجدد فایل فارسی
# =====================================================

def is_persian_subtitle_file(file_path):

    filename = os.path.basename(
        file_path
    ).lower()

    return filename.endswith(
        ".fa.srt"
    )


# =====================================================
# پردازش فایل زیرنویس
# =====================================================

def process_srt_file(
    input_path,
    output_path=None
):

    if not os.path.isfile(input_path):

        raise FileNotFoundError(
            f"Subtitle file not found: {input_path}"
        )

    if not input_path.lower().endswith(".srt"):

        raise ValueError(
            "Input file must be an SRT file"
        )

    if is_persian_subtitle_file(input_path):

        raise ValueError(
            "Persian subtitle files cannot be translated again"
        )

    if output_path is None:

        output_path = make_output_path(
            input_path
        )

    input_absolute = os.path.abspath(
        input_path
    )

    output_absolute = os.path.abspath(
        output_path
    )

    if input_absolute == output_absolute:

        raise ValueError(
            "Input and output paths must be different"
        )

    logger.info(
        "Processing subtitle file: %s",
        input_path
    )

    # خواندن فایل اصلی

    content = read_srt(
        input_path
    )

    # تجزیه زیرنویس‌ها

    subtitles = parse_srt(
        content
    )

    if not subtitles:

        raise ValueError(
            "No valid subtitles found"
        )

    # ترجمه

    translated = translate_subtitles(
        subtitles
    )

    # بررسی خطاها

    failed = [

        item

        for item in translated

        if item.get(
            "translation_status"
        ) != "completed"

    ]

    if failed:

        raise RuntimeError(
            f"{len(failed)} subtitle segments failed. "
            "Persian subtitle file was not created."
        )

    # اعتبارسنجی نهایی

    if not validate_translated_subtitles(
        translated
    ):

        raise RuntimeError(
            "Translated subtitles validation failed"
        )

    # ساخت فایل فارسی

    result = build_srt(
        translated
    )

    # ذخیره امن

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

        "failed_count": 0,

        "version": VERSION

    }


# =====================================================
# پردازش زیرنویس ویدئو با شناسه
# =====================================================

def process_video_subtitle(
    video_id,
    input_path
):

    if not video_id:

        raise ValueError(
            "Video ID cannot be empty"
        )

    # جلوگیری از استفاده از مسیر غیرمجاز

    safe_video_id = re.sub(
        r"[^a-zA-Z0-9_-]",
        "",
        str(video_id)
    )

    if not safe_video_id:

        raise ValueError(
            "Invalid video ID"
        )

    os.makedirs(
        PERSIAN_SUBTITLE_DIRECTORY,
        exist_ok=True
    )

    output_path = os.path.join(

        PERSIAN_SUBTITLE_DIRECTORY,

        f"{safe_video_id}.fa.srt"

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

        logger.warning(
            "Subtitle directory does not exist: %s",
            directory
        )

        return []

    results = []

    filenames = sorted(
        os.listdir(directory)
    )

    for filename in filenames:

        if not filename.lower().endswith(".srt"):

            continue

        if filename.lower().endswith(".fa.srt"):

            continue

        input_path = os.path.join(
            directory,
            filename
        )

        if not os.path.isfile(input_path):

            continue

        try:

            result = process_srt_file(
                input_path
            )

            results.append(
                result
            )

        except Exception as error:

            logger.error(
                "Subtitle processing failed for %s: %s",
                filename,
                error
            )

            results.append({

                "status": "failed",

                "input": input_path,

                "error": str(error),

                "version": VERSION

            })

    return results


# =====================================================
# پردازش زیرنویس‌های اصلی
# =====================================================

def process_original_subtitles():

    return process_subtitle_directory(
        ORIGINAL_SUBTITLE_DIRECTORY
    )


# =====================================================
# گزارش وضعیت
# =====================================================

def get_subtitle_statistics(results):

    completed = 0

    failed = 0

    for result in results:

        if result.get("status") == "completed":

            completed += 1

        else:

            failed += 1

    return {

        "total": len(results),

        "completed": completed,

        "failed": failed,

        "version": VERSION

    }
