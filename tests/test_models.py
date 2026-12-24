import math
import unittest

from nexus.models import KnowledgeBase, ValidationError


class KnowledgeBaseValidationTests(unittest.TestCase):
    def valid_payload(self):
        return {
            "schema_version": 1,
            "name": "test",
            "facts": [{"subject": "a", "predicate": "knows", "object": "b", "confidence": 0.8}],
            "rules": [{
                "id": "R1",
                "conditions": [{"subject": "?x", "predicate": "knows", "object": "b"}],
                "conclusion": {"subject": "?x", "predicate": "can", "object": "reason"}
            }]
        }

    def test_valid_payload(self):
        kb = KnowledgeBase.from_dict(self.valid_payload())
        self.assertEqual(len(kb.facts), 1)
        self.assertEqual(len(kb.rules), 1)

    def test_rejects_bad_confidence(self):
        payload = self.valid_payload()
        payload["facts"][0]["confidence"] = 1.01
        with self.assertRaises(ValidationError):
            KnowledgeBase.from_dict(payload)

    def test_rejects_boolean_and_nonfinite_confidence(self):
        for value in (True, math.nan, math.inf):
            payload = self.valid_payload()
            payload["facts"][0]["confidence"] = value
            with self.subTest(value=value), self.assertRaises(ValidationError):
                KnowledgeBase.from_dict(payload)

    def test_rejects_unbound_variable(self):
        payload = self.valid_payload()
        payload["rules"][0]["conclusion"]["subject"] = "?unknown"
        with self.assertRaisesRegex(ValidationError, "unbound"):
            KnowledgeBase.from_dict(payload)

    def test_rejects_duplicate_rule_ids(self):
        payload = self.valid_payload()
        payload["rules"].append(dict(payload["rules"][0]))
        with self.assertRaisesRegex(ValidationError, "unique"):
            KnowledgeBase.from_dict(payload)

    def test_rejects_unsupported_version(self):
        payload = self.valid_payload()
        payload["schema_version"] = 2
        with self.assertRaisesRegex(ValidationError, "Unsupported"):
            KnowledgeBase.from_dict(payload)

    def test_rejects_empty_conditions(self):
        payload = self.valid_payload()
        payload["rules"][0]["conditions"] = []
        with self.assertRaises(ValidationError):
            KnowledgeBase.from_dict(payload)

    def test_rejects_non_object_root(self):
        with self.assertRaises(ValidationError):
            KnowledgeBase.from_dict([])
        

if __name__ == "__main__":
    unittest.main()
