# Mobile App Sync Issues

## Symptom: Changes Made on Web Don't Appear on Mobile
1. Confirm the mobile app is on version 4.2 or later (Settings > About,
   inside the app) — sync reliability issues prior to 4.2 were resolved in
   that release.
2. Pull down on the main list screen to force a manual sync.
2. Check Settings > Account inside the app to confirm you're signed into
   the same account/organization as the web session.
4. Background sync requires the app to have Background App Refresh
   enabled (iOS: Settings > [App Name] > Background App Refresh; Android:
   Settings > Apps > [App Name] > Battery > Unrestricted).

## Symptom: "Sync Conflict" Banner
This appears when the same record was edited offline on two devices before
either could sync. The app shows both versions and asks which to keep, or
"Merge" for text fields where this is supported. Conflicts are never
auto-resolved silently to avoid silent data loss.

## Symptom: Sync Stuck at a Percentage
- Check available device storage; sync pauses if there's less than
  100MB free.
- Force-quit and reopen the app. This clears a stuck local sync queue
  without affecting your data.
- If stuck for more than 10 minutes after a force-quit, the sync queue
  file may be corrupted — Settings > Advanced > Reset Local Sync Cache
  inside the app clears it and re-downloads from the server (does not
  delete your actual data, only the local cache).

## Offline Mode Limits
Up to 30 days of changes can be queued offline. Beyond that, the local
queue is capped and the oldest unsynced changes are flagged for manual
review rather than silently dropped, visible under Settings > Sync Status.
