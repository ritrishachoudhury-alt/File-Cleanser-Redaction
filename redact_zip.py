
import re
from pathlib import Path
import cv2
import numpy as np
import pytesseract
import fitz  # PyMuPDF
from PIL import Image

# --------- CONFIG ---------
input_folder = Path("input_files")
output_folder = Path("output_files")
logo_template_path = Path("logo_template.png")  # your prepared logo template
output_folder.mkdir(exist_ok=True)

# Path to Tesseract OCR on Windows
pytesseract.pytesseract.tesseract_cmd = r"C:\Program Files\Tesseract-OCR\tesseract.exe"

# --------- TEXT REDACTION ---------
def redact_text(text):
    text = re.sub(r'\b[\w\.-]+@[\w\.-]+\.\w+\b', "[REDACTED_EMAIL]", text)
    text = re.sub(r'\b\d{10}\b', "[REDACTED_PHONE]", text)
    return text

def process_text_file(file_path):
    print(f"Redacting text file: {file_path.name}")
    with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
        content = f.read()
    redacted = redact_text(content)
    output_file = output_folder / file_path.name
    with open(output_file, "w", encoding="utf-8") as f:
        f.write(redacted)
    print(f"Saved redacted text file: {output_file}")

def process_pdf(file_path):
    print(f"Processing PDF: {file_path.name}")
    pdf = fitz.open(file_path)
    for page in pdf:
        text = page.get_text()
        redacted = redact_text(text)
        page.insert_text((50, 50), redacted, fontsize=11, color=(0,0,0))
    output_file = output_folder / file_path.name
    pdf.save(output_file)
    print(f"Saved processed PDF: {output_file}")

# --------- IMAGE PROCESSING ---------
def convert_png_to_jpg(image_path):
    if image_path.suffix.lower() == ".png":
        img = Image.open(image_path).convert("RGB")
        jpg_path = image_path.with_suffix(".jpg")
        img.save(jpg_path, "JPEG")
        print(f"Converted PNG to JPG: {jpg_path.name}")
        return jpg_path
    return image_path

def blackout_logo_with_template(image, template_path, threshold=0.7):
    template = cv2.imread(str(template_path), cv2.IMREAD_UNCHANGED)
    if template is None:
        print("Logo template not found. Skipping logo blackout.")
        return image

    h_t, w_t = template.shape[:2]
    res = cv2.matchTemplate(image, template[:, :, :3], cv2.TM_CCOEFF_NORMED)
    loc = np.where(res >= threshold)
    if len(loc[0]) == 0:
        print("No logo detected in image")
    for pt in zip(*loc[::-1]):
        cv2.rectangle(image, pt, (pt[0]+w_t, pt[1]+h_t), (0,0,0), -1)
    print("Logo blackout applied")
    return image

def blackout_text_with_ocr(image):
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    data = pytesseract.image_to_data(gray, output_type=pytesseract.Output.DICT)
    for i in range(len(data['text'])):
        if data['text'][i].strip():
            x, y, w, h = data['left'][i], data['top'][i], data['width'][i], data['height'][i]
            cv2.rectangle(image, (x, y), (x + w, y + h), (0, 0, 0), -1)
    print("OCR text blackout applied")
    return image

def process_image(file_path):
    print(f"Processing image: {file_path.name}")
    file_path = convert_png_to_jpg(file_path)
    image = cv2.imread(str(file_path))
    if image is None:
        print(f"Failed to read image: {file_path.name}")
        return

    print(f"Image shape: {image.shape}")

    # Apply logo blackout for any file starting with "logos"
    if file_path.stem.lower().startswith("logos"):
        if logo_template_path.exists():
            image = blackout_logo_with_template(image, logo_template_path)
        else:
            print("Logo template missing. Skipping logo blackout.")

    # Always apply OCR text blackout
    image = blackout_text_with_ocr(image)

    output_file = output_folder / file_path.name
    cv2.imwrite(str(output_file), image)
    print(f"Saved processed image/logo: {output_file}")

# --------- MAIN LOOP ---------
if not input_folder.exists() or not any(input_folder.iterdir()):
    print("Input folder is empty or does not exist. Add files to 'input_files/'")
else:
    for file_path in input_folder.iterdir():
        print("Found file:", file_path.name)
        suffix = file_path.suffix.lower()
        print(f"\nProcessing file: {file_path.name}")
        try:
            if suffix in [".txt", ".csv"]:
                process_text_file(file_path)
            elif suffix in [".pdf"]:
                process_pdf(file_path)
            elif suffix in [".png", ".jpg", ".jpeg"]:
                process_image(file_path)
            else:
                print(f"Skipping unsupported file type: {file_path.name}")
        except Exception as e:
            print(f"Error processing {file_path.name}: {e}")

print("\nProcessing complete. Check 'output_files/' folder.")


