"""NEXUS: explainable hybrid neural-inspired and symbolic reasoning."""

from .engine import FactState, Proof, ReasoningEngine
from .models import Fact, KnowledgeBase, NEXUSError, Pattern, Rule, ValidationError
from .storage import load_knowledge_base

__all__ = ["Fact", "FactState", "KnowledgeBase", "NEXUSError", "Pattern", "Proof", "ReasoningEngine", "Rule", "ValidationError", "load_knowledge_base"]
__version__ = "1.0.0"
