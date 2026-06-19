# SLA and Uptime Policy (Enterprise)

## Uptime Commitment
We guarantee 99.9% monthly uptime for the core API and web application on
Enterprise plans, measured as:
```
Uptime % = (Total Minutes − Downtime Minutes) / Total Minutes × 100
```
Scheduled maintenance announced at least 72 hours in advance is excluded
from downtime calculations.

## Service Credits
| Monthly Uptime | Service Credit |
|-----------------|-----------------|
| 99.0% – 99.9%   | 10% of monthly fee |
| 95.0% – 99.0%   | 25% of monthly fee |
| Below 95.0%     | 50% of monthly fee |

Service credits must be requested within 30 days of the end of the
affected billing period via Settings > Legal > SLA Credit Request, and are
applied to a future invoice — they are not issued as cash refunds.

## Incident Severity Levels
- **Sev 1 (Critical)**: Full outage of core functionality. Target initial
  response: 15 minutes, 24/7.
- **Sev 2 (Major)**: Significant feature degradation, workaround exists.
  Target initial response: 1 business hour.
- **Sev 3 (Minor)**: Limited impact, cosmetic, or single-user issue.
  Target initial response: 1 business day.

## Status Page and Incident Communication
Live incident status is published at status.ourplatform.com. Enterprise
customers can subscribe to SMS/email/Slack alerts tied to specific
components (API, Web App, Webhooks, etc.) under that same status page.

## Reporting an Outage
If a customer reports what appears to be a widespread outage, check the
status page first. If the status page does not yet reflect the reported
issue, escalate immediately to the on-call Site Reliability Engineer
rather than troubleshooting it as an individual account issue.
