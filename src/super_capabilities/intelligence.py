"""Offline-first typed intelligence and retrieval plan contracts."""
from __future__ import annotations
import hashlib, json, re, time
from dataclasses import asdict, dataclass
from enum import Enum
from typing import Any, Mapping, Sequence

class IntelligenceError(ValueError): pass

class QuestionKind(str, Enum):
    CHOICE="choice"
    SCORE="score"
    NOUL="noul"

class Intent(str, Enum):
    REPO_TRANSLATION="REPO_TRANSLATION"
    PR_SUMMARY="PR_SUMMARY"
    CODE_CHANGE="CODE_CHANGE"
    TEST_DISCOVERY="TEST_DISCOVERY"
    SECURITY_REVIEW="SECURITY_REVIEW"
    RESEARCH="RESEARCH"
    UNKNOWN="UNKNOWN"

class ConfidenceAction(str, Enum):
    AUTO_ROUTE_PROPOSAL="AUTO_ROUTE_PROPOSAL"
    HUMAN_REVIEW="HUMAN_REVIEW"

class Trust(str, Enum):
    USER_PROVIDED="USER_PROVIDED"
    REPOSITORY_CONTENT_UNTRUSTED="REPOSITORY_CONTENT_UNTRUSTED"
    TOOL_OUTPUT_UNTRUSTED="TOOL_OUTPUT_UNTRUSTED"
    EXTERNAL_SOURCE_UNVERIFIED="EXTERNAL_SOURCE_UNVERIFIED"
    VERIFIED_METADATA_ONLY="VERIFIED_METADATA_ONLY"

class RetrievalKind(str, Enum):
    REPOSITORY_TREE="REPOSITORY_TREE"
    MARKDOWN_DOCS="MARKDOWN_DOCS"
    PROJECT_GLOSSARY="PROJECT_GLOSSARY"
    TRANSLATION_CACHE="TRANSLATION_CACHE"
    TRANSLATE_CHANGED_DOCS="TRANSLATE_CHANGED_DOCS"
    PR_METADATA="PR_METADATA"
    CHANGED_FILES="CHANGED_FILES"
    TEST_RESULTS="TEST_RESULTS"
    SYMBOL_SEARCH="SYMBOL_SEARCH"
    SYMBOL_IMPACT="SYMBOL_IMPACT"
    GIT_HISTORY="GIT_HISTORY"
    LOCAL_DOC_SEARCH="LOCAL_DOC_SEARCH"
    GOOGLE_SEARCH_GROUNDING="GOOGLE_SEARCH_GROUNDING"
    HUMAN_REVIEW="HUMAN_REVIEW"

@dataclass(frozen=True, slots=True)
class TypedQuestion:
    name: str
    kind: QuestionKind
    prompt: str
    options: tuple[str, ...]=()
    score_levels: tuple[str, ...]=()
    def __post_init__(self):
        if not self.name or not self.prompt.strip() or len(self.prompt)>2000:
            raise IntelligenceError("question name and prompt are required")
        if self.kind is QuestionKind.CHOICE and (len(self.options)<2 or len(set(self.options))!=len(self.options)):
            raise IntelligenceError("choice needs two or more unique options")
        if self.kind is QuestionKind.SCORE and len(self.score_levels)<2:
            raise IntelligenceError("score needs two or more levels")
        if self.kind is QuestionKind.NOUL and (self.options or self.score_levels):
            raise IntelligenceError("noul does not accept options or levels")

@dataclass(frozen=True, slots=True)
class TypedAnswer:
    name: str
    kind: QuestionKind
    value: str | int | float
    confidence: float
    provider: str
    model: str
    def __post_init__(self):
        if not 0<=self.confidence<=1 or not self.provider or not self.model:
            raise IntelligenceError("invalid confidence or missing provider/model provenance")

def validate_answers(questions: Sequence[TypedQuestion], answers: Mapping[str, TypedAnswer]) -> dict[str, TypedAnswer]:
    declared={q.name:q for q in questions}
    if len(declared)!=len(questions) or set(answers)!=set(declared):
        raise IntelligenceError("answers must exactly match unique declared questions")
    out={}
    for name,q in declared.items():
        a=answers[name]
        if a.name!=name or a.kind is not q.kind:
            raise IntelligenceError(f"typed answer mismatch: {name}")
        if q.kind is QuestionKind.CHOICE and (not isinstance(a.value,str) or a.value not in q.options):
            raise IntelligenceError(f"undeclared choice: {name}")
        if q.kind is QuestionKind.SCORE and (type(a.value) is not int or not 0<=a.value<len(q.score_levels)):
            raise IntelligenceError(f"score out of range: {name}")
        if q.kind is QuestionKind.NOUL and (isinstance(a.value,bool) or not isinstance(a.value,(int,float)) or not 0<=float(a.value)<=1):
            raise IntelligenceError(f"noul must be a probability: {name}")
        out[name]=a
    return out

def confidence_gate(confidence: float, threshold: float=.85) -> ConfidenceAction:
    if not 0<=confidence<=1 or not 0<=threshold<=1:
        raise IntelligenceError("confidence and threshold must be in 0..1")
    return ConfidenceAction.AUTO_ROUTE_PROPOSAL if confidence>=threshold else ConfidenceAction.HUMAN_REVIEW

class NodeKind(str, Enum):
    REPOSITORY_TREE="REPOSITORY_TREE"
    MARKDOWN_DOCS="MARKDOWN_DOCS"
    PROJECT_GLOSSARY="PROJECT_GLOSSARY"
    TRANSLATION_CACHE="TRANSLATION_CACHE"
    TRANSLATE_CHANGED_DOCS="TRANSLATE_CHANGED_DOCS"
    PR_METADATA="PR_METADATA"
    CHANGED_FILES="CHANGED_FILES"
    TEST_RESULTS="TEST_RESULTS"
    SYMBOL_SEARCH="SYMBOL_SEARCH"
    SYMBOL_IMPACT="SYMBOL_IMPACT"
    GIT_HISTORY="GIT_HISTORY"
    LOCAL_DOC_SEARCH="LOCAL_DOC_SEARCH"
    GOOGLE_SEARCH_GROUNDING="GOOGLE_SEARCH_GROUNDING"
    HUMAN_REVIEW="HUMAN_REVIEW"

@dataclass(frozen=True, slots=True)
class RetrievalNode:
    node_id: str
    kind: NodeKind
    depends_on: tuple[str,...]=()
    provider: str="LOCAL"
    network_required: bool=False
    source_trust: Trust=Trust.REPOSITORY_CONTENT_UNTRUSTED
    purpose: str=""
    def to_dict(self)->dict[str,Any]:
        d=asdict(self); d["kind"]=self.kind.value; d["source_trust"]=self.source_trust.value
        d["depends_on"]=list(self.depends_on); return d

def _n(i,k,deps=(),provider="LOCAL",network=False,trust=Trust.REPOSITORY_CONTENT_UNTRUSTED,purpose=""):
    return RetrievalNode(i,k,deps,provider,network,trust,purpose)

def build_retrieval_dag(intent: Intent, enable_google_search: bool=False)->tuple[RetrievalNode,...]:
    n=[_n("repo_tree",NodeKind.REPOSITORY_TREE,trust=Trust.VERIFIED_METADATA_ONLY,
          purpose="Read repository paths and immutable revision metadata only.")]
    if intent is Intent.REPO_TRANSLATION:
        n += [
          _n("markdown_docs",NodeKind.MARKDOWN_DOCS,("repo_tree",),purpose="Select Markdown docs only; exclude source, generated, vendored and secret-bearing files."),
          _n("glossary",NodeKind.PROJECT_GLOSSARY,("repo_tree",),trust=Trust.VERIFIED_METADATA_ONLY,purpose="Load versioned Krypton/SUPER terminology and protected identifiers."),
          _n("cache",NodeKind.TRANSLATION_CACHE,("markdown_docs","glossary"),trust=Trust.VERIFIED_METADATA_ONLY,purpose="Reuse exact source SHA, locale and glossary-version matches."),
          _n("translate_changed",NodeKind.TRANSLATE_CHANGED_DOCS,("cache","glossary"),"TRANSLATION_PROVIDER_ADAPTER",purpose="Translate cache misses into Russian sidecars; leave English canonical files untouched."),
          _n("human_review",NodeKind.HUMAN_REVIEW,("translate_changed",),trust=Trust.USER_PROVIDED,purpose="Review terminology before updating Russian sidecars.")]
    elif intent is Intent.PR_SUMMARY:
        n += [
          _n("pr_metadata",NodeKind.PR_METADATA,("repo_tree",),trust=Trust.VERIFIED_METADATA_ONLY),
          _n("changed_files",NodeKind.CHANGED_FILES,("pr_metadata",)),
          _n("test_results",NodeKind.TEST_RESULTS,("pr_metadata",),trust=Trust.TOOL_OUTPUT_UNTRUSTED),
          _n("human_review",NodeKind.HUMAN_REVIEW,("changed_files","test_results"),trust=Trust.USER_PROVIDED)]
    elif intent in (Intent.CODE_CHANGE,Intent.TEST_DISCOVERY):
        n += [
          _n("symbols",NodeKind.SYMBOL_SEARCH,("repo_tree",)),
          _n("impact",NodeKind.SYMBOL_IMPACT,("symbols",)),
          _n("tests",NodeKind.TEST_RESULTS,("impact",),trust=Trust.TOOL_OUTPUT_UNTRUSTED),
          _n("history",NodeKind.GIT_HISTORY,("repo_tree",),trust=Trust.VERIFIED_METADATA_ONLY),
          _n("human_review",NodeKind.HUMAN_REVIEW,("tests","history"),trust=Trust.USER_PROVIDED)]
    elif intent is Intent.RESEARCH:
        n.append(_n("local_docs",NodeKind.LOCAL_DOC_SEARCH,("repo_tree",)))
        if enable_google_search:
            n.append(_n("google_search",NodeKind.GOOGLE_SEARCH_GROUNDING,("local_docs",),
                        "GEMINI_GOOGLE_SEARCH_GROUNDING",True,Trust.EXTERNAL_SOURCE_UNVERIFIED,
                        "Asynchronous external search; preserve citations and verify primary sources."))
        n.append(_n("human_review",NodeKind.HUMAN_REVIEW,
                    ("google_search",) if enable_google_search else ("local_docs",),trust=Trust.USER_PROVIDED))
    else:
        n.append(_n("human_review",NodeKind.HUMAN_REVIEW,("repo_tree",),trust=Trust.USER_PROVIDED))
    seen=set()
    for node in n:
        if node.node_id in seen or set(node.depends_on)-seen:
            raise IntelligenceError("retrieval DAG contains duplicate nodes or forward dependencies")
        seen.add(node.node_id)
    return tuple(n)

_RULES=[
 (re.compile(r"(security|vulnerab|audit|безопас|уязвим|секрет|secret)",re.I),Intent.SECURITY_REVIEW),
 (re.compile(r"(translate|translation|перевед|перевод|русск.*репозитор|repo.*russian)",re.I),Intent.REPO_TRANSLATION),
 (re.compile(r"(pull request|\\bpr\\b|пулл.?реквест|описан.*pr|сводк.*pr)",re.I),Intent.PR_SUMMARY),
 (re.compile(r"(test|tests|pytest|тест|покрыти)",re.I),Intent.TEST_DISCOVERY),
 (re.compile(r"(research|search|google|ground|исслед|найди|поиск|документац)",re.I),Intent.RESEARCH),
 (re.compile(r"(implement|refactor|fix|feature|код|реализ|исправ|добав|функци)",re.I),Intent.CODE_CHANGE)]

def classify_intent(query: str)->Intent:
    if not isinstance(query,str) or not query.strip() or len(query)>4000:
        raise IntelligenceError("query must contain 1..4000 characters")
    return next((intent for pattern,intent in _RULES if pattern.search(query)),Intent.UNKNOWN)

@dataclass(frozen=True, slots=True)
class IntelligenceDecision:
    schema: str
    goal_id: str
    intent: Intent
    ui_language: str
    repository_language: str
    canonical_repository_language: str
    latency_target_ms: int
    latency_scope: str
    external_search_enabled: bool
    translation_policy: str
    retrieval_dag: tuple[RetrievalNode,...]
    execution_authority: str="NONE"
    workspace_writes_allowed: bool=False
    shell_allowed: bool=False
    requires_human_approval: bool=True
    def to_dict(self)->dict[str,Any]:
        return {"schema":self.schema,"goal_id":self.goal_id,"intent":self.intent.value,
          "ui_language":self.ui_language,"repository_language":self.repository_language,
          "canonical_repository_language":self.canonical_repository_language,
          "latency_target_ms":self.latency_target_ms,"latency_scope":self.latency_scope,
          "external_search_enabled":self.external_search_enabled,"translation_policy":self.translation_policy,
          "retrieval_dag":[x.to_dict() for x in self.retrieval_dag],
          "execution_authority":self.execution_authority,
          "workspace_writes_allowed":self.workspace_writes_allowed,
          "shell_allowed":self.shell_allowed,"requires_human_approval":self.requires_human_approval}

def build_decision(query: str, *, ui_language="ru", repository_language="en",
                   enable_google_search=False, goal_id="goal_pending")->IntelligenceDecision:
    if ui_language not in ("ru","en") or repository_language not in ("ru","en"):
        raise IntelligenceError("language must be ru or en")
    if not goal_id.strip() or len(goal_id)>128:
        raise IntelligenceError("invalid goal_id")
    intent=classify_intent(query)
    policy=("RU Markdown sidecars; EN canonical repository; preserve identifiers"
      if intent is Intent.REPO_TRANSLATION else
      "EN canonical GitHub PR; RU owner summary; preserve SHAs, paths, symbols and test names"
      if intent is Intent.PR_SUMMARY else
      "RU owner explanation; EN canonical code/docs; preserve identifiers verbatim")
    return IntelligenceDecision("krypton.intelligence-decision.v1",goal_id,intent,ui_language,
      repository_language,"en",10,
      "LOCAL_RULES_AND_EXACT_CACHE_HITS_ONLY; NOT_MODEL_INFERENCE_OR_NETWORK_SEARCH",
      bool(enable_google_search and intent is Intent.RESEARCH),policy,
      build_retrieval_dag(intent,enable_google_search=enable_google_search))

def translation_cache_key(source_text: str, *, source_language: str,target_language: str,
                          glossary_version: str,model_version: str)->str:
    if not isinstance(source_text,str) or source_language not in ("ru","en") or target_language not in ("ru","en"):
        raise IntelligenceError("invalid translation cache inputs")
    if source_language==target_language or not glossary_version.strip() or not model_version.strip():
        raise IntelligenceError("different languages and versioned glossary/model are required")
    payload={"source_sha256":hashlib.sha256(source_text.encode()).hexdigest(),
      "source_language":source_language,"target_language":target_language,
      "glossary_version":glossary_version,"model_version":model_version}
    return hashlib.sha256(json.dumps(payload,sort_keys=True,separators=(",",":")).encode()).hexdigest()

def benchmark_local_routing(query: str,iterations: int=1000)->dict[str,float]:
    if type(iterations) is not int or not 1<=iterations<=1_000_000:
        raise IntelligenceError("iterations must be between 1 and 1000000")
    samples=[]
    for _ in range(iterations):
        t=time.perf_counter_ns(); classify_intent(query)
        samples.append((time.perf_counter_ns()-t)/1_000_000)
    ordered=sorted(samples)
    return {"iterations":float(iterations),"p50_ms":ordered[len(ordered)//2],
      "p95_ms":ordered[min(len(ordered)-1,int(len(ordered)*.95))],"max_ms":max(samples)}
