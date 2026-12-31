"""Daily orchestrator: pick next quote -> render PNG -> publish -> save state."""

from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

from src.publisher import publish_image
from src.renderer import render_quote_card

ROOT = Path(__file__).resolve().parent.parent
QUOTES_PATH = ROOT / "data" / "quotes.json"
STATE_PATH = ROOT / "data" / "state.json"
OUTPUT_IMAGE_PATH = ROOT / "output" / "latest.png"


def load_quotes(path: Path = QUOTES_PATH) -> List[Dict[str, Any]]:
    return json.loads(path.read_text(encoding="utf-8"))


def load_state(path: Path = STATE_PATH) -> Dict[str, Any]:
    if not path.is_file():
        return {"posted_ids": [], "last_posted_at": None}
    return json.loads(path.read_text(encoding="utf-8"))


def save_state(state: Dict[str, Any], path: Path = STATE_PATH) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(state, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )


def select_next_quote(
    quotes: List[Dict[str, Any]],
    state: Dict[str, Any],
    quote_id: Optional[int] = None,
) -> Dict[str, Any]:
    if not quotes:
        raise ValueError("ملف quotes.json فارغ.")
    if quote_id is not None:
        for item in quotes:
            if item["id"] == quote_id:
                return item
        raise ValueError(f"لم يتم العثور على اقتباس بالرقم {quote_id}.")

    posted = set(state.get("posted_ids", []))
    for item in quotes:
        if item["id"] not in posted:
            return item

    # All quotes posted: cycle cleanly from the beginning
    state["posted_ids"] = []
    return quotes[0]


def build_image_url() -> str:
    explicit = os.environ.get("IMAGE_PUBLIC_URL", "").strip()
    if explicit:
        return explicit
    repo = os.environ.get("GITHUB_REPOSITORY", "").strip()
    branch = os.environ.get("GITHUB_REF_NAME", "main").strip() or "main"
    if repo:
        # Append timestamp query string so Meta fetches the freshly committed PNG
        ts = int(datetime.now(timezone.utc).timestamp())
        return f"https://raw.githubusercontent.com/{repo}/{branch}/output/latest.png?t={ts}"
    raise RuntimeError(
        "يجب تحديد IMAGE_PUBLIC_URL أو تشغيل السكربت داخل GitHub Actions ليتم توليد رابط عام للصورة."
    )


def main() -> int:
    parser = argparse.ArgumentParser(description="Thawab daily Instagram quote bot")
    parser.add_argument("--dry-run", action="store_true", help="Render only; skip publishing and state update")
    parser.add_argument("--render-only", action="store_true", help="Render latest.png without calling Meta API")
    parser.add_argument("--publish-only", action="store_true", help="Publish already-rendered output/latest.png and save state")
    parser.add_argument("--quote-id", type=int, default=None, help="Select a specific quote ID")
    args = parser.parse_args()

    quotes = load_quotes()
    state = load_state()
    quote = select_next_quote(quotes, state, quote_id=args.quote_id)

    if not args.publish_only:
        out_path = render_quote_card(
            text=quote["text"],
            source=quote["source"],
            output_path=OUTPUT_IMAGE_PATH,
        )
        print(f"تم إنشاء الصورة بنجاح: {out_path} (اقتباس رقم {quote['id']})")

    if args.dry_run or args.render_only or os.environ.get("DRY_RUN", "").lower() == "true":
        print("وضع التجربة (dry-run): تم تخطي النشر على إنستغرام.")
        return 0

    ig_user_id = os.environ.get("IG_USER_ID", "").strip()
    access_token = os.environ.get("IG_ACCESS_TOKEN", "").strip()
    if not ig_user_id or not access_token:
        print(
            "خطأ: المتغيرات IG_USER_ID و IG_ACCESS_TOKEN غير مضبوطة في GitHub Secrets.",
            file=sys.stderr,
        )
        return 1

    image_url = build_image_url()
    print(f"جارٍ النشر عبر الرابط: {image_url}")
    result = publish_image(
        ig_user_id=ig_user_id,
        access_token=access_token,
        image_url=image_url,
        caption=quote["caption"],
    )
    print(f"تم النشر على إنستغرام بنجاح! Media ID: {result.get('id')}")

    posted = state.setdefault("posted_ids", [])
    if quote["id"] not in posted:
        posted.append(quote["id"])
    state["last_posted_at"] = datetime.now(timezone.utc).isoformat()
    save_state(state)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
