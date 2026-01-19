"""
Pytest configuration and shared fixtures.

This module provides common test fixtures and configuration for all tests.
"""

import sys
from pathlib import Path

import pytest

# Add src directory to Python path
project_root = Path(__file__).parent.parent
src_path = project_root / "src"
if str(src_path) not in sys.path:
    sys.path.insert(0, str(src_path))


def pytest_configure(config):
    """Configure pytest with custom markers."""
    config.addinivalue_line(
        "markers",
        "integration: mark test as integration test (requires PaddleOCR)"
    )
    config.addinivalue_line(
        "markers",
        "slow: mark test as slow running"
    )
    config.addinivalue_line(
        "markers",
        "gpu: mark test as requiring GPU"
    )


@pytest.fixture(scope="session")
def project_root_path() -> Path:
    """Get project root directory."""
    return Path(__file__).parent.parent


@pytest.fixture(scope="session")
def test_data_dir(project_root_path: Path) -> Path:
    """Get test data directory."""
    data_dir = project_root_path / "test" / "input" / "invoices"
    return data_dir


@pytest.fixture
def mock_logger():
    """Mock logger for testing."""
    from unittest.mock import MagicMock
    return MagicMock()
