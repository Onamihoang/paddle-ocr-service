"""Loader for validation rules from YAML configuration."""

import yaml
from pathlib import Path
from typing import List, Dict, Any, Optional

from src.validation.rules_engine import ValidationRule
from src.models.document import DocumentType


class RulesLoader:
    """Load validation rules from YAML configuration file."""

    def __init__(self, config_path: Optional[str] = None):
        """
        Initialize rules loader.

        Args:
            config_path: Path to validation rules YAML file.
                        If None, uses default path.
        """
        if config_path is None:
            # Default path relative to project root
            project_root = Path(__file__).parent.parent.parent
            config_path = project_root / "config" / "validation_rules.yaml"

        self.config_path = Path(config_path)
        self._rules_cache: Dict[str, List[ValidationRule]] = {}
        self._settings: Dict[str, Any] = {}
        self._load_config()

    def _load_config(self) -> None:
        """Load configuration from YAML file."""
        if not self.config_path.exists():
            raise FileNotFoundError(f"Validation rules file not found: {self.config_path}")

        with open(self.config_path, 'r', encoding='utf-8') as f:
            config = yaml.safe_load(f)

        # Load settings
        self._settings = config.get('settings', {})

        # Load rules for each document type
        for doc_type in DocumentType:
            doc_type_key = doc_type.value
            if doc_type_key in config:
                rules_data = config[doc_type_key].get('rules', [])
                self._rules_cache[doc_type_key] = [
                    ValidationRule(**rule_data) for rule_data in rules_data
                ]

    def get_rules(self, document_type: DocumentType) -> List[ValidationRule]:
        """
        Get validation rules for a document type.

        Args:
            document_type: Type of document

        Returns:
            List of validation rules
        """
        return self._rules_cache.get(document_type.value, [])

    def get_settings(self) -> Dict[str, Any]:
        """
        Get validation settings.

        Returns:
            Dictionary of settings
        """
        return self._settings.copy()

    def reload(self) -> None:
        """Reload configuration from file."""
        self._rules_cache.clear()
        self._settings.clear()
        self._load_config()

    def add_rule(self, document_type: DocumentType, rule: ValidationRule) -> None:
        """
        Add a validation rule programmatically.

        Args:
            document_type: Type of document
            rule: Validation rule to add
        """
        doc_type_key = document_type.value
        if doc_type_key not in self._rules_cache:
            self._rules_cache[doc_type_key] = []
        self._rules_cache[doc_type_key].append(rule)

    def remove_rule(self, document_type: DocumentType, field: str) -> None:
        """
        Remove all validation rules for a field.

        Args:
            document_type: Type of document
            field: Field name
        """
        doc_type_key = document_type.value
        if doc_type_key in self._rules_cache:
            self._rules_cache[doc_type_key] = [
                rule for rule in self._rules_cache[doc_type_key]
                if rule.field != field
            ]


__all__ = ["RulesLoader"]
