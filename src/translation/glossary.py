"""
Glossary Module

Provides domain-specific terminology management for consistent translations.
Glossaries ensure technical terms, brand names, and domain-specific vocabulary
are translated consistently.

Features:
- Multi-domain support (legal, medical, technical, etc.)
- Case-sensitive and case-insensitive matching
- Term priority and confidence scoring
- Import/export in various formats (JSON, CSV, TBX)
"""

import logging
import json
import csv
import re
from typing import Dict, List, Optional, Tuple, Set
from pathlib import Path
from dataclasses import dataclass, asdict
from enum import Enum


logger = logging.getLogger(__name__)


class MatchMode(Enum):
    """Term matching mode."""
    EXACT = "exact"  # Exact match only
    CASE_INSENSITIVE = "case_insensitive"  # Ignore case
    WORD_BOUNDARY = "word_boundary"  # Match whole words only


@dataclass
class Term:
    """
    Represents a glossary term.

    Attributes:
        source: Source term
        target: Target translation
        source_lang: Source language code
        target_lang: Target language code
        domain: Domain/category (e.g., 'legal', 'medical')
        case_sensitive: Whether matching is case-sensitive
        priority: Priority for conflicting terms (higher = preferred)
        notes: Additional notes or context
    """
    source: str
    target: str
    source_lang: str = "en"
    target_lang: str = "es"
    domain: str = "general"
    case_sensitive: bool = False
    priority: int = 0
    notes: str = ""

    def matches(self, text: str, mode: MatchMode = MatchMode.WORD_BOUNDARY) -> bool:
        """
        Check if term matches text based on mode.

        Args:
            text: Text to match against
            mode: Matching mode

        Returns:
            True if term matches
        """
        source = self.source
        target = text

        if mode == MatchMode.CASE_INSENSITIVE or not self.case_sensitive:
            source = source.lower()
            target = target.lower()

        if mode == MatchMode.EXACT:
            return source == target
        elif mode == MatchMode.WORD_BOUNDARY:
            # Match whole words using word boundaries
            pattern = r'\b' + re.escape(source) + r'\b'
            return bool(re.search(pattern, target, re.IGNORECASE if not self.case_sensitive else 0))
        else:
            return source in target

    def __repr__(self) -> str:
        return f"Term('{self.source}' -> '{self.target}', {self.domain})"


class Glossary:
    """
    Glossary for managing domain-specific terminology.

    Features:
    - Store and retrieve terminology
    - Apply glossary to translate technical terms
    - Support multiple domains
    - Import/export in various formats

    Example:
        >>> glossary = Glossary(domain="medical")
        >>> glossary.add_term("heart attack", "ataque cardíaco")
        >>> text = "Patient suffered a heart attack"
        >>> result = glossary.apply_to_text(text)
        >>> print(result)  # "Patient suffered a ataque cardíaco"
    """

    def __init__(
        self,
        domain: str = "general",
        source_lang: str = "en",
        target_lang: str = "es",
        case_sensitive: bool = False
    ):
        """
        Initialize glossary.

        Args:
            domain: Domain/category (e.g., 'legal', 'medical', 'technical')
            source_lang: Default source language code
            target_lang: Default target language code
            case_sensitive: Default case sensitivity for terms
        """
        self.domain = domain
        self.source_lang = source_lang
        self.target_lang = target_lang
        self.case_sensitive = case_sensitive

        # Store terms as list for priority handling
        self.terms: List[Term] = []

        # Cache for quick lookups
        self._lookup_cache: Dict[str, str] = {}

        logger.info(
            f"Initialized glossary: domain={domain}, "
            f"{source_lang}->{target_lang}"
        )

    def add_term(
        self,
        source: str,
        target: str,
        source_lang: Optional[str] = None,
        target_lang: Optional[str] = None,
        domain: Optional[str] = None,
        case_sensitive: Optional[bool] = None,
        priority: int = 0,
        notes: str = ""
    ):
        """
        Add a term to the glossary.

        Args:
            source: Source term
            target: Target translation
            source_lang: Source language (uses default if None)
            target_lang: Target language (uses default if None)
            domain: Domain (uses default if None)
            case_sensitive: Case sensitivity (uses default if None)
            priority: Term priority (higher = preferred)
            notes: Additional notes
        """
        term = Term(
            source=source,
            target=target,
            source_lang=source_lang or self.source_lang,
            target_lang=target_lang or self.target_lang,
            domain=domain or self.domain,
            case_sensitive=case_sensitive if case_sensitive is not None else self.case_sensitive,
            priority=priority,
            notes=notes
        )

        # Check if term already exists
        existing_idx = None
        for idx, existing_term in enumerate(self.terms):
            if (existing_term.source == term.source and
                existing_term.source_lang == term.source_lang and
                existing_term.target_lang == term.target_lang):
                existing_idx = idx
                break

        if existing_idx is not None:
            # Update existing term
            self.terms[existing_idx] = term
            logger.debug(f"Updated term: {source} -> {target}")
        else:
            # Add new term
            self.terms.append(term)
            logger.debug(f"Added term: {source} -> {target}")

        # Sort terms by priority (highest first) and length (longest first)
        self.terms.sort(key=lambda t: (-t.priority, -len(t.source)))

        # Clear cache
        self._lookup_cache.clear()

    def lookup(
        self,
        term: str,
        source_lang: Optional[str] = None,
        target_lang: Optional[str] = None
    ) -> Optional[str]:
        """
        Look up a term in the glossary.

        Args:
            term: Source term to look up
            source_lang: Source language (uses default if None)
            target_lang: Target language (uses default if None)

        Returns:
            Target translation if found, None otherwise
        """
        source_lang = source_lang or self.source_lang
        target_lang = target_lang or self.target_lang

        # Check cache
        cache_key = f"{term}:{source_lang}:{target_lang}"
        if cache_key in self._lookup_cache:
            return self._lookup_cache[cache_key]

        # Search for matching term
        for t in self.terms:
            if (t.source_lang == source_lang and
                t.target_lang == target_lang):
                if t.case_sensitive:
                    if t.source == term:
                        self._lookup_cache[cache_key] = t.target
                        return t.target
                else:
                    if t.source.lower() == term.lower():
                        self._lookup_cache[cache_key] = t.target
                        return t.target

        return None

    def apply_to_text(
        self,
        text: str,
        mode: MatchMode = MatchMode.WORD_BOUNDARY,
        mark_applied: bool = False
    ) -> str:
        """
        Apply glossary terms to text.

        Replaces source terms with target translations while preserving
        text structure and handling overlapping matches.

        Args:
            text: Text to process
            mode: Matching mode
            mark_applied: Add markers around applied terms (for debugging)

        Returns:
            Text with glossary terms applied

        Example:
            >>> glossary = Glossary()
            >>> glossary.add_term("API", "interfaz de programación")
            >>> text = "The API provides access"
            >>> result = glossary.apply_to_text(text)
        """
        if not text or not self.terms:
            return text

        result = text
        applied_terms: List[Tuple[str, str]] = []

        # Sort terms by length (longest first) to handle overlapping matches
        sorted_terms = sorted(self.terms, key=lambda t: -len(t.source))

        for term in sorted_terms:
            if term.source_lang != self.source_lang or term.target_lang != self.target_lang:
                continue

            # Build pattern based on mode
            if mode == MatchMode.WORD_BOUNDARY:
                pattern = r'\b' + re.escape(term.source) + r'\b'
            elif mode == MatchMode.EXACT:
                pattern = r'^' + re.escape(term.source) + r'$'
            else:
                pattern = re.escape(term.source)

            flags = 0 if term.case_sensitive else re.IGNORECASE

            # Find all matches
            matches = list(re.finditer(pattern, result, flags))

            if matches:
                # Replace matches (from end to start to preserve positions)
                for match in reversed(matches):
                    original = match.group()
                    replacement = term.target

                    if mark_applied:
                        replacement = f"[[{replacement}]]"

                    result = result[:match.start()] + replacement + result[match.end():]
                    applied_terms.append((original, term.target))

        if applied_terms:
            logger.debug(f"Applied {len(applied_terms)} glossary terms")

        return result

    def get_terms(
        self,
        domain: Optional[str] = None,
        source_lang: Optional[str] = None,
        target_lang: Optional[str] = None
    ) -> List[Term]:
        """
        Get terms filtered by criteria.

        Args:
            domain: Filter by domain
            source_lang: Filter by source language
            target_lang: Filter by target language

        Returns:
            List of matching terms
        """
        filtered = self.terms

        if domain:
            filtered = [t for t in filtered if t.domain == domain]
        if source_lang:
            filtered = [t for t in filtered if t.source_lang == source_lang]
        if target_lang:
            filtered = [t for t in filtered if t.target_lang == target_lang]

        return filtered

    def remove_term(
        self,
        source: str,
        source_lang: Optional[str] = None,
        target_lang: Optional[str] = None
    ) -> bool:
        """
        Remove a term from the glossary.

        Args:
            source: Source term to remove
            source_lang: Source language
            target_lang: Target language

        Returns:
            True if term was removed, False if not found
        """
        source_lang = source_lang or self.source_lang
        target_lang = target_lang or self.target_lang

        for idx, term in enumerate(self.terms):
            if (term.source == source and
                term.source_lang == source_lang and
                term.target_lang == target_lang):
                del self.terms[idx]
                self._lookup_cache.clear()
                logger.debug(f"Removed term: {source}")
                return True

        return False

    def export_json(self, filepath: str):
        """
        Export glossary to JSON format.

        Args:
            filepath: Output JSON file path
        """
        data = {
            'metadata': {
                'domain': self.domain,
                'source_lang': self.source_lang,
                'target_lang': self.target_lang,
                'term_count': len(self.terms)
            },
            'terms': [asdict(term) for term in self.terms]
        }

        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, ensure_ascii=False)

        logger.info(f"Exported {len(self.terms)} terms to JSON: {filepath}")

    def import_json(self, filepath: str) -> int:
        """
        Import glossary from JSON format.

        Args:
            filepath: Input JSON file path

        Returns:
            Number of terms imported
        """
        with open(filepath, 'r', encoding='utf-8') as f:
            data = json.load(f)

        # Import metadata if available
        if 'metadata' in data:
            meta = data['metadata']
            self.domain = meta.get('domain', self.domain)
            self.source_lang = meta.get('source_lang', self.source_lang)
            self.target_lang = meta.get('target_lang', self.target_lang)

        # Import terms
        imported_count = 0
        for term_data in data.get('terms', []):
            term = Term(**term_data)
            self.terms.append(term)
            imported_count += 1

        # Sort terms
        self.terms.sort(key=lambda t: (-t.priority, -len(t.source)))
        self._lookup_cache.clear()

        logger.info(f"Imported {imported_count} terms from JSON: {filepath}")
        return imported_count

    def export_csv(self, filepath: str):
        """
        Export glossary to CSV format.

        Args:
            filepath: Output CSV file path
        """
        with open(filepath, 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)

            # Write header
            writer.writerow([
                'source', 'target', 'source_lang', 'target_lang',
                'domain', 'case_sensitive', 'priority', 'notes'
            ])

            # Write terms
            for term in self.terms:
                writer.writerow([
                    term.source, term.target, term.source_lang, term.target_lang,
                    term.domain, term.case_sensitive, term.priority, term.notes
                ])

        logger.info(f"Exported {len(self.terms)} terms to CSV: {filepath}")

    def import_csv(self, filepath: str) -> int:
        """
        Import glossary from CSV format.

        Args:
            filepath: Input CSV file path

        Returns:
            Number of terms imported
        """
        imported_count = 0

        with open(filepath, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)

            for row in reader:
                self.add_term(
                    source=row['source'],
                    target=row['target'],
                    source_lang=row.get('source_lang'),
                    target_lang=row.get('target_lang'),
                    domain=row.get('domain'),
                    case_sensitive=row.get('case_sensitive', '').lower() == 'true',
                    priority=int(row.get('priority', 0)),
                    notes=row.get('notes', '')
                )
                imported_count += 1

        logger.info(f"Imported {imported_count} terms from CSV: {filepath}")
        return imported_count

    def merge(self, other: 'Glossary', resolve_conflicts: str = 'priority'):
        """
        Merge another glossary into this one.

        Args:
            other: Glossary to merge
            resolve_conflicts: How to handle conflicts:
                - 'priority': Use term with higher priority
                - 'keep': Keep existing term
                - 'replace': Replace with new term
        """
        for term in other.terms:
            existing = self.lookup(
                term.source,
                term.source_lang,
                term.target_lang
            )

            if existing is None:
                # No conflict, add term
                self.terms.append(term)
            else:
                # Handle conflict based on strategy
                if resolve_conflicts == 'priority':
                    # Compare priorities
                    existing_term = next(
                        t for t in self.terms
                        if t.source == term.source and
                        t.source_lang == term.source_lang and
                        t.target_lang == term.target_lang
                    )
                    if term.priority > existing_term.priority:
                        self.remove_term(term.source, term.source_lang, term.target_lang)
                        self.terms.append(term)
                elif resolve_conflicts == 'replace':
                    self.remove_term(term.source, term.source_lang, term.target_lang)
                    self.terms.append(term)
                # 'keep' does nothing

        # Re-sort and clear cache
        self.terms.sort(key=lambda t: (-t.priority, -len(t.source)))
        self._lookup_cache.clear()

        logger.info(f"Merged glossary: {len(other.terms)} terms, {len(self.terms)} total")

    def get_stats(self) -> Dict:
        """
        Get glossary statistics.

        Returns:
            Dictionary with statistics
        """
        domains = set(t.domain for t in self.terms)
        lang_pairs = set((t.source_lang, t.target_lang) for t in self.terms)

        return {
            'total_terms': len(self.terms),
            'domains': list(domains),
            'language_pairs': [f"{s}->{t}" for s, t in lang_pairs],
            'case_sensitive_count': sum(1 for t in self.terms if t.case_sensitive),
            'avg_source_length': sum(len(t.source) for t in self.terms) / max(1, len(self.terms)),
            'avg_target_length': sum(len(t.target) for t in self.terms) / max(1, len(self.terms))
        }

    def clear(self):
        """Clear all terms from glossary."""
        self.terms.clear()
        self._lookup_cache.clear()
        logger.info("Cleared all glossary terms")

    def __len__(self) -> int:
        """Return number of terms in glossary."""
        return len(self.terms)

    def __repr__(self) -> str:
        return f"Glossary(domain='{self.domain}', {len(self.terms)} terms)"
