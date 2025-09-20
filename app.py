from flask import Flask, render_template, request, jsonify
from PIL import Image
import numpy as np
import easyocr

# Try aksharamukha; if unavailable we'll fallback to a noop transliteration
try:
    from aksharamukha import transliterate as aksh_trans
    AKSHA_AVAILABLE = True
except Exception:
    AKSHA_AVAILABLE = False

app = Flask(__name__)

# Desired OCR languages (adjust if you want to add/remove)
DESIRED_OCR_LANGS = ['hi', 'en', 'bn', 'ta', 'te', 'kn']

def build_easyocr_lang_list(desired):
    """
    Build a language list for easyocr.Reader that accounts for
    languages that require English as a companion (e.g. 'ta').
    Ensures 'ta' is immediately followed by 'en' in the list.
    """
    lang_list = []
    for l in desired:
        if l == 'ta':
            if 'ta' not in lang_list:
                lang_list.append('ta')
            # ensure 'en' follows tamil for compatibility
            if 'en' not in lang_list:
                lang_list.append('en')
        else:
            if l not in lang_list:
                lang_list.append(l)
    return lang_list

# initialize reader robustly with fallback
try:
    lang_list = build_easyocr_lang_list(DESIRED_OCR_LANGS)
    print("Initializing EasyOCR with languages:", lang_list)
    reader = easyocr.Reader(lang_list, gpu=False)  # set gpu=True if available
except Exception as e:
    print("EasyOCR initialization failed with:", e)
    print("Falling back to minimal languages: ['en','hi']")
    try:
        reader = easyocr.Reader(['en', 'hi'], gpu=False)
    except Exception as e2:
        # If this still fails, re-raise so user sees the error
        print("Fallback EasyOCR initialization also failed:", e2)
        raise

# Unicode ranges for quick script detection
SCRIPT_RANGES = {
    'Devanagari': [(0x0900, 0x097F)],
    'Bengali': [(0x0980, 0x09FF)],
    'Gurmukhi': [(0x0A00, 0x0A7F)],
    'Gujarati': [(0x0A80, 0x0AFF)],
    'Oriya': [(0x0B00, 0x0B7F)],
    'Tamil': [(0x0B80, 0x0BFF)],
    'Telugu': [(0x0C00, 0x0C7F)],
    'Kannada': [(0x0C80, 0x0CFF)],
    'Malayalam': [(0x0D00, 0x0D7F)],
    'Latin': [(0x0000, 0x007F), (0x0080, 0x00FF)]
}

def detect_script_by_text(text):
    counts = {k:0 for k in SCRIPT_RANGES.keys()}
    for ch in text:
        cp = ord(ch)
        for script, ranges in SCRIPT_RANGES.items():
            for (lo, hi) in ranges:
                if lo <= cp <= hi:
                    counts[script] += 1
                    break
    script = max(counts, key=lambda k: counts[k])
    return script if counts[script] > 0 else 'Latin'

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/api/transliterate', methods=['POST'])
def transliterate_image():
    if 'image' not in request.files:
        return 'No image uploaded', 400
    file = request.files['image']
    target_script = request.form.get('target_script', 'Devanagari')

    try:
        img = Image.open(file.stream).convert('RGB')
    except Exception as e:
        return f'Unable to open image: {str(e)}', 400

    # OCR
    try:
        ocr_results = reader.readtext(np.array(img))
    except Exception as e:
        return f'OCR failed: {e}', 500

    extracted_lines = [res[1] for res in ocr_results if res[1].strip()]
    ocr_text = "\n".join(extracted_lines).strip()
    if not ocr_text:
        return jsonify({'ocr_text': '', 'detected_script': None, 'transliterated_text': ''})

    # detect script
    detected_script = detect_script_by_text(ocr_text)

    # transliterate
    if AKSHA_AVAILABLE:
        try:
            transliterated_text = aksh_trans.process(detected_script, target_script, ocr_text)
        except Exception as e:
            transliterated_text = ocr_text + f"\n\n[Transliteration failed: {e}]"
    else:
        transliterated_text = ocr_text + "\n\n[Transliteration not available: aksharamukha not installed on server]"

    return jsonify({
        'ocr_text': ocr_text,
        'detected_script': detected_script,
        'transliterated_text': transliterated_text
    })

if __name__ == '__main__':
    app.run(debug=True, port=5000)
