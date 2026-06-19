# API Rate Limiting Guide

## Default Limits
| Plan       | Requests / minute | Burst allowance |
|------------|--------------------|------------------|
| Free       | 60                 | 10               |
| Pro        | 600                | 100              |
| Enterprise | 6000 (negotiable)  | 1000             |

## Identifying a Rate-Limit Error
A `429 Too Many Requests` response includes these headers:
```
X-RateLimit-Limit: 600
X-RateLimit-Remaining: 0
X-RateLimit-Reset: 1718900000   (Unix timestamp)
Retry-After: 42                 (seconds)
```

## Recommended Backoff Strategy
Use exponential backoff with jitter when you receive a 429:
```python
import time, random

def call_with_backoff(fn, max_retries=5):
    for attempt in range(max_retries):
        try:
            return fn()
        except RateLimitError:
            wait = (2 ** attempt) + random.uniform(0, 1)
            time.sleep(wait)
    raise RateLimitError("Max retries exceeded")
```
Respect the `Retry-After` header when present instead of guessing a wait
time.

## Burst vs. Sustained Limits
The burst allowance lets you briefly exceed the per-minute average (e.g.
process a queue backlog) but the rolling 60-second window must still
average out to the plan's sustained limit, or subsequent requests will be
throttled.

## Requesting a Limit Increase
Enterprise customers can request a custom limit by contacting their account
manager with expected peak request volume. Limit increases typically take
1 business day to take effect after approval.
