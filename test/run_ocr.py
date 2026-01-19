import os
import cv2
from paddleocr import PaddleOCR
from datetime import datetime
import numpy as np
from PIL import Image, ImageDraw, ImageFont

# Initialize PaddleOCR with new API
ocr = PaddleOCR(use_textline_orientation=True, lang='en')

def draw_ocr_box_txt(image, boxes, txts, scores):
    h, w = image.shape[:2]
    img_show = Image.fromarray(image)
    draw = ImageDraw.Draw(img_show)
    
    # Check if font exists, otherwise use default
    font_path = './PaddleOCR/doc/fonts/simfang.ttf'
    if not os.path.exists(font_path):
        font = ImageFont.load_default()
    else:
        font = ImageFont.truetype(font_path, 20)

    for idx, box in enumerate(boxes):
        color = (255, 0, 0)
        box = np.array(box).astype(np.int32).reshape((-1, 1, 2))
        cv2.polylines(image, [box], True, color, 2)
        
        # Draw text using PIL
        if scores is not None and scores[idx] < 0.5:
            continue
            
        text = txts[idx]
        draw.text((box[0][0][0], box[0][0][1] - 25), text, fill=(0, 0, 255), font=font)
        
    return cv2.cvtColor(np.array(img_show), cv2.COLOR_RGB2BGR)

def process_images(input_base_dir, output_base_dir):
    # Create a timestamped output directory
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    current_output_dir = os.path.join(output_base_dir, timestamp)
    
    if not os.path.exists(current_output_dir):
        os.makedirs(current_output_dir)
        print(f"Created output directory: {current_output_dir}")

    # Walk through the input directory
    for root, dirs, files in os.walk(input_base_dir):
        for file in files:
            if file.lower().endswith(('.png', '.jpg', '.jpeg', '.bmp', '.tiff')):
                image_path = os.path.join(root, file)
                
                # Determine relative path to maintain structure
                rel_path = os.path.relpath(root, input_base_dir)
                
                # Create corresponding output subdirectory
                output_subdir = os.path.join(current_output_dir, rel_path)
                if not os.path.exists(output_subdir):
                    os.makedirs(output_subdir)
                
                print(f"Processing: {image_path}")
                
                try:
                    # Run OCR using new predict API
                    result = ocr.predict(image_path)

                    if not result:
                        print(f"No text found in {file}")
                        continue

                    # Extract text and boxes from new API format (result is dict-like)
                    ocr_result = result[0]  # Get first result

                    # Access as dictionary keys
                    rec_texts = ocr_result.get('rec_texts', []) if isinstance(ocr_result, dict) else getattr(ocr_result, 'rec_texts', [])
                    if not rec_texts:
                        print(f"No text found in {file}")
                        continue

                    boxes = ocr_result.get('dt_polys', []) if isinstance(ocr_result, dict) else getattr(ocr_result, 'dt_polys', [])
                    txts = rec_texts
                    scores = ocr_result.get('rec_scores', []) if isinstance(ocr_result, dict) else getattr(ocr_result, 'rec_scores', [])

                    # Draw results on image
                    image = cv2.imread(image_path)
                    # Use custom draw function
                    im_show = draw_ocr_box_txt(image, boxes, txts, scores)
                    
                    # Save result image
                    output_image_path = os.path.join(output_subdir, f"ocr_{file}")
                    cv2.imwrite(output_image_path, im_show)
                    
                    # Save text to a .txt file
                    output_text_path = os.path.join(output_subdir, f"{os.path.splitext(file)[0]}.txt")
                    with open(output_text_path, 'w', encoding='utf-8') as f:
                        for i, text in enumerate(txts):
                            score = scores[i] if i < len(scores) else 0.0
                            f.write(f"{text}\t{score:.4f}\n")
                            
                    print(f"Saved results to: {output_subdir}")
                    
                except Exception as e:
                    print(f"Error processing {file}: {e}")

if __name__ == "__main__":
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))
    INPUT_DIR = os.path.join(BASE_DIR, 'input')
    OUTPUT_DIR = os.path.join(BASE_DIR, 'output')
    
    print("Starting PaddleOCR processing...")
    process_images(INPUT_DIR, OUTPUT_DIR)
    print("Processing complete.")
