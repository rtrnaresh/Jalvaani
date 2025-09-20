const uploadForm = document.getElementById('uploadForm');
const imageInput = document.getElementById('imageInput');
const previewArea = document.getElementById('previewArea');
const previewImage = document.getElementById('previewImage');
const resultArea = document.getElementById('resultArea');
const detectedScriptEl = document.getElementById('detectedScript');
const ocrTextEl = document.getElementById('ocrText');
const transTextEl = document.getElementById('transText');
const statusEl = document.getElementById('status');
const submitBtn = document.getElementById('submitBtn');

imageInput.addEventListener('change', () => {
  const file = imageInput.files[0];
  if (!file) return;
  previewImage.src = URL.createObjectURL(file);
  previewArea.classList.remove('hidden');
});

uploadForm.addEventListener('submit', async (e) => {
  e.preventDefault();
  const file = imageInput.files[0];
  if (!file) {
    statusEl.textContent = 'Please select an image file first.';
    return;
  }
  statusEl.textContent = 'Uploading image and processing...';
  submitBtn.disabled = true;

  const formData = new FormData();
  formData.append('image', file);
  formData.append('target_script', document.getElementById('targetScript').value);

  try {
    const resp = await fetch('/api/transliterate', {
      method: 'POST',
      body: formData
    });

    if (!resp.ok) {
      const err = await resp.text();
      throw new Error(err || 'Server error');
    }

    const data = await resp.json();
    detectedScriptEl.textContent = data.detected_script || 'Unknown';
    ocrTextEl.textContent = data.ocr_text || '';
    transTextEl.textContent = data.transliterated_text || '';
    resultArea.classList.remove('hidden');
    statusEl.textContent = 'Done.';
  } catch (err) {
    console.error(err);
    statusEl.textContent = 'Error: ' + err.message;
  } finally {
    submitBtn.disabled = false;
  }
});
