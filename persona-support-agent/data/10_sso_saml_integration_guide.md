# SSO / SAML Integration Guide (Enterprise)

## Supported Identity Providers
Okta, Azure AD / Entra ID, Google Workspace, OneLogin, and any
SAML 2.0-compliant IdP.

## Setup Steps
1. Go to Dashboard > Organization > Single Sign-On > Configure SAML.
2. Copy our Service Provider (SP) metadata: Entity ID and ACS URL.
3. In your IdP admin console, create a new SAML application using our SP
   metadata.
4. Map at minimum these attributes: `email`, `first_name`, `last_name`.
   Optionally map `department` and `role` for automatic group assignment.
5. Download your IdP's metadata XML (or note its Entity ID, SSO URL, and
   X.509 signing certificate) and upload it back into our SAML
   configuration page.
6. Click "Test Connection" — this performs a real SAML handshake without
   affecting any live users.
7. Once the test succeeds, toggle "Enforce SSO for all members."

## Common Errors
- **"Invalid SAML Response - signature mismatch"**: the X.509 certificate
  uploaded does not match the one your IdP is currently signing with.
  IdP certificates often rotate yearly — re-upload the current cert.
- **"User not provisioned"**: SSO authenticated successfully, but
  Just-In-Time provisioning is disabled and no matching account exists.
  Enable JIT provisioning under SAML settings, or pre-create the user.
- **Clock skew errors**: SAML assertions are time-bound; ensure both the
  IdP and our servers' clocks are NTP-synchronized (we allow up to 5
  minutes of drift).

## Enforcing SSO
Once enforced, members can no longer log in with a password — all logins
must go through the IdP. Organization admins retain an emergency
password-based "break-glass" account, documented separately for Enterprise
customers during onboarding.
