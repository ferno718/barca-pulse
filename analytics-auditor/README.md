# Analytics Auditor

Repository-first, read-only GA4/GTM audit skill for coding agents.

## Run
```bash
python3 scripts/audit_analytics.py --root ../barca-pulse --event-plan ../barca-pulse/analytics_event_plan.csv --out analytics-audit-report.md
```

Optional GTM export:
```bash
python3 scripts/audit_analytics.py --root ../site --event-plan event-plan.csv --gtm-export container-export.json
```

No API keys or network access are required. The scanner is static and heuristic. Validate live behaviour with GTM Preview, GA4 DebugView, and browser DevTools in a staging environment.

## Demo
Barca Pulse is used as a sample implementation. It is an independent educational project, not affiliated with or endorsed by FC Barcelona. Its ticket, newsletter, cart, and purchase flows are simulated; do not describe them as real business conversions.
