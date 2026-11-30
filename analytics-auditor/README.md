# Analytics Auditor — Free edition

A free, dependency-free, read-only GA4/GTM auditing skill for website repositories and exported Google Tag Manager containers.

## Capabilities
- Scan HTML, JavaScript, TypeScript, common frontend templates, and analytics documentation.
- Detect GTM IDs, GA4 measurement IDs, dataLayer/gtag usage, consent signals, and SPA routing indicators.
- Compare event-plan names and parameter keys against statically detected payloads.
- Distinguish top-level parameters from nested ecommerce item parameters.
- Inspect GTM JSON exports for tag, trigger, variable, tag-type, and GA4 event-name inventories.
- Generate a prioritized Markdown report with evidence and limitations.

## Run against Barca Pulse

    python3 analytics-auditor/scripts/audit_analytics.py --root . --event-plan analytics_event_plan.csv --out analytics-audit-report.md

## Run against another website

    python3 analytics-auditor/scripts/audit_analytics.py --root /path/to/site --event-plan /path/to/event-plan.csv --gtm-export /path/to/container-export.json --out audit.md

Event plan CSV columns: event_name, key_parameters (semicolon-separated), and optional descriptive columns. JSON plans may be a list of event objects or an object containing an events list.

## Tests

    python3 -m unittest discover -s analytics-auditor/tests -v

No API keys, paid accounts, or network access are required for static checks. Validate live behaviour separately with GTM Preview, GA4 DebugView, and browser DevTools on staging.

## Demo disclosure
Barca Pulse is an independent educational project, not affiliated with or endorsed by FC Barcelona. Its ticket, newsletter, cart, and purchase flows are simulations; do not describe them as real business conversions.

## Limitations
This is heuristic static analysis, not a full JavaScript parser or live analytics test. GTM export formats and custom templates vary. A detected dataLayer event does not prove GA4 receipt, and a GTM ID does not prove publication or correct firing. No privacy-law compliance determination is made.
