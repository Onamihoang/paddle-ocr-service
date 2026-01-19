"""
Quick Start - Simple OCR Example

This is a minimal example to get started with the OCR engine.
"""

import sys
from pathlib import Path

# Add src to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root / "src"))


def simple_ocr_example():
    """Simple OCR example."""
    from ocr import OCREngine

    # Initialize OCR engine
    engine = OCREngine(
        lang='en',           # Language: en, vi, ch, ja, ko
        use_gpu=False,       # Set to True for GPU acceleration
        confidence_threshold=0.5
    )

    # Predict on single image
    result = engine.predict('path/to/your/image.jpg')

    # Print results
    print(f"Detected {result.num_boxes} text boxes")
    print(f"Average confidence: {result.avg_confidence:.2f}")
    print(f"\nFull text:\n{result.full_text}")

    # Print individual text boxes
    for i, box in enumerate(result.text_boxes, 1):
        print(f"\nBox {i}:")
        print(f"  Text: {box.text}")
        print(f"  Confidence: {box.confidence:.2f}")
        print(f"  Position: {box.center}")


def simple_preprocessing_example():
    """Simple preprocessing example."""
    from preprocessing import ImagePreprocessor
    import cv2

    # Initialize preprocessor
    processor = ImagePreprocessor()

    # Load image
    image = cv2.imread('path/to/your/image.jpg')

    # Apply preprocessing pipeline
    processed = processor.process(
        image,
        steps=['denoise', 'enhance_contrast', 'binarize']
    )

    # Save result
    processor.save(processed, 'output/processed.jpg')
    print("Processed image saved to: output/processed.jpg")


def complete_pipeline_example():
    """Complete pipeline with preprocessing and OCR."""
    from ocr import OCREngine
    from preprocessing import ImagePreprocessor
    import cv2

    # Initialize components
    preprocessor = ImagePreprocessor()
    ocr_engine = OCREngine(lang='en', confidence_threshold=0.6)

    # Load and preprocess image
    image = cv2.imread('path/to/your/image.jpg')
    processed = preprocessor.process(
        image,
        steps=['denoise', 'enhance_contrast', 'deskew']
    )

    # Save preprocessed image
    temp_path = 'temp_processed.jpg'
    preprocessor.save(processed, temp_path)

    # Perform OCR
    result = ocr_engine.predict(temp_path)

    # Filter results by confidence
    high_confidence = result.filter_by_confidence(0.8)

    print(f"Total boxes: {result.num_boxes}")
    print(f"High confidence boxes: {high_confidence.num_boxes}")
    print(f"Text: {high_confidence.full_text}")


if __name__ == "__main__":
    print("OCR Quick Start Examples")
    print("=" * 50)
    print("\nChoose an example to run:")
    print("1. Simple OCR")
    print("2. Simple Preprocessing")
    print("3. Complete Pipeline")
    print("\nNote: Update image paths in the code before running")
    print("=" * 50)

    # Uncomment the example you want to run:
    # simple_ocr_example()
    # simple_preprocessing_example()
    # complete_pipeline_example()
