"""Render a rolling chart from the public GitHub event feed."""

import json
import os
from collections import Counter
from datetime import UTC, date, datetime, timedelta
from pathlib import Path
from urllib.request import Request, urlopen

ACCOUNT = "DUAN-MEiSHOU"
PROFILE_REPOSITORY = f"{ACCOUNT}/{ACCOUNT}".casefold()
EVENT_TYPES = {
    "PushEvent",
    "PullRequestEvent",
    "PullRequestReviewEvent",
    "IssuesEvent",
    "ReleaseEvent",
}
DAYS = 28
OUTPUT = Path(__file__).resolve().parents[1] / "assets" / "activity.svg"


def fetch_daily_totals() -> Counter[date]:
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": f"{ACCOUNT}-profile-activity",
        "X-GitHub-Api-Version": "2022-11-28",
    }
    if token := os.getenv("PROFILE_GITHUB_TOKEN"):
        headers["Authorization"] = f"Bearer {token}"

    totals: Counter[date] = Counter()
    seen: set[str] = set()
    for page in range(1, 4):
        url = f"https://api.github.com/users/{ACCOUNT}/events/public?per_page=100&page={page}"
        with urlopen(Request(url, headers=headers), timeout=20) as response:
            events = json.load(response)
        if not isinstance(events, list):
            raise ValueError("GitHub public events response was not a list")

        for event in events:
            if (
                event["public"] is not True
                or event["type"] not in EVENT_TYPES
                or event["repo"]["name"].casefold() == PROFILE_REPOSITORY
                or event["id"] in seen
            ):
                continue
            seen.add(event["id"])
            day = datetime.fromisoformat(event["created_at"]).astimezone(UTC).date()
            totals[day] += 1
        if len(events) < 100:
            break
    return totals


def render_svg(totals: Counter[date], today: date) -> str:
    start = today - timedelta(days=DAYS - 1)
    days = [start + timedelta(days=offset) for offset in range(DAYS)]
    counts = [totals[day] for day in days]
    peak = max(max(counts), 1)
    total = sum(counts)
    event_label = "event" if total == 1 else "events"
    bars = []
    for index, (day, count) in enumerate(zip(days, counts, strict=True)):
        height = 5 + round(38 * count / peak)
        color = "#6ef3dd" if count else "#2a3d50"
        bars.append(
            f'  <rect x="{24 + index * 20}" y="{100 - height}" width="14" '
            f'height="{height}" rx="3" fill="{color}"><title>{day}: {count}</title></rect>'
        )

    return "\n".join([
        '<svg xmlns="http://www.w3.org/2000/svg" width="840" height="198" viewBox="0 0 602 142" role="img" aria-labelledby="title">',
        f'  <title id="title">{total} tracked public GitHub {event_label} from {start} to {today} (UTC)</title>',
        '  <rect x="0.5" y="0.5" width="601" height="141" rx="12" fill="#0d1723" stroke="#34485b"/>',
        '  <g font-family="system-ui, sans-serif">',
        f'    <text x="24" y="38" font-size="23" font-weight="600" fill="#e6f0f7">{total} public {event_label}</text>',
        '    <text x="578" y="37" font-size="17" text-anchor="end" fill="#a1b8cb">28 days · UTC</text>',
        f'    <text x="24" y="126" font-size="17" fill="#a1b8cb">{start:%d %b}</text>',
        f'    <text x="578" y="126" font-size="17" text-anchor="end" fill="#a1b8cb">{today:%d %b}</text>',
        '  </g>',
        *bars,
        '</svg>',
        '',
    ])


if __name__ == "__main__":
    totals = fetch_daily_totals()
    OUTPUT.write_text(render_svg(totals, datetime.now(UTC).date()), encoding="utf-8", newline="\n")
