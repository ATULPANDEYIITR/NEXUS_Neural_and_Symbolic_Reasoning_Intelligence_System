"""NEXUS: explainable hybrid neural-inspired and symbolic reasoning."""

from .analyzer import analyze_knowledge_base
from .backward import BackwardReasoner
from .engine import FactState, Proof, ReasoningEngine
from .models import Fact, KnowledgeBase, NEXUSError, Pattern, Rule, ValidationError
from .storage import load_knowledge_base

__all__ = [
    "BackwardReasoner", "Fact", "FactState", "KnowledgeBase", "NEXUSError",
    "Pattern", "Proof", "ReasoningEngine", "Rule", "ValidationError",
    "analyze_knowledge_base", "load_knowledge_base",
]

__version__ = "1.1.0"
