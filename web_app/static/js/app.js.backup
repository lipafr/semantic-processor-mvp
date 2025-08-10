// Глобальные переменные
let selectedFiles = [];
let uploadInProgress = false;

// Элементы DOM
const fileInput = document.getElementById('fileInput');
const uploadArea = document.getElementById('uploadArea');
const filesList = document.getElementById('filesList');
const filesContainer = document.getElementById('filesContainer');
const uploadBtn = document.getElementById('uploadBtn');
const clearBtn = document.getElementById('clearBtn');
const fileCount = document.getElementById('fileCount');
const progressSection = document.getElementById('progressSection');
const progressFill = document.getElementById('progressFill');
const progressText = document.getElementById('progressText');
const uploadResults = document.getElementById('uploadResults');

// Обработчики событий
fileInput.addEventListener('change', handleFileSelect);
uploadBtn.addEventListener('click', uploadFiles);
clearBtn.addEventListener('click', clearAllFiles);

// Drag & Drop обработчики
uploadArea.addEventListener('dragover', handleDragOver);
uploadArea.addEventListener('dragleave', handleDragLeave);
uploadArea.addEventListener('drop', handleDrop);

// Предотвращение стандартного поведения браузера для drag & drop
['dragenter', 'dragover', 'dragleave', 'drop'].forEach(eventName => {
    document.addEventListener(eventName, preventDefaults, false);
});

function preventDefaults(e) {
    e.preventDefault();
    e.stopPropagation();
}

function handleDragOver(e) {
    e.preventDefault();
    uploadArea.classList.add('dragover');
}

function handleDragLeave(e) {
    e.preventDefault();
    uploadArea.classList.remove('dragover');
}

function handleDrop(e) {
    e.preventDefault();
    uploadArea.classList.remove('dragover');

    const files = Array.from(e.dataTransfer.files);
    addFiles(files);
}

function handleFileSelect(e) {
    const files = Array.from(e.target.files);
    addFiles(files);
}

function addFiles(files) {
    const allowedTypes = ['.csv', '.xlsx', '.xls', '.txt'];
    const maxSize = 50 * 1024 * 1024; // 50 MB

    files.forEach(file => {
        // Проверка типа файла
        const fileExtension = '.' + file.name.split('.').pop().toLowerCase();
        if (!allowedTypes.includes(fileExtension)) {
            showStatus(`Файл ${file.name} имеет неподдерживаемый формат`, 'error');
            return;
        }

        // Проверка размера файла
        if (file.size > maxSize) {
            showStatus(`Файл ${file.name} слишком большой (более 50 МБ)`, 'error');
            return;
        }

        // Проверка на дубликаты
        const isDuplicate = selectedFiles.some(existingFile =>
            existingFile.name === file.name && existingFile.size === file.size
        );

        if (!isDuplicate) {
            selectedFiles.push(file);
        } else {
            showStatus(`Файл ${file.name} уже добавлен`, 'warning');
        }
    });

    updateFilesList();
    updateUploadButton();
}

function updateFilesList() {
    if (selectedFiles.length === 0) {
        filesList.style.display = 'none';
        return;
    }

    filesList.style.display = 'block';
    filesContainer.innerHTML = '';

    selectedFiles.forEach((file, index) => {
        const fileItem = createFileItem(file, index);
        filesContainer.appendChild(fileItem);
    });
}

function createFileItem(file, index) {
    const div = document.createElement('div');
    div.className = 'file-item';
    div.innerHTML = `
        <div class="file-info">
            <i class="fas fa-file-alt file-icon"></i>
            <div class="file-details">
                <div class="file-name">${file.name}</div>
                <div class="file-size">${formatFileSize(file.size)}</div>
            </div>
        </div>
        <button class="file-remove" onclick="removeFile(${index})" title="Удалить файл">
            <i class="fas fa-times"></i>
        </button>
    `;
    return div;
}

function removeFile(index) {
    selectedFiles.splice(index, 1);
    updateFilesList();
    updateUploadButton();
}

function clearAllFiles() {
    selectedFiles = [];
    fileInput.value = '';
    updateFilesList();
    updateUploadButton();
    progressSection.style.display = 'none';
    showStatus('Все файлы очищены', 'success');
}

function updateUploadButton() {
    const count = selectedFiles.length;
    fileCount.textContent = count;
    uploadBtn.disabled = count === 0 || uploadInProgress;
    uploadBtn.innerHTML = `<i class="fas fa-upload"></i> Загрузить файл${count > 1 ? 'ы' : ''} (${count})`;
}

async function uploadFiles() {
    if (selectedFiles.length === 0 || uploadInProgress) return;

    uploadInProgress = true;
    uploadBtn.disabled = true;
    uploadArea.classList.add('uploading');
    progressSection.style.display = 'block';
    uploadResults.innerHTML = '';

    let successCount = 0;
    let errorCount = 0;

    for (let i = 0; i < selectedFiles.length; i++) {
        const file = selectedFiles[i];
        const progress = ((i + 1) / selectedFiles.length) * 100;

        updateProgress(progress, i + 1, selectedFiles.length);

        try {
            const result = await uploadSingleFile(file);
            if (result.success) {
                successCount++;
                addUploadResult(file.name, 'success', result.message);
            } else {
                errorCount++;
                addUploadResult(file.name, 'error', result.error);
            }
        } catch (error) {
            errorCount++;
            addUploadResult(file.name, 'error', error.message);
        }

        // Небольшая задержка для демонстрации прогресса
        await new Promise(resolve => setTimeout(resolve, 200));
    }

    // Завершение загрузки
    uploadInProgress = false;
    uploadArea.classList.remove('uploading');
    updateUploadButton();

    const totalFiles = selectedFiles.length;
    showStatus(`Загрузка завершена: ${successCount} успешно, ${errorCount} с ошибками из ${totalFiles} файлов`,
        errorCount > 0 ? 'warning' : 'success');
}

async function uploadSingleFile(file) {
    const formData = new FormData();
    formData.append('file', file);

    try {
        const response = await fetch('/upload', {
            method: 'POST',
            body: formData
        });

        const result = await response.json();

        if (response.ok) {
            // Показываем информацию о загруженном файле
            displayFileInfo(result.file_info, result.upload_id);
            return { success: true, message: result.message, data: result.file_info };
        } else {
            return { success: false, error: result.detail || result.error || 'Неизвестная ошибка' };
        }
    } catch (error) {
        return { success: false, error: `Ошибка сети: ${error.message}` };
    }
}

function displayFileInfo(fileInfo, uploadId) {
    const fileInfoSection = document.getElementById('fileInfoSection');
    const fileInfoContent = document.getElementById('fileInfoContent');

    if (!fileInfoSection || !fileInfoContent) return;

    // Показываем секцию с информацией о файлах
    fileInfoSection.style.display = 'block';

    // Создаем HTML для отображения информации о файле
    const fileInfoHtml = `
        <div class="file-analysis" data-upload-id="${uploadId}">
            <div class="file-header">
                <h3><i class="fas fa-file-alt"></i> ${fileInfo.filename}</h3>
                <span class="file-type-badge">${fileInfo.file_extension}</span>
            </div>
            
            <div class="file-stats-grid">
                <div class="stat-card">
                    <div class="stat-icon"><i class="fas fa-database"></i></div>
                    <div class="stat-info">
                        <span class="stat-label">Размер файла</span>
                        <span class="stat-value">${formatFileSize(fileInfo.file_size)}</span>
                    </div>
                </div>
                
                <div class="stat-card">
                    <div class="stat-icon"><i class="fas fa-list-ol"></i></div>
                    <div class="stat-info">
                        <span class="stat-label">Строк данных</span>
                        <span class="stat-value">${fileInfo.rows_count || 0}</span>
                    </div>
                </div>
                
                <div class="stat-card">
                    <div class="stat-icon"><i class="fas fa-columns"></i></div>
                    <div class="stat-info">
                        <span class="stat-label">Колонок</span>
                        <span class="stat-value">${fileInfo.columns_count || 0}</span>
                    </div>
                </div>
                
                <div class="stat-card">
                    <div class="stat-icon"><i class="fas fa-key"></i></div>
                    <div class="stat-info">
                        <span class="stat-label">Ключевых слов</span>
                        <span class="stat-value">${fileInfo.keywords_detected || 0}</span>
                    </div>
                </div>
            </div>
            
            ${fileInfo.columns && fileInfo.columns.length > 0 ? `
                <div class="columns-section">
                    <h4><i class="fas fa-table"></i> Структура данных:</h4>
                    <div class="columns-list">
                        ${fileInfo.columns.map((col, index) => `
                            <span class="column-tag ${index === 0 ? 'primary-column' : ''}" title="Колонка ${index + 1}">
                                ${col}
                            </span>
                        `).join('')}
                    </div>
                </div>
            ` : ''}
            
            ${fileInfo.sample_data && fileInfo.sample_data.length > 0 ? `
                <div class="sample-section">
                    <h4><i class="fas fa-eye"></i> Образец данных (первые строки):</h4>
                    <div class="sample-table-container">
                        ${createSampleTable(fileInfo.sample_data)}
                    </div>
                </div>
            ` : ''}
            
            ${fileInfo.encoding ? `
                <div class="file-meta">
                    <span class="meta-item"><i class="fas fa-font"></i> Кодировка: ${fileInfo.encoding}</span>
                    <span class="meta-item"><i class="fas fa-clock"></i> Загружен: ${new Date(fileInfo.upload_time).toLocaleString()}</span>
                </div>
            ` : ''}
            
            ${fileInfo.errors && fileInfo.errors.length > 0 ? `
                <div class="file-errors">
                    <h4><i class="fas fa-exclamation-triangle"></i> Предупреждения:</h4>
                    ${fileInfo.errors.map(error => `<div class="error-item">${error}</div>`).join('')}
                </div>
            ` : ''}
        </div>
    `;

    // Добавляем информацию о файле (не заменяем, а добавляем)
    fileInfoContent.insertAdjacentHTML('beforeend', fileInfoHtml);

    // Показываем секцию обработки, если файлы загружены
    showProcessingSection();
}

function createSampleTable(sampleData) {
    if (!sampleData || sampleData.length === 0) return '<p>Нет данных для отображения</p>';

    const headers = Object.keys(sampleData[0]);

    return `
        <table class="sample-table">
            <thead>
                <tr>
                    ${headers.map(header => `<th>${header}</th>`).join('')}
                </tr>
            </thead>
            <tbody>
                ${sampleData.map(row => `
                    <tr>
                        ${headers.map(header => `<td>${row[header] || ''}</td>`).join('')}
                    </tr>
                `).join('')}
            </tbody>
        </table>
    `;
}

function showProcessingSection() {
    const processingSection = document.getElementById('processingSection');
    if (processingSection) {
        processingSection.style.display = 'block';
    }
}

// Инициализация
document.addEventListener('DOMContentLoaded', function () {
    showStatus('Система готова к работе', 'success');
});

function updateProgress(percentage, current, total) {
    progressFill.style.width = `${percentage}%`;
    progressText.textContent = `${Math.round(percentage)}% (${current} из ${total} файлов)`;
}

function addUploadResult(fileName, type, message) {
    const div = document.createElement('div');
    div.className = `result-item result-${type}`;
    div.innerHTML = `
        <strong>${fileName}:</strong> ${message}
    `;
    uploadResults.appendChild(div);
}

function formatFileSize(bytes) {
    if (bytes === 0) return '0 Байт';
    const k = 1024;
    const sizes = ['Байт', 'КБ', 'МБ', 'ГБ'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
}

function showStatus(message, type = 'info') {
    const statusContent = document.getElementById('statusContent');
    const iconMap = {
        success: 'fas fa-check-circle',
        error: 'fas fa-exclamation-circle',
        warning: 'fas fa-exclamation-triangle',
        info: 'fas fa-info-circle'
    };

    statusContent.innerHTML = `
        <div class="status-item status-${type}">
            <i class="${iconMap[type]}"></i>
            <span>${message}</span>
        </div>
    `;
}