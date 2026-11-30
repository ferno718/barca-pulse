# GA4 / GTM checklist

- Confirm GTM installation is consistent across pages and environments.
- Check whether direct gtag and GTM both load; verify no duplicate events.
- Check dataLayer initialization and event payload shape.
- Use lowercase snake_case event names.
- Compare actual parameter names and nesting with the event plan.
- For ecommerce: inspect currency, value, transaction_id, items[], item_id, item_name, price, quantity.
- Verify cart state accumulates intended items and purchase is deduplicated.
- Separate interaction intent from confirmed outcomes: ticket search vs booking, signup click vs confirmed subscription, purchase simulation vs completed order.
- For SPAs, verify route-change page_view behaviour.
- Inspect Consent Mode and CMP signals without claiming legal compliance.
- Test in GTM Preview, GA4 DebugView, and Network panel on staging.
