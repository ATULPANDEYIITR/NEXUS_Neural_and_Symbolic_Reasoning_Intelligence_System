import unittest

from nexus import analyze_knowledge_base
from nexus.models import KnowledgeBase
from nexus.storage import load_knowledge_base


class KnowledgeBaseAnalyzerTests(unittest.TestCase):
    def test_default_rules_are_reachable(self):
        report = analyze_knowledge_base(load_knowledge_base())
        self.assertEqual(report["summary"]["unreachable_rules"], 0)
        self.assertEqual(report["unreachable_rules"], [])
        self.assertIn("matches_track", report["reachable_predicates"])

    def test_unreachable_rule_reports_missing_predicates(self):
        kb = KnowledgeBase.from_dict({
            "facts": [{"subject": "a", "predicate": "known", "object": "b"}],
            "rules": [{"id": "R-missing", "conditions": [{"subject": "?x", "predicate": "missing", "object": "?y"}], "conclusion": {"subject": "?x", "predicate": "derived", "object": "?y"}}]
        })
        report = analyze_knowledge_base(kb)
        self.assertEqual(report["unreachable_rules"], ["R-missing"])
        self.assertEqual(report["unreachable_rule_requirements"]["R-missing"], ["missing"])

    def test_detects_recursive_predicate_component(self):
        kb = KnowledgeBase.from_dict({
            "facts": [{"subject": "a", "predicate": "p", "object": "b"}],
            "rules": [
                {"id": "R1", "conditions": [{"subject": "?x", "predicate": "p", "object": "?y"}], "conclusion": {"subject": "?x", "predicate": "q", "object": "?y"}},
                {"id": "R2", "conditions": [{"subject": "?x", "predicate": "q", "object": "?y"}], "conclusion": {"subject": "?x", "predicate": "p", "object": "?y"}}
            ]
        })
        report = analyze_knowledge_base(kb)
        self.assertIn(["p", "q"], report["recursive_components"])


if __name__ == "__main__":
    unittest.main()
