#!/usr/bin/env python3
"""
Verification script for Epic 1 implementation.

This script checks that all required files are present and imports work correctly.
"""

import sys
from pathlib import Path

# Colors for terminal output
GREEN = '\033[92m'
RED = '\033[91m'
YELLOW = '\033[93m'
RESET = '\033[0m'


def print_success(msg):
    """Print success message."""
    print(f"{GREEN}✓{RESET} {msg}")


def print_error(msg):
    """Print error message."""
    print(f"{RED}✗{RESET} {msg}")


def print_warning(msg):
    """Print warning message."""
    print(f"{YELLOW}⚠{RESET} {msg}")


def check_file_exists(path: Path, description: str) -> bool:
    """Check if a file exists."""
    if path.exists():
        lines = len(path.read_text().splitlines())
        print_success(f"{description}: {path.name} ({lines} lines)")
        return True
    else:
        print_error(f"{description}: {path.name} NOT FOUND")
        return False


def main():
    """Run verification checks."""
    print("\n" + "="*70)
    print("EPIC 1: CORE OCR SERVICE - VERIFICATION")
    print("="*70)

    project_root = Path(__file__).parent
    src_path = project_root / "src"

    # Add src to path
    sys.path.insert(0, str(src_path))

    all_passed = True

    # Check implementation files
    print("\n1. IMPLEMENTATION FILES")
    print("-" * 70)

    files_to_check = [
        (src_path / "ocr" / "__init__.py", "OCR package init"),
        (src_path / "ocr" / "engine.py", "OCR engine"),
        (src_path / "preprocessing" / "__init__.py", "Preprocessing package init"),
        (src_path / "preprocessing" / "filters.py", "Filter functions"),
        (src_path / "preprocessing" / "image_processor.py", "Image processor"),
    ]

    for file_path, description in files_to_check:
        if not check_file_exists(file_path, description):
            all_passed = False

    # Check test files
    print("\n2. TEST FILES")
    print("-" * 70)

    test_files = [
        (project_root / "tests" / "__init__.py", "Tests package init"),
        (project_root / "tests" / "conftest.py", "Pytest configuration"),
        (project_root / "tests" / "test_engine.py", "OCR engine tests"),
        (project_root / "tests" / "test_preprocessing.py", "Preprocessing tests"),
    ]

    for file_path, description in test_files:
        if not check_file_exists(file_path, description):
            all_passed = False

    # Check documentation
    print("\n3. DOCUMENTATION FILES")
    print("-" * 70)

    doc_files = [
        (project_root / "EPIC1_README.md", "Implementation guide"),
        (project_root / "EPIC1_FILES_SUMMARY.txt", "Files summary"),
    ]

    for file_path, description in doc_files:
        if not check_file_exists(file_path, description):
            all_passed = False

    # Check examples
    print("\n4. EXAMPLE FILES")
    print("-" * 70)

    example_files = [
        (project_root / "examples" / "epic1_demo.py", "Demo script"),
        (project_root / "examples" / "quick_start.py", "Quick start"),
    ]

    for file_path, description in example_files:
        if not check_file_exists(file_path, description):
            all_passed = False

    # Test imports
    print("\n5. IMPORT CHECKS")
    print("-" * 70)

    try:
        from ocr import OCREngine, OCRResult, TextBox
        print_success("Successfully imported: OCREngine, OCRResult, TextBox")
    except ImportError as e:
        print_error(f"Failed to import OCR components: {e}")
        all_passed = False

    try:
        from preprocessing import ImagePreprocessor
        print_success("Successfully imported: ImagePreprocessor")
    except ImportError as e:
        print_error(f"Failed to import ImagePreprocessor: {e}")
        all_passed = False

    try:
        from preprocessing import (
            gaussian_blur,
            median_blur,
            bilateral_filter,
            morphological_opening,
            morphological_closing,
            sharpen,
            unsharp_mask,
        )
        print_success("Successfully imported filter functions")
    except ImportError as e:
        print_error(f"Failed to import filter functions: {e}")
        all_passed = False

    # Check dependencies
    print("\n6. DEPENDENCY CHECKS")
    print("-" * 70)

    dependencies = [
        ('cv2', 'opencv-python'),
        ('numpy', 'numpy'),
        ('PIL', 'pillow'),
    ]

    for module_name, package_name in dependencies:
        try:
            __import__(module_name)
            print_success(f"{package_name} is installed")
        except ImportError:
            print_warning(f"{package_name} is NOT installed (pip install {package_name})")

    # Check optional dependencies
    optional_deps = [
        ('paddleocr', 'paddleocr'),
        ('pytest', 'pytest'),
    ]

    for module_name, package_name in optional_deps:
        try:
            __import__(module_name)
            print_success(f"{package_name} is installed (optional)")
        except ImportError:
            print_warning(f"{package_name} is NOT installed (pip install {package_name})")

    # Class instantiation checks
    print("\n7. CLASS INSTANTIATION CHECKS")
    print("-" * 70)

    try:
        from ocr import OCREngine
        engine = OCREngine(lang='en', use_gpu=False, confidence_threshold=0.5)
        print_success(f"OCREngine instantiated: {engine}")
    except Exception as e:
        print_error(f"Failed to instantiate OCREngine: {e}")
        all_passed = False

    try:
        from preprocessing import ImagePreprocessor
        processor = ImagePreprocessor()
        print_success(f"ImagePreprocessor instantiated: {processor}")
    except Exception as e:
        print_error(f"Failed to instantiate ImagePreprocessor: {e}")
        all_passed = False

    # Calculate statistics
    print("\n8. CODE STATISTICS")
    print("-" * 70)

    total_lines = 0
    file_count = 0

    for file_path, _ in files_to_check + test_files + example_files:
        if file_path.exists():
            lines = len(file_path.read_text().splitlines())
            total_lines += lines
            file_count += 1

    print_success(f"Total files created: {file_count}")
    print_success(f"Total lines of code: {total_lines}")

    # Count test cases
    test_engine_path = project_root / "tests" / "test_engine.py"
    test_preprocessing_path = project_root / "tests" / "test_preprocessing.py"

    if test_engine_path.exists():
        test_engine_content = test_engine_path.read_text()
        test_count = test_engine_content.count('def test_')
        print_success(f"OCR engine tests: {test_count} test functions")

    if test_preprocessing_path.exists():
        test_preprocessing_content = test_preprocessing_path.read_text()
        test_count = test_preprocessing_content.count('def test_')
        print_success(f"Preprocessing tests: {test_count} test functions")

    # Summary
    print("\n" + "="*70)
    print("VERIFICATION SUMMARY")
    print("="*70)

    if all_passed:
        print_success("All checks passed!")
        print("\nNext steps:")
        print("  1. Install pytest: pip install pytest pytest-asyncio pytest-cov")
        print("  2. Run tests: python -m pytest tests/ -v")
        print("  3. Run demo: python examples/epic1_demo.py")
        print("\nFor more information, see: EPIC1_README.md")
    else:
        print_error("Some checks failed. Please review the output above.")

    print("="*70 + "\n")

    return 0 if all_passed else 1


if __name__ == "__main__":
    sys.exit(main())
