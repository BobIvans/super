from __future__ import annotations
import unittest
from super_capabilities.intelligence import (
    ConfidenceAction, Intent, IntelligenceError, QuestionKind, NodeKind,
    TypedAnswer, TypedQuestion, benchmark_local_routing, build_decision,
    build_retrieval_dag, classify_intent, confidence_gate, translation_cache_key,
    validate_answers,
)

class IntelligenceTests(unittest.TestCase):
    def test_translation_intent(self):
        self.assertEqual(classify_intent("Translate repository docs into Russian"),Intent.REPO_TRANSLATION)
    def test_pr_summary_intent(self):
        self.assertEqual(classify_intent("Summarize PR #12 in Russian"),Intent.PR_SUMMARY)
    def test_security_precedes_code(self):
        self.assertEqual(classify_intent("Implement security review and check secrets"),Intent.SECURITY_REVIEW)
    def test_undeclared_choice_rejected(self):
        q=TypedQuestion("intent",QuestionKind.CHOICE,"Choose",options=("code","music"))
        a=TypedAnswer("intent",QuestionKind.CHOICE,"admin",.99,"test","fixture")
        with self.assertRaises(IntelligenceError): validate_answers([q],{"intent":a})
    def test_score_range(self):
        q=TypedQuestion("risk",QuestionKind.SCORE,"Rate risk",score_levels=("low","medium","high"))
        a=TypedAnswer("risk",QuestionKind.SCORE,3,.99,"test","fixture")
        with self.assertRaises(IntelligenceError): validate_answers([q],{"risk":a})
    def test_noul_probability(self):
        q=TypedQuestion("safe",QuestionKind.NOUL,"Is safe?")
        a=TypedAnswer("safe",QuestionKind.NOUL,.92,.92,"laya","fixture")
        self.assertEqual(validate_answers([q],{"safe":a})["safe"].value,.92)
        bad=TypedAnswer("safe",QuestionKind.NOUL,1.2,.9,"laya","fixture")
        with self.assertRaises(IntelligenceError): validate_answers([q],{"safe":bad})
    def test_confidence_escalates(self):
        self.assertEqual(confidence_gate(.84),ConfidenceAction.HUMAN_REVIEW)
        self.assertEqual(confidence_gate(.95),ConfidenceAction.AUTO_ROUTE_PROPOSAL)
    def test_translation_dag_order_and_cache(self):
        nodes=build_retrieval_dag(Intent.REPO_TRANSLATION)
        pos={x.node_id:i for i,x in enumerate(nodes)}
        for x in nodes:
            for dep in x.depends_on: self.assertLess(pos[dep],pos[x.node_id])
        kinds={x.kind for x in nodes}
        self.assertIn(NodeKind.TRANSLATION_CACHE,kinds)
        self.assertIn(NodeKind.TRANSLATE_CHANGED_DOCS,kinds)
        self.assertFalse(any(x.network_required for x in nodes))
    def test_google_is_optional_async_research_only(self):
        local=build_retrieval_dag(Intent.RESEARCH)
        remote=build_retrieval_dag(Intent.RESEARCH,enable_google_search=True)
        self.assertFalse(any(x.network_required for x in local))
        self.assertTrue(any(x.kind is NodeKind.GOOGLE_SEARCH_GROUNDING and x.network_required for x in remote))
    def test_decision_is_non_authorizing(self):
        d=build_decision("Implement a new capability")
        self.assertEqual(d.intent,Intent.CODE_CHANGE)
        self.assertEqual(d.execution_authority,"NONE")
        self.assertFalse(d.workspace_writes_allowed)
        self.assertFalse(d.shell_allowed)
        self.assertTrue(d.requires_human_approval)
    def test_cache_identity_includes_glossary_and_model(self):
        a=dict(source_language="en",target_language="ru",glossary_version="g1",model_version="m1")
        key=translation_cache_key("Scheduler",**a)
        self.assertEqual(key,translation_cache_key("Scheduler",**a))
        self.assertNotEqual(key,translation_cache_key("Scheduler",**{**a,"glossary_version":"g2"}))
        self.assertNotEqual(key,translation_cache_key("Scheduler",**{**a,"model_version":"m2"}))
    def test_local_benchmark_reports_percentiles(self):
        r=benchmark_local_routing("Translate repo to Russian",20)
        self.assertGreaterEqual(r["p95_ms"],r["p50_ms"])
    def test_language_fails_closed(self):
        with self.assertRaises(IntelligenceError): build_decision("Translate docs",ui_language="de")

if __name__=="__main__": unittest.main()
