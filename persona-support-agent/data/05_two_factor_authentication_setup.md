# Two-Factor Authentication (2FA) Setup Guide

## Supported Methods
- Authenticator app (TOTP) — Google Authenticator, Authy, 1Password, etc.
- SMS code (available on Pro and Enterprise plans only)
- Hardware security key (WebAuthn/FIDO2) — Enterprise plan only

## Enabling TOTP 2FA
1. Go to Settings > Security > Two-Factor Authentication.
2. Click "Enable" under Authenticator App.
3. Scan the displayed QR code with your authenticator app, or enter the
   32-character setup key manually.
4. Enter the 6-digit code currently shown in your app to confirm setup.
5. Save the 10 generated backup codes somewhere safe — each can be used
   once if you lose access to your authenticator app.

## Losing Access to Your 2FA Device
- Use one of your 10 backup codes at the login screen's "Use backup code"
  link.
- If you have no backup codes remaining, identity verification through a
  human agent is required to disable 2FA on your account. This process
  requires a government-issued ID match and typically takes 1-2 business
  days for security reasons — it cannot be expedited through self-service.

## Disabling 2FA
Go to Settings > Security > Two-Factor Authentication > Disable. You will
be asked to re-enter your password and your current 2FA code as
confirmation.

## Enterprise: Enforcing 2FA Organization-Wide
Admins on Enterprise plans can require 2FA for all members under Settings >
Organization > Security Policies > "Require 2FA for all members." Members
without 2FA configured are given a 7-day grace period before being locked
out of further actions until they enable it.
