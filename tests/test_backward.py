import unittest

from nexus import BackwardReasoner, KnowledgeBase
from nexus.storage import load_knowledge_base


class BackwardReasonerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.kb = load_knowledge_base()

    def test_proves_multistep_goal_without_forward_engine(self):
        result = BackwardReasoner(self.kb).prove(("researcher_01", "matches_track", "explainable_neuro_symbolic_ai"))
        self.assertEqual(result["evidence"]["rule_id"], "R-003")
        self.assertAlmostEqual(result["fact"]["confidence"], 0.779433, places=6)
        self.assertEqual(result["search"]["mode"], "backward-chaining")

    def test_proves_direct_input_fact(self):
        result = BackwardReasoner(self.kb).prove(("researcher_01", "has_skill", "python"))
        self.assertEqual(result["evidence"]["type"], "input")

    def test_unknown_goal_returns_none(self):
        self.assertIsNone(BackwardReasoner(self.kb).prove(("nobody", "knows", "nobody")))

    def test_recursive_rules_terminate(self):
        kb = KnowledgeBase.from_dict({
            "facts": [{"subject": "alice", "predicate": "parent", "object": "bob", "confidence": 0.9}],
            "rules": [
                {"id": "R1", "conditions": [{"subject": "?x", "predicate": "parent", "object": "?y"}], "conclusion": {"subject": "?x", "predicate": "ancestor", "object": "?y"}},
                {"id": "R2", "conditions": [{"subject": "?x", "predicate": "parent", "object": "?z"}, {"subject": "?z", "predicate": "ancestor", "object": "?y"}], "conclusion": {"subject": "?x", "predicate": "ancestor", "object": "?y"}}
            ]
        })
        result = BackwardReasoner(kb, max_depth=12).prove(("alice", "ancestor", "bob"))
        self.assertEqual(result["evidence"]["rule_id"], "R1")

    def test_depth_and_operation_limits_are_validated(self):
        with self.assertRaises(ValueError):
            BackwardReasoner(self.kb, max_depth=0)
        with self.assertRaises(ValueError):
            BackwardReasoner(self.kb, max_operations=0)

    def test_operation_limit_stops_expensive_proof_search(self):
        kb = KnowledgeBase.from_dict({
            "facts": [{"subject": f"e{i}", "predicate": "item", "object": f"o{i}"} for i in range(20)],
            "rules": [{"id": "R", "conditions": [{"subject": "?x", "predicate": "item", "object": "?y"}, {"subject": "?a", "predicate": "item", "object": "?b"}], "conclusion": {"subject": "?x", "predicate": "pair", "object": "?a"}}]
        })
        with self.assertRaisesRegex(RuntimeError, "operations"):
            BackwardReasoner(kb, max_operations=5).prove(("e1", "pair", "e2"))

    def test_goal_must_be_ground(self):
        with self.assertRaises(ValueError):
            BackwardReasoner(self.kb).prove(("?x", "has_skill", "python"))


if __name__ == "__main__":
    unittest.main()
