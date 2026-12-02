/**
 * upload_files.js - Scripts for file upload logic
 */

const dropZone = document.getElementById('dropZone');
const fileInput = document.getElementById('fileInput');
const folderInput = document.getElementById('folderInput');
const fileList = document.getElementById('fileList');
const confirmSection = document.getElementById('confirmSection');
const dropZoneText = document.getElementById('dropZoneText');

let currentMode = 'files';

function setUploadMode(mode, event) {
    if (event) event.preventDefault();
    currentMode = mode;
    document.querySelectorAll('.upload-mode-btn').forEach(btn => {
        btn.classList.remove('active');
        if (btn.innerText.toLowerCase().includes(mode)) btn.classList.add('active');
    });
    dropZoneText.innerText = `Drag & Drop ${mode} here or click to browse`;
}

if (dropZone) {
    dropZone.addEventListener('click', (e) => {
        // Prevent file picker from opening ONLY if clicking on the confirmation section (Upload button)
        // We still want "Select Files" / "Select Folder" buttons to bubble up and trigger the picker.
        if (e.target.closest('.confirm-upload-section')) {
            return;
        }

        if (currentMode === 'files') fileInput.click();
        else folderInput.click();
    });

    dropZone.addEventListener('dragover', (e) => {
        e.preventDefault();
        dropZone.classList.add('drag-over');
    });

    dropZone.addEventListener('dragleave', () => {
        dropZone.classList.remove('drag-over');
    });

    dropZone.addEventListener('drop', (e) => {
        e.preventDefault();
        dropZone.classList.remove('drag-over');
        const files = e.dataTransfer.files;
        handleFiles(files);
        // Map dropped files to the correct hidden input
        fileInput.files = files;
    });
}

if (fileInput) fileInput.addEventListener('change', () => handleFiles(fileInput.files));
if (folderInput) folderInput.addEventListener('change', () => handleFiles(folderInput.files));

function handleFiles(files) {
    fileList.innerHTML = '';
    if (files.length > 0) {
        fileList.style.display = 'block';
        confirmSection.style.display = 'block';
        Array.from(files).forEach(file => {
            const chip = document.createElement('div');
            chip.className = 'file-item-chip';
            chip.innerHTML = `<span>${file.name}</span>`;
            fileList.appendChild(chip);
        });
    } else {
        fileList.style.display = 'none';
        confirmSection.style.display = 'none';
    }
}
