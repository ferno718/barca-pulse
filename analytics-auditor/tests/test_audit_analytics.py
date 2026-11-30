import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from audit_analytics import audit, object_keys, inspect_gtm

class AuditorTests(unittest.TestCase):
    def test_nested_payload_keys(self):
        top, nested = object_keys('currency: "EUR", items: [{ item_name: "shirt", quantity: 1 }]')
        self.assertIn("currency", top)
        self.assertIn("items", top)
        self.assertIn("item_name", nested)
        self.assertNotIn("item_name", top)

    def test_event_plan_parameter_review(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "index.html").write_text("GTM-ABC123")
            (root / "app.js").write_text(
                'trackEvent("purchase", { transaction_id: "DEMO-1", items: [{ item_name: "shirt" }] }); '
                'trackEvent("extra_event", {});'
            )
            plan = root / "plan.csv"
            plan.write_text(
                "event_name,key_parameters\npurchase,transaction_id;item_name;value\n",
                encoding="utf-8",
            )
            messages = [message for _, message in audit(root, plan)["findings"]]
            self.assertTrue(any("nested objects/arrays" in message for message in messages))
            self.assertTrue(any("missing planned parameter" in message for message in messages))
            self.assertTrue(any("absent from the event plan" in message for message in messages))


    def test_explicit_items_array_parameter_paths(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "shop.js").write_text(
                'trackEvent("purchase", { currency: "EUR", value: 10, items: [{ item_name: "shirt", price: 10, quantity: 1 }] });'
            )
            plan = root / "plan.csv"
            plan.write_text(
                "event_name,key_parameters\\npurchase,currency;value;items[].item_name;items[].price;items[].quantity\\n",
                encoding="utf-8",
            )
            messages = [message for _, message in audit(root, plan)["findings"]]
            self.assertFalse(any("missing planned parameter" in message for message in messages))
            self.assertFalse(any("nested objects/arrays" in message for message in messages))

    def test_gtm_export_inventory(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "container.json"
            path.write_text(json.dumps({
                "containerVersion": {
                    "tag": [{
                        "name": "GA4 purchase",
                        "type": "gaawe",
                        "firingTriggerId": ["1"],
                        "parameter": [{"key": "eventName", "value": "purchase"}],
                    }],
                    "trigger": [{"triggerId": "1"}],
                    "variable": [],
                }
            }))
            result = inspect_gtm(path)
            self.assertEqual(len(result["tags"]), 1)
            self.assertEqual(result["event_tags"][0][0], "purchase")

if __name__ == "__main__":
    unittest.main()
