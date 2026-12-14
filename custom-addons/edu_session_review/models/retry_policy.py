from datetime import datetime, timedelta
from email.utils import parsedate_to_datetime
import math
import pytz

VN = pytz.timezone('Asia/Ho_Chi_Minh')


def _details(error):
    value = error.get('details') if isinstance(error, dict) else []
    return value if isinstance(value, list) else []


def retry_seconds(headers, error, now):
    """Read delay metadata only, never persist the provider response."""
    value = (headers or {}).get('Retry-After')
    delay = 0
    if value:
        try:
            delay = float(value)
        except (ValueError, TypeError):
            try:
                date = parsedate_to_datetime(value)
                delay = (date.astimezone(pytz.UTC).replace(tzinfo=None) - now).total_seconds()
            except (ValueError, TypeError, OverflowError, AttributeError):
                pass
    for detail in _details(error):
        if isinstance(detail, dict) and str(detail.get('@type', '')).endswith('RetryInfo'):
            try:
                delay = max(delay, float(str(detail.get('retryDelay', '')).removesuffix('s')))
            except (ValueError, TypeError):
                pass
    return max(0, min(604800, int(delay))) if math.isfinite(delay) else 0


def daily_quota(error):
    for detail in _details(error):
        violations = detail.get('violations') if isinstance(detail, dict) else []
        for item in violations if isinstance(violations, list) else []:
            if not isinstance(item, dict):
                continue
            text = ' '.join(str(item.get(k, '')) for k in ('quotaId', 'quotaMetric')).lower()
            if any(token in text for token in ('perday', 'per_day', 'per day')):
                return True
    return False


def next_window(now, start=.5, end=5.5, after_today=False):
    local = pytz.UTC.localize(now).astimezone(VN)
    hour = local.hour + local.minute / 60 + local.second / 3600
    inside = start <= hour < end if start < end else hour >= start or hour < end
    key = local.date() - timedelta(days=1 if start > end and hour < end else 0)
    if inside and not after_today:
        return now, key, True
    date = local.date()
    if after_today:
        date = max(date, key + timedelta(days=1))
    if VN.localize(datetime.combine(date, datetime.min.time()) + timedelta(hours=start)).astimezone(pytz.UTC).replace(tzinfo=None) <= now:
        date += timedelta(days=1)
    midnight = datetime.combine(date, datetime.min.time())
    due = VN.localize(midnight + timedelta(hours=start)).astimezone(pytz.UTC).replace(tzinfo=None)
    return due, key, False
