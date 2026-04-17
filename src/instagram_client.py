"""Instagram Graph API client."""

import os
import requests
from typing import Any

BASE_URL = "https://graph.instagram.com/v21.0"


class InstagramAPIError(Exception):
    pass


class InstagramClient:
    def __init__(self):
        self.access_token = os.getenv("INSTAGRAM_ACCESS_TOKEN")
        self.user_id = os.getenv("INSTAGRAM_USER_ID")
        if not self.access_token or not self.user_id:
            raise InstagramAPIError(
                "INSTAGRAM_ACCESS_TOKEN and INSTAGRAM_USER_ID must be set in .env"
            )

    def _get(self, path: str, params: dict | None = None) -> dict:
        url = f"{BASE_URL}{path}"
        params = params or {}
        params["access_token"] = self.access_token
        response = requests.get(url, params=params, timeout=30)
        data = response.json()
        if "error" in data:
            raise InstagramAPIError(data["error"].get("message", "Unknown API error"))
        return data

    def get_account(self) -> dict[str, Any]:
        """Return basic account info."""
        return self._get(
            f"/{self.user_id}",
            {"fields": "id,username,name,biography,followers_count,follows_count,media_count,profile_picture_url,website"},
        )

    def get_media(self, limit: int = 25) -> list[dict]:
        """Return recent posts with engagement metrics."""
        data = self._get(
            f"/{self.user_id}/media",
            {
                "fields": "id,caption,media_type,timestamp,like_count,comments_count,thumbnail_url,media_url,permalink",
                "limit": limit,
            },
        )
        return data.get("data", [])

    def get_media_insights(self, media_id: str) -> dict[str, Any]:
        """Return insights for a specific post."""
        metrics = "engagement,impressions,reach,saved,video_views,shares"
        try:
            data = self._get(
                f"/{media_id}/insights",
                {"metric": metrics},
            )
            result = {}
            for item in data.get("data", []):
                result[item["name"]] = item["values"][0]["value"] if item.get("values") else item.get("value", 0)
            return result
        except InstagramAPIError:
            return {}

    def get_account_insights(self, period: str = "day", days: int = 30) -> list[dict]:
        """Return account-level insights over the last N days."""
        metrics = "follower_count,impressions,reach,profile_views,website_clicks"
        data = self._get(
            f"/{self.user_id}/insights",
            {
                "metric": metrics,
                "period": period,
                "since": _days_ago(days),
                "until": _days_ago(0),
            },
        )
        return data.get("data", [])

    def get_audience_insights(self) -> dict[str, Any]:
        """Return audience demographics."""
        metrics = "audience_city,audience_country,audience_gender_age,audience_locale"
        try:
            data = self._get(
                f"/{self.user_id}/insights",
                {"metric": metrics, "period": "lifetime"},
            )
            result = {}
            for item in data.get("data", []):
                result[item["name"]] = item.get("values", [{}])[0].get("value", {})
            return result
        except InstagramAPIError:
            return {}

    def get_followers_list(self) -> list[dict]:
        """
        Return followers list.
        NOTE: Instagram Graph API does not expose full follower lists.
        Use the exported data approach via load_instagram_export() instead.
        """
        raise InstagramAPIError(
            "Instagram API does not allow fetching follower lists directly. "
            "Use the follower tracker with exported data from Instagram settings."
        )


def _days_ago(n: int) -> int:
    import time
    return int(time.time()) - n * 86400
