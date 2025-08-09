function uploadFile() {
    const fileInput = document.getElementById('fileInput');
    const statusDiv = document.getElementById('status');
    
    if (fileInput.files.length === 0) {
        statusDiv.textContent = 'Пожалуйста, выберите файл';
        statusDiv.style.backgroundColor = '#fed7d7';
        statusDiv.style.borderColor = '#fc8181';
        return;
    }
    
    const file = fileInput.files[0];
    statusDiv.textContent = `Загружен файл: ${file.name} (${(file.size / 1024).toFixed(1)} КБ)`;
    statusDiv.style.backgroundColor = '#e6fffa';
    statusDiv.style.borderColor = '#38b2ac';
    
    // Здесь будет логика загрузки файла на сервер
    console.log('Файл готов к загрузке:', file);
}

// Drag & Drop функциональность
const uploadArea = document.querySelector('.upload-area');

uploadArea.addEventListener('dragover', (e) => {
    e.preventDefault();
    uploadArea.style.backgroundColor = '#f7fafc';
});

uploadArea.addEventListener('dragleave', () => {
    uploadArea.style.backgroundColor = '';
});

uploadArea.addEventListener('drop', (e) => {
    e.preventDefault();
    const files = e.dataTransfer.files;
    if (files.length > 0) {
        document.getElementById('fileInput').files = files;
        uploadFile();
    }
});