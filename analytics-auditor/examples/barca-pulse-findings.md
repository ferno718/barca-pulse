# Barca Pulse demonstration findings

Scope inspected: six HTML pages, shared `script.js`, `analytics_event_plan.csv`, and README on the default branch.

## Confirmed source evidence
- All six HTML pages include GTM container ID `GTM-MQF2RGP6` in the page head and a noscript iframe.
- Shared `script.js` initializes `window.dataLayer` and pushes events through `trackEvent()`.
- Eight documented event names are present in the plan; CTA tracking is also implemented.
- Shop events include `view_item`, `add_to_cart`, and a simulated `purchase`.

## Findings
1. **P1 — Event-plan mismatch:** The plan lists `item_name` as a top-level purchase parameter, while code sends product details inside `items[]`. Align the plan with the GA4 ecommerce payload.
2. **P1 — Cart replacement:** `window.demoCart = [cartItem]` replaces the prior cart item. Multiple add-to-cart actions cannot build a multi-item cart.
3. **P1 — Newsletter semantics:** The form prevents submission, emits `newsletter_signup`, displays a toast, and resets. No subscription backend is shown; rename the event to a demo interaction or integrate a real subscription confirmation.
4. **P1 — Ticket search semantics:** The ticket form is a local simulation. It measures search intent, not ticket availability or booking.
5. **P2 — Event plan coverage:** `cta_click` is emitted but absent from the event plan. Add it and document its parameters.
6. **P2 — Ecommerce item schema:** Items use `item_name`, `price`, and `quantity`, but no stable `item_id`. Add stable IDs if the demo aims to model GA4 ecommerce recommendations.
7. **Validation gap:** The repository contains a GTM ID but no container export. Source alone cannot verify triggers, tags, GA4 destinations, publication status, or incoming GA4 events.

## Limitations
This is a source review, not a live GTM/GA4 validation. The project README explicitly describes the shop, ticket, and newsletter actions as demonstrations.
