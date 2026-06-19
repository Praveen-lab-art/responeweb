# API Authentication Troubleshooting Guide

## Overview
All API requests to our platform must include a valid Bearer token in the
`Authorization` header. This guide covers the most common authentication
failures and how to resolve them.

## Required Header Format
```
Authorization: Bearer <YOUR_API_KEY>
Content-Type: application/json
```

## Common Error Codes

### 401 Unauthorized
This means the API key is missing, malformed, or has expired.
- Confirm the key is being sent in the `Authorization` header, not as a
  query parameter.
- API keys expire 90 days after creation by default. Check the "Created"
  date in Dashboard > API Keys.
- Regenerate a new key from Dashboard > API Keys > Generate New Key. Note
  that regenerating immediately invalidates the old key.

### 403 Forbidden
The key is valid but lacks permission for the requested resource.
- Verify the key's scope (read-only keys cannot call write endpoints such as
  `POST /v1/transactions`).
- Organization-level keys cannot access another organization's resources
  even with the correct scope.

### 429 Too Many Requests
See the API Rate Limiting Guide for details on quota resets and backoff.

## Rotating API Keys Without Downtime
1. Generate a new key (Dashboard > API Keys > Generate New Key).
2. Deploy the new key to your application alongside the old one.
3. Confirm traffic is flowing successfully on the new key via Dashboard >
   API Logs.
4. Revoke the old key only after confirming step 3.

## Token Lifetime for OAuth Clients
OAuth 2.0 access tokens issued via `/oauth/token` expire after 3600 seconds
(1 hour). Use the accompanying `refresh_token` to obtain a new access token
without requiring the user to re-authenticate. See the OAuth Token Refresh
Guide for the full request/response example.
