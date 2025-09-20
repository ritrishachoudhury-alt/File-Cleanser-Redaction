
import zipfile
import os
from presidio_analyzer import AnalyzerEngine
from presidio_anonymizer import AnonymizerEngine

input_zip = "input_files.zip"
extracted_folder = "extracted_files"
output_zip = "redacted_files.zip"

os.makedirs(extracted_folder, exist_ok=True)

with zipfile.ZipFile(input_zip, 'r') as zip_ref:
    zip_ref.extractall(extracted_folder)

analyzer = AnalyzerEngine()
anonymizer = AnonymizerEngine()

def redact_text(text):
    results = analyzer.analyze(text=text, language='en')
    redacted = anonymizer.anonymize(text=text, analyzer_results=results)
    return redacted.text

for root, dirs, files in os.walk(extracted_folder):
    for file in files:
        file_path = os.path.join(root, file)
        if file.lower().endswith(('.txt', '.csv', '.log')):
            with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                content = f.read()
            redacted_content = redact_text(content)
            with open(file_path, 'w', encoding='utf-8') as f:
                f.write(redacted_content)

with zipfile.ZipFile(output_zip, 'w') as zipf:
    for root, dirs, files in os.walk(extracted_folder):
        for file in files:
            file_path = os.path.join(root, file)
            zipf.write(file_path, os.path.relpath(file_path, extracted_folder))

print(f"Redacted ZIP created: {output_zip}")
