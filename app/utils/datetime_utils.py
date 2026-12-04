from datetime import datetime, timedelta, timezone


def utcnow():
    return datetime.now(timezone.utc).replace(tzinfo=None)


def to_utc(value):
    return value.astimezone(timezone.utc).replace(tzinfo=None)


def to_local(value):
    return value.replace(tzinfo=timezone.utc).astimezone().replace(tzinfo=None) if value else None


def format_datetime(value):
    return to_local(value).strftime("%Y-%m-%d %H:%M") if value else "—"


def format_duration(seconds):
    sign = "−" if seconds < 0 else ""
    seconds = int(abs(seconds))
    return f"{sign}{seconds // 3600:02d}:{seconds % 3600 // 60:02d}:{seconds % 60:02d}"


def month_bounds(year, month):
    start = datetime(year, month, 1)
    end = (start.replace(day=28) + timedelta(days=4)).replace(day=1)
    return to_utc(start), to_utc(end)


def overlap_seconds(start, end, lower, upper):
    return max(0, (min(end, upper) - max(start, lower)).total_seconds())
