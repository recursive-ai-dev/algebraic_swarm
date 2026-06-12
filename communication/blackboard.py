"""
Blackboard: a shared, versioned knowledge store.
All writes produce a new version — full deterministic history.
"""

from __future__ import annotations
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple
from core.algebra import Expression


@dataclass
class BlackboardEntry:
    key: str
    value: Any
    expression: Expression  # The algebraic expression that produced this
    author: str  # Agent ID
    step: int
    version: int


class Blackboard:
    """
    Shared knowledge blackboard with versioning.
    Agents read/write facts as algebraic expressions.
    """

    def __init__(self):
        self._store: Dict[str, List[BlackboardEntry]] = {}
        self._step: int = 0
        self._global_version: int = 0

    def write(self, key: str, value: Any, expression: Expression,
              author: str, step: int) -> BlackboardEntry:
        """Write a fact to the blackboard."""
        self._global_version += 1
        version = len(self._store.get(key, []))
        entry = BlackboardEntry(
            key=key,
            value=value,
            expression=expression,
            author=author,
            step=step,
            version=version,
        )
        if key not in self._store:
            self._store[key] = []
        self._store[key].append(entry)
        return entry

    def read(self, key: str) -> Optional[BlackboardEntry]:
        """Read the latest version of a fact."""
        entries = self._store.get(key)
        if entries:
            return entries[-1]
        return None

    def read_version(self, key: str, version: int) -> Optional[BlackboardEntry]:
        entries = self._store.get(key)
        if entries and 0 <= version < len(entries):
            return entries[version]
        return None

    def history(self, key: str) -> List[BlackboardEntry]:
        return list(self._store.get(key, []))

    def keys(self) -> List[str]:
        return sorted(self._store.keys())

    def find_by_author(self, author: str) -> List[BlackboardEntry]:
        results = []
        for entries in self._store.values():
            for e in entries:
                if e.author == author:
                    results.append(e)
        return results

    def find_by_step(self, step: int) -> List[BlackboardEntry]:
        results = []
        for entries in self._store.values():
            for e in entries:
                if e.step == step:
                    results.append(e)
        return results

    def snapshot(self) -> Dict[str, Any]:
        """Current state snapshot."""
        return {
            key: entries[-1].value
            for key, entries in self._store.items()
            if entries
        }
