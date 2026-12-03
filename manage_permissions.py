import argparse
import json
import os
import tempfile

from config import VIDEO_DATABASE
from modules.license_checker import approve_license, block_license


def load_videos():
    with open(VIDEO_DATABASE, "r", encoding="utf-8") as handle:
        data = json.load(handle)
    if not isinstance(data, list):
        raise ValueError("Video database must be a JSON list.")
    return data


def save_videos(videos):
    directory = os.path.dirname(VIDEO_DATABASE) or "."
    os.makedirs(directory, exist_ok=True)
    temp_path = None
    try:
        with tempfile.NamedTemporaryFile(
            "w", encoding="utf-8", dir=directory, suffix=".tmp", delete=False
        ) as handle:
            json.dump(videos, handle, ensure_ascii=False, indent=2)
            handle.flush()
            os.fsync(handle.fileno())
            temp_path = handle.name
        os.replace(temp_path, VIDEO_DATABASE)
    except Exception:
        if temp_path and os.path.exists(temp_path):
            os.remove(temp_path)
        raise


def parse_permission(value):
    return {"yes": True, "no": False, "unknown": None}[value]


def main():
    parser = argparse.ArgumentParser(
        description="Manually approve or block a video after license review."
    )
    subparsers = parser.add_subparsers(dest="action", required=True)

    subparsers.add_parser("list", help="List records awaiting human review.")

    approve = subparsers.add_parser("approve", help="Manually approve a reviewed video.")
    approve.add_argument("video_id")
    approve.add_argument("--license-name", required=True)
    approve.add_argument("--source-url", required=True)
    approve.add_argument("--commercial-use", choices=("yes", "no", "unknown"), default="unknown")
    approve.add_argument("--redistribution", choices=("yes", "no", "unknown"), default="unknown")
    approve.add_argument("--note", default="")
    approve.add_argument("--confirm", action="store_true", required=True)

    block = subparsers.add_parser("block", help="Manually block a video.")
    block.add_argument("video_id")
    block.add_argument("--note", required=True)
    block.add_argument("--source-url", default=None)
    block.add_argument("--confirm", action="store_true", required=True)

    args = parser.parse_args()
    videos = load_videos()

    if args.action == "list":
        for video in videos:
            if video.get("permission_status", "needs_review") == "needs_review":
                print(f'{video.get("id")} | {video.get("source_name")} | {video.get("title")}')
        return

    selected = next((v for v in videos if v.get("id") == args.video_id), None)
    if selected is None:
        raise SystemExit(f"Video ID not found: {args.video_id}")

    if args.action == "approve":
        approve_license(
            selected,
            license_name=args.license_name,
            source_url=args.source_url,
            commercial_use_allowed=parse_permission(args.commercial_use),
            redistribution_allowed=parse_permission(args.redistribution),
            note=args.note or "Manually approved after license review."
        )
    elif args.action == "block":
        block_license(selected, note=args.note, source_url=args.source_url)
        old_content = selected.pop("educational_content", None)
        if old_content:
            selected.setdefault("unapproved_educational_content", old_content)
        selected["content_created_at"] = None
        selected["content_type_generated"] = None
        selected["content_creation_status"] = "blocked_by_user"

    save_videos(videos)
    print(f'Manual decision saved: {args.video_id} -> {selected["permission_status"]}')


if __name__ == "__main__":
    main()
