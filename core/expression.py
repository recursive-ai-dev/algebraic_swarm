"""
Expression tree utilities and extensions.
Re-exports and extends the core algebra module.
"""

from core.algebra import Expression, C, AlgebraLaws
from core.types import ConceptAtom, ConceptCategory, Operator

__all__ = [
    "Expression",
    "C",
    "AlgebraLaws",
    "ConceptAtom",
    "ConceptCategory",
    "Operator",
]
