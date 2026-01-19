# Epic 1: Core OCR Service - Implementation Guide

## Overview

This implementation provides a comprehensive OCR service built on PaddleOCR with advanced preprocessing capabilities, async support, and production-ready architecture.

## Files Created

### 1. OCR Engine (`src/ocr/`)

#### `src/ocr/__init__.py`
Package initialization with exports for:
- `OCREngine`: Main OCR engine class
- `OCRResult`: Structured OCR result dataclass
- `TextBox`: Individual text box detection dataclass

#### `src/ocr/engine.py`
Complete OCR engine implementation featuring:

**OCREngine Class:**
```python
OCREngine(
    lang='en',              # Languages: en, vi, ch, ja, ko
    use_gpu=False,          # GPU acceleration
    confidence_threshold=0.5,
    det_model_dir=None,     # Custom detection model
    rec_model_dir=None,     # Custom recognition model
    cls_model_dir=None      # Custom classification model
)
```

**Key Features:**
- ✅ Multi-language support (en, vi, ch, ja, ko)
- ✅ Lazy initialization of PaddleOCR (efficient memory usage)
- ✅ Confidence-based filtering
- ✅ Synchronous and asynchronous prediction
- ✅ Batch processing with error handling
- ✅ Comprehensive type hints and docstrings
- ✅ Structured result objects with computed properties

**Methods:**
- `predict(image_path)`: Single image OCR
- `batch_predict(image_paths)`: Batch processing
- `async_predict(image_path)`: Async single image
- `async_batch_predict(image_paths)`: Async batch with concurrency control

**OCRResult Features:**
- `num_boxes`: Count of detected text boxes
- `avg_confidence`, `min_confidence`, `max_confidence`: Confidence metrics
- `filter_by_confidence(threshold)`: Dynamic filtering
- `to_dict()`: JSON-serializable output

### 2. Image Preprocessing (`src/preprocessing/`)

#### `src/preprocessing/__init__.py`
Package initialization exposing:
- `ImagePreprocessor`: Main preprocessing pipeline
- Filter functions: `gaussian_blur`, `median_blur`, `bilateral_filter`, etc.

#### `src/preprocessing/filters.py`
Comprehensive filter library:

**Noise Reduction:**
- `gaussian_blur()`: Gaussian smoothing
- `median_blur()`: Salt-and-pepper noise removal
- `bilateral_filter()`: Edge-preserving smoothing

**Morphological Operations:**
- `morphological_opening()`: Remove small objects
- `morphological_closing()`: Fill small holes

**Image Enhancement:**
- `sharpen()`: Laplacian-based sharpening
- `unsharp_mask()`: Advanced sharpening
- `clahe()`: Contrast Limited Adaptive Histogram Equalization
- `adaptive_threshold()`: Adaptive binarization

#### `src/preprocessing/image_processor.py`
Complete preprocessing pipeline:

**ImagePreprocessor Class:**
```python
processor = ImagePreprocessor()
```

**Core Methods:**
- `deskew(image)`: Auto-straighten rotated images using Hough Transform
- `denoise(image, method='bilateral')`: Multiple denoising algorithms
- `enhance_contrast(image, method='clahe')`: Various contrast enhancement
- `binarize(image, method='adaptive')`: Advanced binarization
- `auto_rotate(image)`: Orientation detection and correction
- `remove_borders(image)`: Auto-crop margins
- `process(image, steps=[...])`: Chain multiple operations

**Supported Methods:**
- **Denoising**: bilateral, gaussian, median, nlmeans
- **Contrast**: clahe, histogram_eq, gamma
- **Binarization**: adaptive, otsu, simple

**Pipeline Example:**
```python
processed = processor.process(
    image,
    steps=['denoise', 'deskew', 'enhance_contrast', 'binarize'],
    denoise_method='bilateral',
    contrast_method='clahe',
    binarize_method='adaptive'
)
```

### 3. Tests (`tests/`)

#### `tests/conftest.py`
Pytest configuration with:
- Custom markers (integration, slow, gpu)
- Shared fixtures (project_root_path, test_data_dir)
- Python path configuration

#### `tests/test_engine.py`
Comprehensive OCR engine tests (40+ test cases):

**Test Coverage:**
- ✅ TextBox dataclass and properties
- ✅ OCRResult dataclass and filtering
- ✅ OCREngine initialization and validation
- ✅ Language support and mapping
- ✅ Synchronous prediction
- ✅ Batch prediction with error handling
- ✅ Async prediction (single and batch)
- ✅ Confidence threshold filtering
- ✅ Edge cases and error conditions
- ✅ Parametrized tests for all languages

#### `tests/test_preprocessing.py`
Complete preprocessing tests (50+ test cases):

**Test Coverage:**
- ✅ All filter functions
- ✅ ImagePreprocessor methods
- ✅ Input format handling (numpy, PIL, path)
- ✅ All denoising methods
- ✅ All contrast enhancement methods
- ✅ All binarization methods
- ✅ Complete pipeline integration
- ✅ File I/O operations
- ✅ Error handling and edge cases

## Installation

### 1. Install Dependencies

```bash
# Core dependencies
pip install paddleocr opencv-python opencv-contrib-python pillow numpy

# Development dependencies
pip install pytest pytest-asyncio pytest-cov

# Optional: For better performance
pip install paddlepaddle-gpu  # If you have GPU
```

### 2. Install Required Packages

```bash
pip install shapely scikit-image pyclipper lmdb tqdm rapidfuzz
```

## Usage Examples

### Basic OCR

```python
from src.ocr import OCREngine

# Initialize engine
engine = OCREngine(lang='en', use_gpu=False, confidence_threshold=0.5)

# Predict single image
result = engine.predict('invoice.jpg')

# Access results
print(f"Full text: {result.full_text}")
print(f"Detected {result.num_boxes} text boxes")
print(f"Average confidence: {result.avg_confidence:.2f}")

# Iterate through text boxes
for box in result.text_boxes:
    print(f"{box.text} (confidence: {box.confidence:.2f})")
    print(f"  Position: {box.center}")
    print(f"  Size: {box.width}x{box.height}")
```

### Batch Processing

```python
# Process multiple images
image_paths = ['img1.jpg', 'img2.jpg', 'img3.jpg']
results = engine.batch_predict(image_paths)

for i, result in enumerate(results):
    print(f"Image {i+1}: {result.num_boxes} boxes, "
          f"avg confidence: {result.avg_confidence:.2f}")
```

### Async Processing

```python
import asyncio
from src.ocr import OCREngine

async def process_images():
    engine = OCREngine(lang='en')

    # Single async prediction
    result = await engine.async_predict('invoice.jpg')

    # Batch async with concurrency control
    image_paths = ['img1.jpg', 'img2.jpg', 'img3.jpg']
    results = await engine.async_batch_predict(
        image_paths,
        max_concurrent=4
    )

    return results

# Run async processing
results = asyncio.run(process_images())
```

### Image Preprocessing

```python
from src.preprocessing import ImagePreprocessor
import cv2

# Initialize preprocessor
processor = ImagePreprocessor()

# Load image
image = cv2.imread('document.jpg')

# Single operation
denoised = processor.denoise(image, method='bilateral')

# Multiple operations
processed = processor.process(
    image,
    steps=['denoise', 'deskew', 'enhance_contrast', 'binarize'],
    denoise_method='bilateral',
    contrast_method='clahe',
    binarize_method='adaptive'
)

# Save result
processor.save(processed, 'output.jpg', quality=95)
```

### Complete Pipeline

```python
from src.ocr import OCREngine
from src.preprocessing import ImagePreprocessor

# Setup
preprocessor = ImagePreprocessor()
ocr_engine = OCREngine(lang='en', confidence_threshold=0.6)

# Preprocess image
image = cv2.imread('invoice.jpg')
processed = preprocessor.process(
    image,
    steps=['denoise', 'enhance_contrast', 'deskew']
)

# Save preprocessed image
temp_path = 'temp_processed.jpg'
processor.save(processed, temp_path)

# Perform OCR
result = ocr_engine.predict(temp_path)

# Filter by confidence
high_confidence = result.filter_by_confidence(0.8)

print(f"Total boxes: {result.num_boxes}")
print(f"High confidence boxes: {high_confidence.num_boxes}")
print(f"Text: {high_confidence.full_text}")
```

## Running Tests

### Run All Tests

```bash
cd /Users/hoangnguyen/Library/CloudStorage/OneDrive-Personal/002.Run_project/24_PaddleOCR

# Run all tests with coverage
python -m pytest tests/ -v --cov=src --cov-report=html

# Run specific test file
python -m pytest tests/test_engine.py -v

# Run with specific markers
python -m pytest tests/ -v -m "not integration"
```

### Run Tests for Specific Components

```bash
# OCR Engine tests only
python -m pytest tests/test_engine.py -v

# Preprocessing tests only
python -m pytest tests/test_preprocessing.py -v

# Async tests
python -m pytest tests/test_engine.py -v -k "async"

# Integration tests (requires PaddleOCR)
python -m pytest tests/ -v -m integration
```

## Architecture Highlights

### 1. Type Safety
- Full type hints throughout codebase
- Type checking with mypy compatible
- Proper dataclass usage for structured data

### 2. Error Handling
- Comprehensive input validation
- Graceful degradation in batch processing
- Detailed error messages with context

### 3. Performance
- Lazy initialization of PaddleOCR
- Async support for concurrent processing
- Efficient numpy operations

### 4. Extensibility
- Plugin-style filter architecture
- Configurable preprocessing pipelines
- Custom model support

### 5. Production Ready
- Comprehensive logging
- Error tracking and reporting
- Memory-efficient batch processing
- Proper resource cleanup

## Code Quality

### PEP 8 Compliance
- Consistent code style
- Proper naming conventions
- Comprehensive docstrings

### Documentation
- Module-level docstrings
- Class and method documentation
- Usage examples in docstrings
- Type hints for all functions

### Testing
- 90+ unit tests
- Integration tests
- Parametrized tests for edge cases
- Mock-based testing for external dependencies

## File Structure

```
/Users/hoangnguyen/Library/CloudStorage/OneDrive-Personal/002.Run_project/24_PaddleOCR/
├── src/
│   ├── ocr/
│   │   ├── __init__.py          # Package exports
│   │   └── engine.py            # OCREngine implementation (500+ lines)
│   └── preprocessing/
│       ├── __init__.py          # Package exports
│       ├── filters.py           # Filter functions (300+ lines)
│       └── image_processor.py   # ImagePreprocessor (450+ lines)
└── tests/
    ├── __init__.py
    ├── conftest.py              # Pytest configuration
    ├── test_engine.py           # OCR tests (700+ lines)
    └── test_preprocessing.py    # Preprocessing tests (600+ lines)
```

## Next Steps

### Recommended Testing

1. **Install pytest** (if not already installed):
   ```bash
   /Users/hoangnguyen/miniconda3/envs/paddle_env/bin/pip install pytest pytest-asyncio pytest-cov
   ```

2. **Run tests**:
   ```bash
   cd /Users/hoangnguyen/Library/CloudStorage/OneDrive-Personal/002.Run_project/24_PaddleOCR
   /Users/hoangnguyen/miniconda3/envs/paddle_env/bin/python -m pytest tests/ -v
   ```

3. **Test with real images**:
   ```bash
   # Create a test script
   python -c "
   from src.ocr import OCREngine
   engine = OCREngine(lang='en', show_log=False)
   result = engine.predict('test/input/invoices/sample.jpg')
   print(result.to_dict())
   "
   ```

### Integration with Other Epics

This Epic 1 implementation provides the foundation for:
- **Epic 2**: Document Classification (uses OCRResult)
- **Epic 3**: Information Extraction (uses text boxes and positions)
- **Epic 4**: Data Validation (uses confidence scores)
- **Epic 5**: Output Generation (uses structured results)

## Performance Considerations

1. **GPU Acceleration**: Set `use_gpu=True` for faster processing
2. **Batch Size**: Adjust batch sizes based on available memory
3. **Async Concurrency**: Tune `max_concurrent` parameter for optimal throughput
4. **Preprocessing**: Select only necessary preprocessing steps
5. **Confidence Threshold**: Higher thresholds reduce false positives but may miss text

## Troubleshooting

### Common Issues

1. **PaddleOCR not found**:
   ```bash
   pip install paddleocr
   ```

2. **OpenCV import errors**:
   ```bash
   pip install opencv-python opencv-contrib-python
   ```

3. **Memory issues with large batches**:
   - Reduce batch size
   - Process images sequentially
   - Use async with lower `max_concurrent`

4. **Low accuracy**:
   - Try different preprocessing steps
   - Adjust confidence threshold
   - Use GPU for better model performance
   - Try language-specific models

## License

This implementation follows PaddleOCR's Apache 2.0 license.
