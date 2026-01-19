"""Template engine for customizable exports."""

import logging
from pathlib import Path
from typing import Dict, Any, Optional
from string import Template
import json

logger = logging.getLogger(__name__)


class TemplateEngine:
    """Template engine for rendering custom export formats."""

    def __init__(self, template_dir: str = "templates"):
        """
        Initialize template engine.

        Args:
            template_dir: Directory containing template files
        """
        self.template_dir = Path(template_dir)
        self.templates: Dict[str, str] = {}

        # Create template directory if it doesn't exist
        self.template_dir.mkdir(parents=True, exist_ok=True)

        # Load existing templates
        self._load_templates()

    def _load_templates(self) -> None:
        """Load all templates from template directory."""
        if not self.template_dir.exists():
            return

        for template_file in self.template_dir.glob("*.template"):
            try:
                with open(template_file, 'r', encoding='utf-8') as f:
                    template_name = template_file.stem
                    self.templates[template_name] = f.read()
                    logger.debug(f"Loaded template: {template_name}")
            except Exception as e:
                logger.error(f"Failed to load template {template_file}: {e}")

    def render(self, template_name: str, data: Dict[str, Any]) -> str:
        """
        Render template with provided data.

        Args:
            template_name: Name of template to render
            data: Data to render in template

        Returns:
            str: Rendered template

        Raises:
            ValueError: If template not found
        """
        if template_name not in self.templates:
            raise ValueError(f"Template not found: {template_name}")

        template = Template(self.templates[template_name])

        try:
            # Convert complex objects to strings
            safe_data = self._prepare_data(data)
            rendered = template.safe_substitute(safe_data)
            logger.debug(f"Rendered template: {template_name}")
            return rendered
        except Exception as e:
            logger.error(f"Failed to render template {template_name}: {e}")
            raise

    def register_template(self, name: str, template: str) -> None:
        """
        Register a new template.

        Args:
            name: Template name
            template: Template content (string with $variable placeholders)
        """
        self.templates[name] = template

        # Save to file
        template_path = self.template_dir / f"{name}.template"
        try:
            with open(template_path, 'w', encoding='utf-8') as f:
                f.write(template)
            logger.info(f"Registered template: {name}")
        except Exception as e:
            logger.error(f"Failed to save template {name}: {e}")

    def _prepare_data(self, data: Dict[str, Any]) -> Dict[str, str]:
        """
        Prepare data for template rendering.

        Converts all values to strings and handles nested objects.

        Args:
            data: Input data dictionary

        Returns:
            Dict with string values
        """
        prepared = {}

        for key, value in data.items():
            if isinstance(value, (dict, list)):
                # Convert complex types to JSON strings
                prepared[key] = json.dumps(value, indent=2, default=str)
            elif value is None:
                prepared[key] = ""
            else:
                prepared[key] = str(value)

        return prepared

    def list_templates(self) -> list:
        """
        List all available templates.

        Returns:
            List of template names
        """
        return list(self.templates.keys())

    def get_template(self, name: str) -> Optional[str]:
        """
        Get template content by name.

        Args:
            name: Template name

        Returns:
            Template content or None if not found
        """
        return self.templates.get(name)

    def delete_template(self, name: str) -> bool:
        """
        Delete a template.

        Args:
            name: Template name

        Returns:
            bool: True if deleted, False if not found
        """
        if name not in self.templates:
            return False

        # Remove from memory
        del self.templates[name]

        # Remove file
        template_path = self.template_dir / f"{name}.template"
        if template_path.exists():
            template_path.unlink()

        logger.info(f"Deleted template: {name}")
        return True

    def create_default_templates(self) -> None:
        """Create some default templates."""
        # Simple text template
        self.register_template(
            "simple_text",
            """Document ID: $document_id
Type: $document_type
Pages: $total_pages

Content:
$content
"""
        )

        # Markdown template
        self.register_template(
            "markdown",
            """# Document: $document_id

**Type:** $document_type
**Pages:** $total_pages
**Confidence:** $confidence

## Content

$content
"""
        )

        # Email template
        self.register_template(
            "email",
            """Subject: OCR Results for Document $document_id

Dear User,

Your document has been processed successfully.

Document Type: $document_type
Total Pages: $total_pages
Average Confidence: $confidence

Please find the extracted content below:

$content

Best regards,
PaddleOCR Service
"""
        )

        logger.info("Created default templates")
