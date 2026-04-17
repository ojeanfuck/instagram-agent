"""Analyzes Instagram engagement metrics and extracts insights."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from .instagram_client import InstagramClient


@dataclass
class PostMetrics:
    media_id: str
    caption: str
    media_type: str
    timestamp: str
    likes: int
    comments: int
    permalink: str
    impressions: int = 0
    reach: int = 0
    saved: int = 0
    shares: int = 0
    video_views: int = 0

    @property
    def engagement_rate(self) -> float:
        """Engagement rate relative to reach (0-100)."""
        if self.reach == 0:
            return 0.0
        interactions = self.likes + self.comments + self.saved + self.shares
        return round((interactions / self.reach) * 100, 2)

    @property
    def total_interactions(self) -> int:
        return self.likes + self.comments + self.saved + self.shares

    def to_dict(self) -> dict[str, Any]:
        return {
            "media_id": self.media_id,
            "caption_preview": self.caption[:120] + "..." if len(self.caption) > 120 else self.caption,
            "media_type": self.media_type,
            "timestamp": self.timestamp,
            "permalink": self.permalink,
            "likes": self.likes,
            "comments": self.comments,
            "saved": self.saved,
            "shares": self.shares,
            "video_views": self.video_views,
            "impressions": self.impressions,
            "reach": self.reach,
            "total_interactions": self.total_interactions,
            "engagement_rate": self.engagement_rate,
        }


@dataclass
class AccountSummary:
    username: str
    followers: int
    following: int
    media_count: int
    avg_engagement_rate: float
    avg_likes: float
    avg_comments: float
    avg_saves: float
    best_media_type: str
    best_posting_hour: int | None
    top_posts: list[PostMetrics] = field(default_factory=list)
    account_insights: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "username": self.username,
            "followers": self.followers,
            "following": self.following,
            "media_count": self.media_count,
            "avg_engagement_rate": self.avg_engagement_rate,
            "avg_likes": self.avg_likes,
            "avg_comments": self.avg_comments,
            "avg_saves": self.avg_saves,
            "best_media_type": self.best_media_type,
            "best_posting_hour": self.best_posting_hour,
            "top_posts": [p.to_dict() for p in self.top_posts[:5]],
        }


class EngagementAnalyzer:
    def __init__(self, client: InstagramClient):
        self.client = client

    def analyze(self, post_limit: int = 25) -> AccountSummary:
        """Fetch posts + insights and return a full account summary."""
        account = self.client.get_account()
        media_list = self.client.get_media(limit=post_limit)

        posts: list[PostMetrics] = []
        for item in media_list:
            insights = self.client.get_media_insights(item["id"])
            post = PostMetrics(
                media_id=item["id"],
                caption=item.get("caption", ""),
                media_type=item.get("media_type", "UNKNOWN"),
                timestamp=item.get("timestamp", ""),
                likes=item.get("like_count", 0),
                comments=item.get("comments_count", 0),
                permalink=item.get("permalink", ""),
                impressions=insights.get("impressions", 0),
                reach=insights.get("reach", 0),
                saved=insights.get("saved", 0),
                shares=insights.get("shares", 0),
                video_views=insights.get("video_views", 0),
            )
            posts.append(post)

        return self._build_summary(account, posts)

    def _build_summary(self, account: dict, posts: list[PostMetrics]) -> AccountSummary:
        if not posts:
            return AccountSummary(
                username=account.get("username", ""),
                followers=account.get("followers_count", 0),
                following=account.get("follows_count", 0),
                media_count=account.get("media_count", 0),
                avg_engagement_rate=0,
                avg_likes=0,
                avg_comments=0,
                avg_saves=0,
                best_media_type="N/A",
                best_posting_hour=None,
            )

        sorted_posts = sorted(posts, key=lambda p: p.engagement_rate, reverse=True)

        avg_engagement = round(sum(p.engagement_rate for p in posts) / len(posts), 2)
        avg_likes = round(sum(p.likes for p in posts) / len(posts), 1)
        avg_comments = round(sum(p.comments for p in posts) / len(posts), 1)
        avg_saves = round(sum(p.saved for p in posts) / len(posts), 1)

        best_type = _best_media_type(posts)
        best_hour = _best_posting_hour(posts)

        return AccountSummary(
            username=account.get("username", ""),
            followers=account.get("followers_count", 0),
            following=account.get("follows_count", 0),
            media_count=account.get("media_count", 0),
            avg_engagement_rate=avg_engagement,
            avg_likes=avg_likes,
            avg_comments=avg_comments,
            avg_saves=avg_saves,
            best_media_type=best_type,
            best_posting_hour=best_hour,
            top_posts=sorted_posts[:10],
        )


def _best_media_type(posts: list[PostMetrics]) -> str:
    from collections import defaultdict
    type_engagement: dict[str, list[float]] = defaultdict(list)
    for p in posts:
        type_engagement[p.media_type].append(p.engagement_rate)
    if not type_engagement:
        return "N/A"
    return max(type_engagement, key=lambda t: sum(type_engagement[t]) / len(type_engagement[t]))


def _best_posting_hour(posts: list[PostMetrics]) -> int | None:
    from collections import defaultdict
    hour_engagement: dict[int, list[float]] = defaultdict(list)
    for p in posts:
        try:
            hour = int(p.timestamp[11:13])
            hour_engagement[hour].append(p.engagement_rate)
        except (IndexError, ValueError):
            continue
    if not hour_engagement:
        return None
    return max(hour_engagement, key=lambda h: sum(hour_engagement[h]) / len(hour_engagement[h]))
