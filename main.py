import json
import os
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone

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

DATABASE = "data/videos.json"

def load_database():
    os.makedirs("data", exist_ok=True)

    if os.path.exists(DATABASE):
        with open(DATABASE, "r", encoding="utf-8") as file:
            return json.load(file)

    return {}

def save_database(data):
    with open(DATABASE, "w", encoding="utf-8") as file:
        json.dump(data, file, ensure_ascii=False, indent=2)

def fetch_channel(channel):
    channel_id = channel["id"]

    url = (
        "https://www.youtube.com/feeds/videos.xml"
        f"?channel_id={channel_id}"
    )

    request = urllib.request.Request(
        url,
        headers={"User-Agent": "SouthEducationAI/1.0"}
    )

    with urllib.request.urlopen(request, timeout=30) as response:
        content = response.read()

    root = ET.fromstring(content)

    namespace = {
        "atom": "http://www.w3.org/2005/Atom",
        "yt": "http://www.youtube.com/xml/schemas/2015"
    }

    videos = []

    for entry in root.findall("atom:entry", namespace):

        video_id = entry.findtext("yt:videoId", "", namespace)

        video = {
            "id": video_id,
            "title": entry.findtext(
                "atom:title", "", namespace
            ),
            "url": f"https://www.youtube.com/watch?v={video_id}",
            "published": entry.findtext(
                "atom:published", "", namespace
            ),
            "channel": channel["name"],
            "status": "discovered",
            "discovered_at": datetime.now(
                timezone.utc
            ).isoformat()
        }

        if video_id:
            videos.append(video)

    return videos

def main():
    database = load_database()

    for key, channel in CHANNELS.items():

        print(f"\nChecking {channel['name']}...")

        try:
            videos = fetch_channel(channel)

            new_count = 0

            for video in videos:

                video_key = f"{key}_{video['id']}"

                if video_key not in database:
                    database[video_key] = video
                    new_count += 1

            print(f"New videos: {new_count}")

        except Exception as error:
            print(f"Error: {error}")

    save_database(database)

    print("\nSouth Education AI finished.")
    print(f"Total registered videos: {len(database)}")

if __name__ == "__main__":
    main()
