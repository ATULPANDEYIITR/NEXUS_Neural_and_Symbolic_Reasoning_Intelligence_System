import unittest

from nexus import KnowledgeBase, ReasoningEngine
from nexus.storage import load_knowledge_base


class ReasoningEngineTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.kb = load_knowledge_base()

    def test_three_step_forward_chaining(self):
        results = ReasoningEngine(self.kb).query(predicate="matches_track")
        self.assertEqual(len(results), 1)
        self.assertAlmostEqual(results[0].fact.confidence, 0.7794332, places=7)
        self.assertEqual(results[0].proof.rule_id, "R-003")

    def test_partial_query(self):
        results = ReasoningEngine(self.kb).query(subject="researcher_01", predicate="has_skill")
        self.assertEqual({item.fact.object for item in results}, {"python", "knowledge_graphs"})

    def test_explanation_preserves_proof_chain(self):
        tree = ReasoningEngine(self.kb).explain(("researcher_01", "matches_track", "explainable_neuro_symbolic_ai"))
        self.assertEqual(tree["evidence"]["rule_id"], "R-003")
        self.assertEqual(tree["evidence"]["premises"][0]["evidence"]["rule_id"], "R-002")

    def test_input_fact_is_explainable(self):
        tree = ReasoningEngine(self.kb).explain(("researcher_01", "has_skill", "python"))
        self.assertEqual(tree["evidence"]["type"], "input")
        self.assertEqual(tree["evidence"]["source"], "synthetic_profile")

    def test_missing_fact_has_no_explanation(self):
        self.assertIsNone(ReasoningEngine(self.kb).explain(("nobody", "knows", "nobody")))

    def test_statistics(self):
        stats = ReasoningEngine(self.kb).statistics()
        self.assertEqual((stats["input_facts"], stats["rules"], stats["derived_facts"], stats["unique_facts"]), (4, 3, 3, 7))

    def test_duplicate_fact_keeps_highest_score(self):
        kb = KnowledgeBase.from_dict({"facts": [
            {"subject": "a", "predicate": "p", "object": "b", "confidence": 0.4},
            {"subject": "a", "predicate": "p", "object": "b", "confidence": 0.8}
        ], "rules": []})
        self.assertEqual(ReasoningEngine(kb).query()[0].fact.confidence, 0.8)

    def test_cycles_do_not_inflate_confidence(self):
        kb = KnowledgeBase.from_dict({
            "facts": [{"subject": "a", "predicate": "p", "object": "b", "confidence": 0.7}],
            "rules": [
                {"id": "R1", "conditions": [{"subject": "?x", "predicate": "p", "object": "b"}], "conclusion": {"subject": "?x", "predicate": "q", "object": "b"}, "weight": 0.9},
                {"id": "R2", "conditions": [{"subject": "?x", "predicate": "q", "object": "b"}], "conclusion": {"subject": "?x", "predicate": "p", "object": "b"}, "weight": 0.9}
            ]
        })
        scores = {item.fact.predicate: item.fact.confidence for item in ReasoningEngine(kb).query()}
        self.assertAlmostEqual(scores["p"], 0.7)
        self.assertAlmostEqual(scores["q"], 0.63)

    def test_round_limit_is_validated(self):
        with self.assertRaises(ValueError):
            ReasoningEngine(self.kb, max_rounds=0)

    def test_non_convergent_round_limit_is_reported(self):
        kb = KnowledgeBase.from_dict({
            "facts": [
                {"subject": "a", "predicate": "p", "object": "1"},
                {"subject": "a", "predicate": "q", "object": "2"}
            ],
            "rules": [
                {"id": "R1", "conditions": [{"subject": "?x", "predicate": "p", "object": "1"}], "conclusion": {"subject": "?x", "predicate": "r", "object": "3"}},
                {"id": "R2", "conditions": [{"subject": "?x", "predicate": "r", "object": "3"}], "conclusion": {"subject": "?x", "predicate": "q", "object": "2"}}
            ]
        })
        with self.assertRaisesRegex(RuntimeError, "fixed point"):
            ReasoningEngine(kb, max_rounds=1).run()

    def test_query_filters_minimum_confidence(self):
        results = ReasoningEngine(self.kb).query(min_confidence=0.95)
        self.assertTrue(all(item.fact.confidence >= 0.95 for item in results))

    def test_query_rejects_invalid_confidence(self):
        for value in (True, float("nan"), -0.1, 1.1):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    ReasoningEngine(self.kb).query(min_confidence=value)

    def test_indexed_join_reduces_candidate_scans(self):
        facts = [
            {"subject": f"entity_{index}", "predicate": "related_to",
             "object": f"object_{index}", "confidence": 0.8}
            for index in range(400)
        ]
        kb = KnowledgeBase.from_dict({
            "facts": facts,
            "rules": [{
                "id": "R-indexed",
                "conditions": [
                    {"subject": "?entity", "predicate": "related_to", "object": "?left"},
                    {"subject": "?entity", "predicate": "related_to", "object": "?right"},
                ],
                "conclusion": {"subject": "?entity", "predicate": "has_pair", "object": "?left"},
            }],
        })
        engine = ReasoningEngine(kb)
        self.assertEqual(len(engine.query(predicate="has_pair")), 400)
        self.assertLess(engine.statistics()["match_operations"], 10_000)

    def test_unbounded_cartesian_join_hits_operation_ceiling(self):
        facts = [
            {"subject": f"entity_{index}", "predicate": "related_to",
             "object": f"object_{index}", "confidence": 0.8}
            for index in range(400)
        ]
        kb = KnowledgeBase.from_dict({
            "facts": facts,
            "rules": [{
                "id": "R-cartesian",
                "conditions": [
                    {"subject": "?left_subject", "predicate": "?left_predicate", "object": "?left_object"},
                    {"subject": "?right_subject", "predicate": "?right_predicate", "object": "?right_object"},
                ],
                "conclusion": {"subject": "?left_subject", "predicate": "paired_with", "object": "?right_subject"},
            }],
        })
        with self.assertRaisesRegex(RuntimeError, "safety limit|rule matches"):
            ReasoningEngine(kb).run()



if __name__ == "__main__":
    unittest.main()
