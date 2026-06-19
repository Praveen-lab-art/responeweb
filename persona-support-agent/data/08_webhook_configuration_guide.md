# Webhook Configuration Guide

## Creating a Webhook
1. Go to Dashboard > Developer > Webhooks > Add Endpoint.
2. Enter your HTTPS endpoint URL (HTTP-only URLs are rejected for security).
3. Select the events to subscribe to (e.g. `payment.succeeded`,
   `subscription.cancelled`, `user.created`).
4. Save — you'll receive a signing secret beginning with `whsec_`.

## Verifying Webhook Signatures
Every webhook request includes an `X-Signature` header, an HMAC-SHA256
hash of the raw request body using your signing secret.
```python
import hmac, hashlib

def verify_signature(payload_bytes, signature_header, secret):
    expected = hmac.new(secret.encode(), payload_bytes, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, signature_header)
```
Always compare using a constant-time comparison function to avoid timing
attacks, and always verify against the raw, unparsed request body — not a
re-serialized version of the JSON.

## Retry Behavior
If your endpoint does not return a `2xx` status within 10 seconds, we
retry delivery with exponential backoff: 1 min, 5 min, 30 min, 2 hr, 6 hr,
then once every 12 hours for up to 3 days, after which the event is marked
as permanently failed.

## Common Issues
- **No events arriving**: confirm the endpoint URL responds to a manual
  `POST` with a 2xx and that no firewall/WAF rule is blocking our IP
  ranges (listed in Dashboard > Developer > Webhooks > IP Allowlist).
- **Duplicate events**: webhook delivery is "at-least-once," not
  "exactly-once." Use the `event.id` field to deduplicate on your side.
- **Out-of-order events**: events are not guaranteed to arrive in the order
  they occurred; use the `created_at` timestamp in the payload, not arrival
  order, to sequence state changes.
