"""Instagram Graph API v21.0 publisher for single-image feed posts."""

from __future__ import annotations

import time
from typing import Dict, Any

import requests

GRAPH_BASE = "https://graph.facebook.com/v21.0"


class InstagramPublishError(RuntimeError):
    """Raised when Meta Graph API rejects container creation or publishing."""


def _wait_for_container(
    container_id: str,
    access_token: str,
    timeout_seconds: int = 60,
    poll_interval: int = 3,
) -> None:
    deadline = time.time() + timeout_seconds
    url = f"{GRAPH_BASE}/{container_id}"
    while time.time() < deadline:
        resp = requests.get(
            url,
            params={"fields": "status_code", "access_token": access_token},
            timeout=20,
        )
        data: Dict[str, Any] = resp.json()
        if not resp.ok:
            raise InstagramPublishError(f"فشل فحص حالة الوسائط: {data}")
        status = data.get("status_code")
        if status == "FINISHED":
            return
        if status in {"ERROR", "EXPIRED"}:
            raise InstagramPublishError(f"فشل تجهيز الصورة لدى إنستغرام: {data}")
        time.sleep(poll_interval)
    raise InstagramPublishError("انتهت مهلة انتظار تجهيز الصورة لدى إنستغرام.")


def publish_image(
    ig_user_id: str,
    access_token: str,
    image_url: str,
    caption: str,
) -> Dict[str, Any]:
    """Create a media container, wait until ready, and publish to Instagram."""
    create_resp = requests.post(
        f"{GRAPH_BASE}/{ig_user_id}/media",
        data={
            "image_url": image_url,
            "caption": caption,
            "access_token": access_token,
        },
        timeout=30,
    )
    create_data: Dict[str, Any] = create_resp.json()
    if not create_resp.ok or "id" not in create_data:
        raise InstagramPublishError(
            f"فشل إنشاء منشور إنستغرام: {create_data}"
        )

    container_id = create_data["id"]
    _wait_for_container(container_id, access_token)

    publish_resp = requests.post(
        f"{GRAPH_BASE}/{ig_user_id}/media_publish",
        data={
            "creation_id": container_id,
            "access_token": access_token,
        },
        timeout=30,
    )
    publish_data: Dict[str, Any] = publish_resp.json()
    if not publish_resp.ok or "id" not in publish_data:
        raise InstagramPublishError(
            f"فشل نشر الصورة على إنستغرام: {publish_data}"
        )

    return publish_data
