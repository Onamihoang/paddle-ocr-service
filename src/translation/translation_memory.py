"""
Translation Memory Module

Provides translation memory (TM) functionality for storing and retrieving
previously translated segments. Supports TMX format for interoperability
with CAT tools.

Translation memory helps:
- Ensure consistency across translations
- Reduce translation costs by reusing previous work
- Speed up translation of similar content
"""

import logging
import sqlite3
import xml.etree.ElementTree as ET
from typing import List, Optional, Tuple
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
import hashlib
from difflib import SequenceMatcher


logger = logging.getLogger(__name__)


@dataclass
class Match:
    """
    Represents a translation memory match.

    Attributes:
        source: Source text
        target: Target translation
        source_lang: Source language code
        target_lang: Target language code
        similarity: Similarity score (0.0 to 1.0)
        created_at: When the translation was created
        metadata: Additional metadata (domain, project, etc.)
    """
    source: str
    target: str
    source_lang: str
    target_lang: str
    similarity: float
    created_at: datetime
    metadata: dict = None

    def __post_init__(self):
        if self.metadata is None:
            self.metadata = {}

    @property
    def is_exact_match(self) -> bool:
        """Check if this is an exact match (100% similarity)."""
        return self.similarity >= 0.999

    @property
    def is_fuzzy_match(self) -> bool:
        """Check if this is a fuzzy match (not exact but similar)."""
        return 0.7 <= self.similarity < 0.999

    def __repr__(self) -> str:
        match_type = "exact" if self.is_exact_match else f"fuzzy({self.similarity:.1%})"
        return f"Match({match_type}, '{self.source[:30]}...' -> '{self.target[:30]}...')"


class TranslationMemory:
    """
    Translation memory system with SQLite backend.

    Features:
    - Store and retrieve translations
    - Fuzzy matching for similar segments
    - TMX import/export for interoperability
    - Metadata support (domain, project, etc.)
    - Efficient lookup using text hashing

    Example:
        >>> tm = TranslationMemory("translations.db")
        >>> tm.store("Hello world", "Hola mundo", "en", "es")
        >>> match = tm.lookup("Hello world", "en", "es")
        >>> print(match.target)  # "Hola mundo"
    """

    def __init__(self, db_path: str, create_if_missing: bool = True):
        """
        Initialize translation memory.

        Args:
            db_path: Path to SQLite database file
            create_if_missing: Create database if it doesn't exist
        """
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)

        self.conn = sqlite3.connect(
            str(self.db_path),
            check_same_thread=False  # Allow multi-threaded access
        )
        self.conn.row_factory = sqlite3.Row  # Access columns by name

        if create_if_missing:
            self._initialize_database()

        logger.info(f"Initialized translation memory: {self.db_path}")

    def _initialize_database(self):
        """Create database schema if it doesn't exist."""
        cursor = self.conn.cursor()

        # Main translations table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS translations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                source_text TEXT NOT NULL,
                target_text TEXT NOT NULL,
                source_lang VARCHAR(10) NOT NULL,
                target_lang VARCHAR(10) NOT NULL,
                source_hash VARCHAR(32) NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                domain VARCHAR(50),
                project VARCHAR(100),
                metadata TEXT
            )
        """)

        # Create indexes for efficient lookup
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_source_hash
            ON translations(source_hash, source_lang, target_lang)
        """)

        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_language_pair
            ON translations(source_lang, target_lang)
        """)

        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_created_at
            ON translations(created_at DESC)
        """)

        # Statistics table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS tm_stats (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                total_segments INTEGER DEFAULT 0,
                language_pairs TEXT,
                last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        self.conn.commit()
        logger.debug("Database schema initialized")

    def store(
        self,
        source: str,
        target: str,
        source_lang: str,
        target_lang: str,
        domain: Optional[str] = None,
        project: Optional[str] = None,
        metadata: Optional[dict] = None
    ) -> int:
        """
        Store a translation in memory.

        Args:
            source: Source text
            target: Target translation
            source_lang: Source language code
            target_lang: Target language code
            domain: Domain/category (e.g., 'legal', 'medical')
            project: Project name
            metadata: Additional metadata as dictionary

        Returns:
            ID of stored translation
        """
        source_hash = self._compute_hash(source)

        cursor = self.conn.cursor()

        # Check if exact match already exists
        cursor.execute("""
            SELECT id, target_text FROM translations
            WHERE source_hash = ? AND source_lang = ? AND target_lang = ?
        """, (source_hash, source_lang, target_lang))

        existing = cursor.fetchone()

        if existing:
            # Update existing translation
            cursor.execute("""
                UPDATE translations
                SET target_text = ?,
                    updated_at = CURRENT_TIMESTAMP,
                    domain = ?,
                    project = ?,
                    metadata = ?
                WHERE id = ?
            """, (
                target,
                domain,
                project,
                str(metadata) if metadata else None,
                existing['id']
            ))
            translation_id = existing['id']
            logger.debug(f"Updated existing translation: {translation_id}")
        else:
            # Insert new translation
            cursor.execute("""
                INSERT INTO translations
                (source_text, target_text, source_lang, target_lang, source_hash,
                 domain, project, metadata)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                source,
                target,
                source_lang,
                target_lang,
                source_hash,
                domain,
                project,
                str(metadata) if metadata else None
            ))
            translation_id = cursor.lastrowid
            logger.debug(f"Stored new translation: {translation_id}")

        self.conn.commit()
        return translation_id

    def lookup(
        self,
        source: str,
        source_lang: str,
        target_lang: str,
        domain: Optional[str] = None
    ) -> Optional[str]:
        """
        Look up exact translation match.

        Args:
            source: Source text to look up
            source_lang: Source language code
            target_lang: Target language code
            domain: Filter by domain (optional)

        Returns:
            Target translation if found, None otherwise
        """
        source_hash = self._compute_hash(source)
        cursor = self.conn.cursor()

        query = """
            SELECT target_text FROM translations
            WHERE source_hash = ? AND source_lang = ? AND target_lang = ?
        """
        params = [source_hash, source_lang, target_lang]

        if domain:
            query += " AND domain = ?"
            params.append(domain)

        query += " ORDER BY updated_at DESC LIMIT 1"

        cursor.execute(query, params)
        result = cursor.fetchone()

        if result:
            logger.debug(f"Exact match found for: {source[:50]}...")
            return result['target_text']

        return None

    def fuzzy_match(
        self,
        source: str,
        source_lang: str,
        target_lang: str,
        threshold: float = 0.8,
        max_results: int = 5,
        domain: Optional[str] = None
    ) -> List[Match]:
        """
        Find fuzzy matches for source text.

        Uses Levenshtein-like similarity to find similar translations.

        Args:
            source: Source text to match
            source_lang: Source language code
            target_lang: Target language code
            threshold: Minimum similarity score (0.0 to 1.0)
            max_results: Maximum number of matches to return
            domain: Filter by domain (optional)

        Returns:
            List of Match objects sorted by similarity (highest first)
        """
        cursor = self.conn.cursor()

        # First, get candidates from same language pair
        query = """
            SELECT source_text, target_text, source_lang, target_lang,
                   created_at, domain, project, metadata
            FROM translations
            WHERE source_lang = ? AND target_lang = ?
        """
        params = [source_lang, target_lang]

        if domain:
            query += " AND domain = ?"
            params.append(domain)

        cursor.execute(query, params)
        candidates = cursor.fetchall()

        # Calculate similarity for each candidate
        matches = []
        for row in candidates:
            similarity = self._calculate_similarity(source, row['source_text'])

            if similarity >= threshold:
                match = Match(
                    source=row['source_text'],
                    target=row['target_text'],
                    source_lang=row['source_lang'],
                    target_lang=row['target_lang'],
                    similarity=similarity,
                    created_at=datetime.fromisoformat(row['created_at']),
                    metadata={
                        'domain': row['domain'],
                        'project': row['project']
                    }
                )
                matches.append(match)

        # Sort by similarity (highest first) and limit results
        matches.sort(key=lambda m: m.similarity, reverse=True)
        matches = matches[:max_results]

        logger.debug(
            f"Found {len(matches)} fuzzy matches "
            f"(threshold: {threshold}, best: {matches[0].similarity if matches else 0:.2%})"
        )

        return matches

    def _calculate_similarity(self, text1: str, text2: str) -> float:
        """
        Calculate similarity between two texts using SequenceMatcher.

        Returns value between 0.0 (completely different) and 1.0 (identical).
        """
        return SequenceMatcher(None, text1.lower(), text2.lower()).ratio()

    def _compute_hash(self, text: str) -> str:
        """Compute MD5 hash of normalized text for efficient lookup."""
        normalized = text.strip().lower()
        return hashlib.md5(normalized.encode()).hexdigest()

    def export_tmx(
        self,
        filepath: str,
        source_lang: Optional[str] = None,
        target_lang: Optional[str] = None,
        domain: Optional[str] = None
    ):
        """
        Export translation memory to TMX format.

        TMX (Translation Memory eXchange) is an XML standard for
        exchanging translation memories between CAT tools.

        Args:
            filepath: Output TMX file path
            source_lang: Filter by source language (optional)
            target_lang: Filter by target language (optional)
            domain: Filter by domain (optional)
        """
        cursor = self.conn.cursor()

        # Build query with filters
        query = "SELECT * FROM translations WHERE 1=1"
        params = []

        if source_lang:
            query += " AND source_lang = ?"
            params.append(source_lang)
        if target_lang:
            query += " AND target_lang = ?"
            params.append(target_lang)
        if domain:
            query += " AND domain = ?"
            params.append(domain)

        cursor.execute(query, params)
        translations = cursor.fetchall()

        # Create TMX structure
        tmx = ET.Element('tmx', version="1.4")
        header = ET.SubElement(tmx, 'header', {
            'creationtool': 'PaddleOCR Translation Memory',
            'creationtoolversion': '1.0',
            'datatype': 'plaintext',
            'segtype': 'sentence',
            'adminlang': 'en',
            'srclang': source_lang or '*all*',
            'o-tmf': 'PaddleOCR TM'
        })

        body = ET.SubElement(tmx, 'body')

        # Add translation units
        for row in translations:
            tu = ET.SubElement(body, 'tu', {
                'creationdate': row['created_at'],
                'creationid': 'PaddleOCR'
            })

            # Source segment
            tuv_src = ET.SubElement(tu, 'tuv', {
                'xml:lang': row['source_lang']
            })
            seg_src = ET.SubElement(tuv_src, 'seg')
            seg_src.text = row['source_text']

            # Target segment
            tuv_tgt = ET.SubElement(tu, 'tuv', {
                'xml:lang': row['target_lang']
            })
            seg_tgt = ET.SubElement(tuv_tgt, 'seg')
            seg_tgt.text = row['target_text']

        # Write to file
        tree = ET.ElementTree(tmx)
        ET.indent(tree, space='  ')  # Pretty print (Python 3.9+)
        tree.write(filepath, encoding='utf-8', xml_declaration=True)

        logger.info(f"Exported {len(translations)} translations to TMX: {filepath}")

    def import_tmx(self, filepath: str) -> int:
        """
        Import translations from TMX file.

        Args:
            filepath: Path to TMX file

        Returns:
            Number of translations imported
        """
        tree = ET.parse(filepath)
        root = tree.getroot()

        if root.tag != 'tmx':
            raise ValueError("Invalid TMX file: root element must be 'tmx'")

        body = root.find('body')
        if body is None:
            raise ValueError("Invalid TMX file: no 'body' element found")

        imported_count = 0

        # Process each translation unit
        for tu in body.findall('tu'):
            tuvs = tu.findall('tuv')

            if len(tuvs) != 2:
                logger.warning(f"Skipping TU with {len(tuvs)} segments (expected 2)")
                continue

            # Extract source and target
            source_tuv = tuvs[0]
            target_tuv = tuvs[1]

            source_lang = source_tuv.get('{http://www.w3.org/XML/1998/namespace}lang')
            target_lang = target_tuv.get('{http://www.w3.org/XML/1998/namespace}lang')

            source_seg = source_tuv.find('seg')
            target_seg = target_tuv.find('seg')

            if source_seg is not None and target_seg is not None:
                source_text = source_seg.text or ""
                target_text = target_seg.text or ""

                self.store(
                    source_text,
                    target_text,
                    source_lang,
                    target_lang
                )
                imported_count += 1

        self.conn.commit()
        logger.info(f"Imported {imported_count} translations from TMX: {filepath}")

        return imported_count

    def get_stats(self) -> dict:
        """
        Get translation memory statistics.

        Returns:
            Dictionary with statistics
        """
        cursor = self.conn.cursor()

        # Total segments
        cursor.execute("SELECT COUNT(*) as count FROM translations")
        total = cursor.fetchone()['count']

        # Language pairs
        cursor.execute("""
            SELECT source_lang, target_lang, COUNT(*) as count
            FROM translations
            GROUP BY source_lang, target_lang
            ORDER BY count DESC
        """)
        language_pairs = [
            {
                'source': row['source_lang'],
                'target': row['target_lang'],
                'count': row['count']
            }
            for row in cursor.fetchall()
        ]

        # Domains
        cursor.execute("""
            SELECT domain, COUNT(*) as count
            FROM translations
            WHERE domain IS NOT NULL
            GROUP BY domain
            ORDER BY count DESC
        """)
        domains = [
            {'domain': row['domain'], 'count': row['count']}
            for row in cursor.fetchall()
        ]

        return {
            'total_segments': total,
            'language_pairs': language_pairs,
            'domains': domains,
            'db_path': str(self.db_path),
            'db_size_mb': self.db_path.stat().st_size / (1024 * 1024)
        }

    def clear(
        self,
        source_lang: Optional[str] = None,
        target_lang: Optional[str] = None,
        domain: Optional[str] = None
    ):
        """
        Clear translations from memory.

        Args:
            source_lang: Clear only this source language (optional)
            target_lang: Clear only this target language (optional)
            domain: Clear only this domain (optional)
        """
        cursor = self.conn.cursor()

        query = "DELETE FROM translations WHERE 1=1"
        params = []

        if source_lang:
            query += " AND source_lang = ?"
            params.append(source_lang)
        if target_lang:
            query += " AND target_lang = ?"
            params.append(target_lang)
        if domain:
            query += " AND domain = ?"
            params.append(domain)

        cursor.execute(query, params)
        deleted = cursor.rowcount
        self.conn.commit()

        logger.info(f"Deleted {deleted} translations from memory")

    def close(self):
        """Close database connection."""
        if self.conn:
            self.conn.close()
            logger.info("Translation memory closed")

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()
