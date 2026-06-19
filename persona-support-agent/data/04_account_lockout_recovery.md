# Account Lockout Recovery

## Why Accounts Get Locked
Your account is automatically locked after 5 consecutive failed login
attempts within a 15-minute window. This is a security measure to prevent
brute-force password guessing.

## Self-Service Unlock
1. Wait 30 minutes — locks expire automatically after this cooldown period.
2. Alternatively, go to the login page and click "Unlock my account," which
   sends a one-time unlock link to your registered email address.
3. The unlock link expires after 20 minutes for security reasons.

## If You Don't Receive the Unlock Email
- Check spam/junk folders; the sender address is `security@ourplatform.com`.
- Confirm the email address on file is still correct — if it isn't, you'll
  need identity verification through a human agent to update it, since we
  cannot send recovery emails to an unverified new address.
- Corporate email filters sometimes block automated security emails;
  whitelisting `ourplatform.com` resolves this in most cases.

## Repeated Lockouts
If your account locks again immediately after unlocking, this usually means
a saved password in a browser extension, mobile app, or script is
repeatedly retrying an old, incorrect password. Update the saved credential
in all devices and integrations before attempting to log in again.

## Suspicious Lockout Activity
If you did not attempt to log in yourself, this may indicate someone else
is trying to access your account. Reset your password immediately after
unlocking (see Password Reset Guide) and enable Two-Factor Authentication.
