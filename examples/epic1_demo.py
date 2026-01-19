"""
Epic 1: Core OCR Service - Demo Script

This script demonstrates all the features implemented in Epic 1:
- OCR Engine with multi-language support
- Image preprocessing pipeline
- Batch processing
- Async operations
- Result filtering and analysis
"""

import asyncio
import json
import sys
from pathlib import Path

import cv2
import numpy as np

# Add src to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root / "src"))

from ocr import OCREngine, OCRResult, TextBox
from preprocessing import ImagePreprocessor


def demo_basic_ocr():
    """Demonstrate basic OCR functionality."""
    print("\n" + "="*70)
    print("DEMO 1: Basic OCR")
    print("="*70)

    try:
        # Initialize OCR engine
        engine = OCREngine(
            lang='en',
            use_gpu=False,
            confidence_threshold=0.5,
            show_log=False
        )
        print(f"✓ Initialized: {engine}")

        # Check if test images exist
        test_dir = project_root / "test" / "input" / "invoices"
        if not test_dir.exists():
            print(f"✗ Test directory not found: {test_dir}")
            print("  Skipping OCR demo (no test images)")
            return

        # Find first image
        image_files = list(test_dir.glob("*.jpg")) + list(test_dir.glob("*.png"))
        if not image_files:
            print(f"✗ No images found in: {test_dir}")
            print("  Skipping OCR demo")
            return

        test_image = image_files[0]
        print(f"✓ Using test image: {test_image.name}")

        # Perform OCR
        print("\nPerforming OCR...")
        result = engine.predict(test_image)

        # Display results
        print(f"\nResults:")
        print(f"  • Number of text boxes: {result.num_boxes}")
        print(f"  • Average confidence: {result.avg_confidence:.2f}")
        print(f"  • Min confidence: {result.min_confidence:.2f}")
        print(f"  • Max confidence: {result.max_confidence:.2f}")
        print(f"  • Processing time: {result.processing_time:.2f}s")
        print(f"\nFull text:\n{'-'*70}")
        print(result.full_text[:500] if len(result.full_text) > 500 else result.full_text)
        print('-'*70)

        # Show top 5 text boxes
        if result.text_boxes:
            print("\nTop 5 Text Boxes:")
            for i, box in enumerate(result.text_boxes[:5], 1):
                print(f"  {i}. '{box.text}'")
                print(f"     Confidence: {box.confidence:.2f}")
                print(f"     Position: {box.center}")
                print(f"     Size: {box.width:.0f}x{box.height:.0f}")

        # Filter by confidence
        high_confidence = result.filter_by_confidence(0.8)
        print(f"\nHigh confidence (≥0.8) boxes: {high_confidence.num_boxes}")

        # Export to JSON
        print("\n✓ OCR demo completed successfully")

    except ImportError as e:
        print(f"✗ PaddleOCR not installed: {e}")
        print("  Install with: pip install paddleocr")
    except Exception as e:
        print(f"✗ Error during OCR: {e}")


def demo_preprocessing():
    """Demonstrate image preprocessing."""
    print("\n" + "="*70)
    print("DEMO 2: Image Preprocessing")
    print("="*70)

    # Create sample image
    print("\nCreating sample image...")
    image = np.ones((200, 400, 3), dtype=np.uint8) * 255

    # Add some "text-like" patterns
    cv2.rectangle(image, (50, 50), (350, 80), (50, 50, 50), -1)
    cv2.rectangle(image, (50, 100), (300, 130), (50, 50, 50), -1)
    cv2.rectangle(image, (50, 150), (320, 180), (50, 50, 50), -1)

    # Add some noise
    noise = np.random.randint(0, 50, image.shape, dtype=np.uint8)
    image = cv2.addWeighted(image, 0.9, noise, 0.1, 0)

    print("✓ Created sample image (200x400)")

    # Initialize preprocessor
    processor = ImagePreprocessor()
    print(f"✓ Initialized: {processor}")

    # Demonstrate individual operations
    print("\nApplying individual preprocessing steps:")

    # 1. Denoise
    print("  1. Denoising (bilateral filter)...")
    denoised = processor.denoise(image, method='bilateral')
    print(f"     ✓ Denoised: {denoised.shape}")

    # 2. Enhance contrast
    print("  2. Enhancing contrast (CLAHE)...")
    enhanced = processor.enhance_contrast(denoised, method='clahe')
    print(f"     ✓ Enhanced: {enhanced.shape}")

    # 3. Binarize
    print("  3. Binarizing (adaptive threshold)...")
    binary = processor.binarize(enhanced, method='adaptive')
    print(f"     ✓ Binarized: {binary.shape}")
    print(f"     Unique values: {np.unique(binary)}")

    # Complete pipeline
    print("\nApplying complete preprocessing pipeline:")
    steps = ['denoise', 'enhance_contrast', 'binarize']
    processed = processor.process(
        image,
        steps=steps,
        denoise_method='bilateral',
        contrast_method='clahe',
        binarize_method='adaptive'
    )
    print(f"✓ Pipeline completed: {processed.shape}")

    # Save results
    output_dir = project_root / "output" / "epic1_demo"
    output_dir.mkdir(parents=True, exist_ok=True)

    processor.save(image, output_dir / "1_original.jpg")
    processor.save(denoised, output_dir / "2_denoised.jpg")
    processor.save(enhanced, output_dir / "3_enhanced.jpg")
    processor.save(binary, output_dir / "4_binary.jpg")
    processor.save(processed, output_dir / "5_pipeline.jpg")

    print(f"\n✓ Saved results to: {output_dir}")
    print("✓ Preprocessing demo completed successfully")


def demo_batch_processing():
    """Demonstrate batch OCR processing."""
    print("\n" + "="*70)
    print("DEMO 3: Batch Processing")
    print("="*70)

    try:
        # Initialize engine
        engine = OCREngine(lang='en', use_gpu=False, show_log=False)
        print(f"✓ Initialized: {engine}")

        # Check for test images
        test_dir = project_root / "test" / "input" / "invoices"
        if not test_dir.exists():
            print(f"✗ Test directory not found: {test_dir}")
            print("  Skipping batch demo")
            return

        # Get multiple images
        image_files = list(test_dir.glob("*.jpg"))[:3]  # Limit to 3 images
        if len(image_files) < 2:
            print(f"✗ Need at least 2 images for batch demo")
            print("  Skipping batch demo")
            return

        print(f"✓ Found {len(image_files)} images for batch processing")

        # Batch process
        print("\nProcessing batch...")
        results = engine.batch_predict(image_files)

        # Display results
        print(f"\nBatch Results:")
        print(f"{'#':<4} {'Filename':<30} {'Boxes':<8} {'Avg Conf':<10} {'Time':<8}")
        print("-"*70)

        for i, (path, result) in enumerate(zip(image_files, results), 1):
            print(
                f"{i:<4} {path.name:<30} {result.num_boxes:<8} "
                f"{result.avg_confidence:.2f}{'':>6} {result.processing_time:.2f}s"
            )

        total_boxes = sum(r.num_boxes for r in results)
        total_time = sum(r.processing_time for r in results)
        avg_confidence = sum(r.avg_confidence for r in results) / len(results) if results else 0

        print("-"*70)
        print(f"Total: {len(results)} images, {total_boxes} boxes, "
              f"avg confidence: {avg_confidence:.2f}, "
              f"total time: {total_time:.2f}s")

        print("\n✓ Batch processing demo completed successfully")

    except ImportError:
        print("✗ PaddleOCR not installed")
    except Exception as e:
        print(f"✗ Error during batch processing: {e}")


async def demo_async_processing():
    """Demonstrate async OCR processing."""
    print("\n" + "="*70)
    print("DEMO 4: Async Processing")
    print("="*70)

    try:
        # Initialize engine
        engine = OCREngine(lang='en', use_gpu=False, show_log=False)
        print(f"✓ Initialized: {engine}")

        # Check for test images
        test_dir = project_root / "test" / "input" / "invoices"
        if not test_dir.exists():
            print(f"✗ Test directory not found: {test_dir}")
            print("  Skipping async demo")
            return

        # Get images
        image_files = list(test_dir.glob("*.jpg"))[:3]
        if not image_files:
            print(f"✗ No images found")
            print("  Skipping async demo")
            return

        print(f"✓ Found {len(image_files)} images for async processing")

        # Single async prediction
        print("\nAsync single prediction...")
        result = await engine.async_predict(image_files[0])
        print(f"✓ Detected {result.num_boxes} boxes in {result.processing_time:.2f}s")

        # Async batch with concurrency control
        print(f"\nAsync batch prediction (max_concurrent=2)...")
        results = await engine.async_batch_predict(
            image_files,
            max_concurrent=2
        )

        print(f"✓ Processed {len(results)} images asynchronously")

        # Display results
        for i, (path, result) in enumerate(zip(image_files, results), 1):
            print(f"  {i}. {path.name}: {result.num_boxes} boxes "
                  f"(confidence: {result.avg_confidence:.2f})")

        print("\n✓ Async processing demo completed successfully")

    except ImportError:
        print("✗ PaddleOCR not installed")
    except Exception as e:
        print(f"✗ Error during async processing: {e}")


def demo_complete_pipeline():
    """Demonstrate complete OCR pipeline with preprocessing."""
    print("\n" + "="*70)
    print("DEMO 5: Complete Pipeline (Preprocessing + OCR)")
    print("="*70)

    try:
        # Initialize components
        preprocessor = ImagePreprocessor()
        engine = OCREngine(lang='en', use_gpu=False, show_log=False)
        print("✓ Initialized preprocessor and OCR engine")

        # Check for test images
        test_dir = project_root / "test" / "input" / "invoices"
        if not test_dir.exists():
            print(f"✗ Test directory not found: {test_dir}")
            print("  Skipping complete pipeline demo")
            return

        image_files = list(test_dir.glob("*.jpg"))
        if not image_files:
            print(f"✗ No images found")
            print("  Skipping complete pipeline demo")
            return

        test_image = image_files[0]
        print(f"✓ Using test image: {test_image.name}")

        # Load image
        image = cv2.imread(str(test_image))
        print(f"✓ Loaded image: {image.shape}")

        # Preprocess
        print("\nPreprocessing image...")
        processed = preprocessor.process(
            image,
            steps=['denoise', 'enhance_contrast'],
            denoise_method='bilateral',
            contrast_method='clahe'
        )
        print(f"✓ Preprocessed: {processed.shape}")

        # Save preprocessed image
        output_dir = project_root / "output" / "epic1_demo"
        output_dir.mkdir(parents=True, exist_ok=True)
        temp_path = output_dir / "preprocessed.jpg"
        preprocessor.save(processed, temp_path)
        print(f"✓ Saved preprocessed image: {temp_path.name}")

        # OCR on original
        print("\nOCR on original image...")
        result_original = engine.predict(test_image)
        print(f"✓ Original: {result_original.num_boxes} boxes, "
              f"avg confidence: {result_original.avg_confidence:.2f}")

        # OCR on preprocessed
        print("\nOCR on preprocessed image...")
        result_preprocessed = engine.predict(temp_path)
        print(f"✓ Preprocessed: {result_preprocessed.num_boxes} boxes, "
              f"avg confidence: {result_preprocessed.avg_confidence:.2f}")

        # Compare results
        print("\nComparison:")
        print(f"  Original:     {result_original.num_boxes} boxes, "
              f"confidence: {result_original.avg_confidence:.2f}")
        print(f"  Preprocessed: {result_preprocessed.num_boxes} boxes, "
              f"confidence: {result_preprocessed.avg_confidence:.2f}")

        improvement = result_preprocessed.avg_confidence - result_original.avg_confidence
        if improvement > 0:
            print(f"  → Improvement: +{improvement:.2f} confidence")
        else:
            print(f"  → Change: {improvement:.2f} confidence")

        # Save results as JSON
        results_path = output_dir / "results.json"
        with open(results_path, 'w') as f:
            json.dump({
                'original': result_original.to_dict(),
                'preprocessed': result_preprocessed.to_dict()
            }, f, indent=2)
        print(f"\n✓ Saved results to: {results_path}")

        print("\n✓ Complete pipeline demo completed successfully")

    except ImportError:
        print("✗ PaddleOCR not installed")
    except Exception as e:
        print(f"✗ Error during complete pipeline: {e}")


def main():
    """Run all demos."""
    print("\n" + "="*70)
    print("EPIC 1: CORE OCR SERVICE - DEMONSTRATION")
    print("="*70)
    print("\nThis demo showcases all features implemented in Epic 1:")
    print("  1. Basic OCR with PaddleOCR")
    print("  2. Image preprocessing pipeline")
    print("  3. Batch processing")
    print("  4. Async operations")
    print("  5. Complete pipeline (preprocessing + OCR)")

    # Run demos
    demo_basic_ocr()
    demo_preprocessing()
    demo_batch_processing()

    # Run async demo
    print("\nRunning async demo...")
    asyncio.run(demo_async_processing())

    demo_complete_pipeline()

    # Summary
    print("\n" + "="*70)
    print("DEMO SUMMARY")
    print("="*70)
    print("\n✓ All demos completed!")
    print("\nImplemented Features:")
    print("  ✓ Multi-language OCR (en, vi, ch, ja, ko)")
    print("  ✓ Confidence-based filtering")
    print("  ✓ Structured results with TextBox and OCRResult")
    print("  ✓ Comprehensive image preprocessing")
    print("  ✓ Batch processing with error handling")
    print("  ✓ Async support with concurrency control")
    print("  ✓ Complete preprocessing pipeline")
    print("  ✓ File I/O operations")
    print("\nOutput files saved to: output/epic1_demo/")
    print("\nFor more information, see: EPIC1_README.md")
    print("="*70 + "\n")


if __name__ == "__main__":
    main()
