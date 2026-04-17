"""
Follower/unfollower tracker.

Instagram's API does not expose full follower lists for privacy reasons.
This module works with two data sources:

1. Instagram Data Export (recommended)
   Download your data from Instagram Settings → Your activity → Download your information
   Extract the ZIP and point to the JSON files:
     - connections/followers_and_following/followers_1.json
     - connections/followers_and_following/following.json

2. Manual JSON snapshot (alternative)
   Provide a JSON file with {"username": "...", "timestamp": "..."} entries
   that you save periodically to track changes over time.
"""

from __future__ import annotations

import json
import os
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any


@dataclass
class UserInfo:
    username: str
    full_name: str = ""
    timestamp: str = ""
    profile_url: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {
            "username": self.username,
            "full_name": self.full_name,
            "timestamp": self.timestamp,
            "profile_url": self.profile_url,
        }


@dataclass
class FollowerReport:
    unfollowers: list[UserInfo]        # You follow them, they don't follow back
    new_followers: list[UserInfo]      # They follow you, you don't follow back
    mutual: list[UserInfo]             # Mutual follow
    followers_count: int
    following_count: int
    unfollower_count: int
    new_follower_count: int
    mutual_count: int

    def to_dict(self) -> dict[str, Any]:
        return {
            "summary": {
                "followers": self.followers_count,
                "following": self.following_count,
                "mutual": self.mutual_count,
                "unfollowers": self.unfollower_count,
                "not_following_back": self.new_follower_count,
            },
            "unfollowers": [u.to_dict() for u in self.unfollowers],
            "not_following_you_back": [u.to_dict() for u in self.new_followers],
            "mutual_follows": [u.to_dict() for u in self.mutual[:20]],
        }


class FollowerTracker:
    def __init__(self, snapshot_dir: str = "data"):
        self.snapshot_dir = Path(snapshot_dir)
        self.snapshot_dir.mkdir(parents=True, exist_ok=True)

    def load_from_instagram_export(
        self, followers_path: str, following_path: str
    ) -> FollowerReport:
        """
        Parse followers and following from Instagram data export JSON files.
        Saves a local snapshot for historical comparison.
        """
        followers = _parse_instagram_export(followers_path)
        following = _parse_instagram_export(following_path)

        self._save_snapshot("followers", followers)
        self._save_snapshot("following", following)

        return self._build_report(followers, following)

    def load_from_snapshots(self) -> FollowerReport:
        """Load the most recent saved snapshots and build a report."""
        followers = self._load_snapshot("followers")
        following = self._load_snapshot("following")
        if followers is None or following is None:
            raise FileNotFoundError(
                "No snapshots found. Run load_from_instagram_export() first."
            )
        return self._build_report(followers, following)

    def compare_snapshots(self, days_ago: int = 7) -> dict[str, Any]:
        """Compare current snapshot against an older one to detect changes."""
        current_followers = self._load_snapshot("followers")
        old_followers = self._load_snapshot("followers", days_ago=days_ago)

        if current_followers is None:
            raise FileNotFoundError("No current snapshot found.")
        if old_followers is None:
            return {"error": f"No snapshot found from {days_ago} days ago."}

        current_usernames = {u.username for u in current_followers}
        old_usernames = {u.username for u in old_followers}

        lost = old_usernames - current_usernames
        gained = current_usernames - old_usernames

        return {
            "period_days": days_ago,
            "followers_gained": sorted(gained),
            "followers_lost": sorted(lost),
            "net_change": len(gained) - len(lost),
        }

    def _build_report(
        self, followers: list[UserInfo], following: list[UserInfo]
    ) -> FollowerReport:
        follower_names = {u.username for u in followers}
        following_names = {u.username for u in following}

        unfollowers = [u for u in following if u.username not in follower_names]
        new_followers = [u for u in followers if u.username not in following_names]
        mutual = [u for u in followers if u.username in following_names]

        return FollowerReport(
            unfollowers=sorted(unfollowers, key=lambda u: u.username),
            new_followers=sorted(new_followers, key=lambda u: u.username),
            mutual=sorted(mutual, key=lambda u: u.username),
            followers_count=len(followers),
            following_count=len(following),
            unfollower_count=len(unfollowers),
            new_follower_count=len(new_followers),
            mutual_count=len(mutual),
        )

    def _save_snapshot(self, kind: str, users: list[UserInfo]) -> None:
        date_str = datetime.now().strftime("%Y-%m-%d")
        path = self.snapshot_dir / f"{kind}_{date_str}.json"
        with open(path, "w", encoding="utf-8") as f:
            json.dump([u.to_dict() for u in users], f, ensure_ascii=False, indent=2)

    def _load_snapshot(self, kind: str, days_ago: int = 0) -> list[UserInfo] | None:
        from datetime import timedelta
        target_date = (datetime.now() - timedelta(days=days_ago)).strftime("%Y-%m-%d")
        path = self.snapshot_dir / f"{kind}_{target_date}.json"

        if path.exists():
            with open(path, encoding="utf-8") as f:
                data = json.load(f)
            return [UserInfo(**item) for item in data]

        # Fallback: find the most recent snapshot if no date-specific file
        if days_ago == 0:
            candidates = sorted(self.snapshot_dir.glob(f"{kind}_*.json"), reverse=True)
            if candidates:
                with open(candidates[0], encoding="utf-8") as f:
                    data = json.load(f)
                return [UserInfo(**item) for item in data]

        return None


def _parse_instagram_export(path: str) -> list[UserInfo]:
    """
    Parse Instagram export JSON.
    Supports both the nested format used by Instagram exports
    and a flat list of {"username": ..., "timestamp": ...} dicts.
    """
    with open(path, encoding="utf-8") as f:
        raw = json.load(f)

    users: list[UserInfo] = []

    # Instagram export format (followers_1.json / following.json)
    # Structure: list of {"string_list_data": [{"value": username, "timestamp": 123}]}
    # or dict with "relationships_following" key
    if isinstance(raw, dict):
        # Unwrap if it's a dict with a single list key
        for key in raw:
            if isinstance(raw[key], list):
                raw = raw[key]
                break

    if isinstance(raw, list):
        for entry in raw:
            if isinstance(entry, dict):
                # Instagram export nested format
                if "string_list_data" in entry:
                    for item in entry["string_list_data"]:
                        username = item.get("value", "")
                        ts = item.get("timestamp", "")
                        href = item.get("href", "")
                        if username:
                            users.append(UserInfo(
                                username=username,
                                timestamp=_ts_to_str(ts),
                                profile_url=href,
                            ))
                # Flat format: {"username": ..., "timestamp": ..., "full_name": ...}
                elif "username" in entry:
                    users.append(UserInfo(
                        username=entry["username"],
                        full_name=entry.get("full_name", ""),
                        timestamp=entry.get("timestamp", ""),
                        profile_url=entry.get("profile_url", ""),
                    ))

    return users


def _ts_to_str(ts: int | str) -> str:
    if not ts:
        return ""
    try:
        return datetime.fromtimestamp(int(ts)).strftime("%Y-%m-%d %H:%M")
    except (ValueError, OSError):
        return str(ts)
