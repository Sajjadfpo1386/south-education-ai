```python
import os
import json
import time
import logging
import urllib.request
import urllib.parse
import xml.etree.ElementTree as ET

from datetime import datetime, timezone

# =====================================================
# SOUTH EDUCATION AI
# Version 1.0
# =====================================================

PROJECT_NAME = "South Education AI"
VERSION = "1.0"

BASE_DIR = "data"
DATABASE_FILE = os.path.join(BASE_DIR, "videos.json")
LOG_FILE = os.path.join(BASE_DIR, "system.log")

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

def load_database():

    if not os.path.exists(DATABASE_FILE):
        return {
            "project": PROJECT_NAME,
            "version": VERSION,
            "videos": {},
            "channels": {},
            "last_update": None
        }

    try:
        with open(
            DATABASE_FILE,
            "r",
            encoding="utf-8"
        ) as file:

            data = json.load(file)

        if not isinstance(data, dict):
            raise ValueError("Invalid database format")

        data.setdefault("videos", {})
        data.setdefault("channels", {})

        return data

    except (json.JSONDecodeError, ValueError):

        logging.exception("Database could not be read")

        raise RuntimeError(
            "Database is damaged. Backup required."
        )


def save_database(database):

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
# YOUTUBE RSS
# =====================================================

def fetch_channel(channel):

    channel_id = channel["id"]

    url = (
        "https://www.youtube.com/feeds/videos.xml"
        "?channel_id="
        + urllib.parse.quote(channel_id)
    )

    request = urllib.request.Request(
        url,
        headers={
            "User-Agent": "SouthEducationAI/1.0"
        }
    )

    with urllib.request.urlopen(
        request,
        timeout=40
    ) as response:

        content = response.read()

    root = ET.fromstring(content)

    videos = []

    entries
