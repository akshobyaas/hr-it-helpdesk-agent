# Password and Multi-Factor Authentication Policy

## Password requirements

Passwords for your Northwind account (Okta SSO) must:
- be at least 14 characters long;
- not reuse any of your last 10 passwords;
- not contain your name, employee ID or the word "Northwind".

Passphrases of four or more random words are encouraged. Passwords expire every 180 days; Okta reminds you 14 days before expiry.

## Account lockout

After 5 failed sign-in attempts the account is locked for 30 minutes. To unlock it sooner, use self-service reset at sso.northwind.example/reset, which needs your enrolled MFA factor.

## Resetting a forgotten password

1. Go to sso.northwind.example/reset.
2. Enter your work email and approve the Okta Verify push or enter the code.
3. Choose a new password that meets the requirements above.

If you have lost access to your MFA device, raise a high-priority IT ticket. IT will verify your identity on a video call with your photo ID before resetting MFA. IT will never ask for your password over chat, email or phone.

## Multi-factor authentication

MFA is mandatory for all accounts. The approved factors are Okta Verify (push) and FIDO2 security keys. SMS codes are not allowed.
Engineering, Finance and IT staff with production or payroll access must use a FIDO2 hardware key; IT issues one YubiKey on request.

## Password managers and sharing

Use the company-provided 1Password Business account for work credentials. Sharing passwords over Slack, email or documents is prohibited; use 1Password shared vaults instead.
