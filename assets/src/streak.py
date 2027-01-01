"""Render the most recent 365 days of the public GitHub calendar."""
from datetime import date, timedelta, datetime, timezone
from itertools import groupby
import json
import sys
from pathlib import Path


def stats(days):
    # Today is still open, so a streak through yesterday counts.
    runs = [sum(group) for active, group in groupby(days) if active]
    current = 0
    for active in reversed(days if days[-1] else days[:-1]):
        if not active:
            break
        current += 1
    return current, max(runs, default=0), sum(days)


def render(days, end):
    svg = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 900 210" width="900" height="210" fill="#2D2438" text-anchor="middle" font-family="Verdana,sans-serif">',
           '<rect x="8" y="8" width="890" height="200" rx="36"/>',
           '<rect x="2" y="2" width="890" height="200" rx="36" fill="#FFFDF8" stroke="#2D2438" stroke-width="3"/>']
    for x, value, label, color in zip((150, 450, 750), stats(days),
            ("current streak", "longest streak", "active days"),
            ("#FFB59A", "#C3B1FF", "#8FDCB9")):
        svg.append(f'''<g transform="translate({x} 70)">
<ellipse rx="63" ry="47" transform="rotate(-7)" fill="{color}" stroke="#2D2438" stroke-width="3"/>
<text y="16" font-size="48" font-family="Georgia,serif" font-weight="bold">{value}</text>
<text y="80" font-size="22" font-weight="bold">{label}</text></g>''')
    svg.append(f'<text x="450" y="184" font-size="16">365 days on GitHub · through {end:%d %b %Y}</text></svg>')
    return ''.join(svg)


if __name__ == "__main__":
    weeks = json.load(sys.stdin)["data"]["user"]["contributionsCollection"]["contributionCalendar"]["weeks"]
    calendar = {date.fromisoformat(day["date"]): day["contributionCount"] > 0
                for week in weeks for day in week["contributionDays"]}
    end = max(calendar)
    if abs((datetime.now(timezone.utc).date() - end).days) > 1:
        raise ValueError("Stale GitHub calendar")
    days = [calendar[end - timedelta(days=i)] for i in reversed(range(365))]
    Path("dist").mkdir(exist_ok=True)
    Path("dist/streak.svg").write_text(render(days, end))
