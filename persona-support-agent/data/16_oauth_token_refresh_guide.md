# OAuth Token Refresh Guide

## Token Types
- **Access token**: short-lived (3600 seconds), used in the `Authorization:
  Bearer` header for API calls.
- **Refresh token**: long-lived (90 days, sliding window — renewed each
  time it's used), used only to obtain new access tokens.

## Refreshing an Access Token
```
POST /oauth/token
Content-Type: application/x-www-form-urlencoded

grant_type=refresh_token
&refresh_token=<YOUR_REFRESH_TOKEN>
&client_id=<YOUR_CLIENT_ID>
&client_secret=<YOUR_CLIENT_SECRET>
```
Successful response:
```json
{
  "access_token": "new_access_token_value",
  "refresh_token": "new_refresh_token_value",
  "expires_in": 3600,
  "token_type": "Bearer"
}
```
Note: a NEW refresh token is issued on every refresh call. Always persist
the latest one — reusing an old, already-rotated refresh token will fail
with `invalid_grant`.

## Common Errors
- **`invalid_grant`**: the refresh token was already used (rotated), is
  expired (>90 days since last use), or was revoked. The user must
  re-authenticate from scratch via the full OAuth authorization flow.
- **`invalid_client`**: client_id/client_secret mismatch — confirm you're
  using credentials from the correct environment (sandbox vs. production
  have separate credentials).

## Revoking Tokens
Tokens can be revoked programmatically via `POST /oauth/revoke` with the
token to revoke, or manually by the user under Settings > Connected Apps >
Revoke Access. Revoking immediately invalidates both the access and
refresh token in that pair.

## Best Practice: Concurrent Refresh Requests
Because each refresh call rotates the refresh token, two concurrent
requests using the same refresh token will race — only one will succeed.
Implement a mutex/lock around your token-refresh logic per client to avoid
spurious `invalid_grant` errors under concurrent load.
