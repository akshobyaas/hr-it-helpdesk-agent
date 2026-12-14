# VPN and Remote Access Policy

## When the VPN is required

The GlobalProtect VPN is required to reach any internal system (Jira, Confluence, internal Git, HRMS admin pages, staging environments) from outside the office network. Gmail, Slack and Zoom work without the VPN.

## Setting up the VPN

1. Install GlobalProtect from the Self Service app (macOS) or Company Portal (Windows). Do not download it from the internet.
2. Portal address: vpn.northwind.example
3. Sign in with your SSO credentials and approve the MFA prompt.

## Troubleshooting

- "Gateway not responding": switch networks or tether to your phone; some hotel and café networks block VPN traffic.
- Frequent disconnects: update GlobalProtect to the latest version from Self Service and disable any third-party VPN or ad-blocking apps.
- The VPN session expires every 12 hours and requires a fresh MFA approval; this is expected behaviour.
If the problem continues after these steps, raise an IT ticket with a screenshot of the error and the GlobalProtect logs (Settings → Troubleshooting → Collect Logs).

## Personal devices

Internal systems may only be accessed from company-managed devices. Personal laptops and phones may use only Gmail, Slack and Zoom, through the official apps, with a device passcode enabled.
