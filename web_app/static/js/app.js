// Полный app.js для семантического процессора
// ЗАМЕНИТЬ ВЕСЬ ФАЙЛ web_app/static/js/app.js НА ЭТОТ КОД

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

// Инициализация при загрузке страницы
document.addEventListener('DOMContentLoaded', function () {
    console.log('🚀 Инициализация app.js');

    // Проверяем наличие элементов
    if (!fileInput) {
        console.error('❌ fileInput не найден');
        return;
    }

    if (!uploadArea) {
        console.error('❌ uploadArea не найден');
        return;
    }

    console.log('✅ Все элементы найдены, подключаем обработчики');

    // Обработчики событий
    fileInput.addEventListener('change', handleFileSelect);
    uploadBtn?.addEventListener('click', uploadFiles);
    clearBtn?.addEventListener('click', clearAllFiles);

    // Drag & Drop обработчики
    uploadArea.addEventListener('dragover', handleDragOver);
    uploadArea.addEventListener('dragleave', handleDragLeave);
    uploadArea.addEventListener('drop', handleDrop);

    // Обработчики для кнопки обработки
    const processBtn = document.getElementById('processBtn');
    if (processBtn) {
        processBtn.addEventListener('click', startProcessing);
    }

    showStatus('Система готова к работе', 'success');
});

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
    console.log('🎯 Файл над областью загрузки');
}

function handleDragLeave(e) {
    e.preventDefault();
    uploadArea.classList.remove('dragover');
}

function handleDrop(e) {
    e.preventDefault();
    uploadArea.classList.remove('dragover');
    console.log('📁 Файлы сброшены в область загрузки');

    const files = Array.from(e.dataTransfer.files);
    console.log(`📋 Получено файлов: ${files.length}`);
    addFiles(files);
}

function handleFileSelect(e) {
    const files = Array.from(e.target.files);
    console.log(`📂 Выбрано файлов: ${files.length}`);
    addFiles(files);
}

function addFiles(files) {
    const allowedTypes = ['.csv', '.xlsx', '.xls', '.txt'];
    const maxSize = 50 * 1024 * 1024; // 50 MB

    files.forEach(file => {
        console.log(`🔍 Проверяем файл: ${file.name}`);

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
            console.log(`✅ Файл добавлен: ${file.name}`);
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
    if (progressSection) progressSection.style.display = 'none';
    showStatus('Все файлы очищены', 'success');
}

function updateUploadButton() {
    const count = selectedFiles.length;
    if (fileCount) fileCount.textContent = count;
    if (uploadBtn) {
        uploadBtn.disabled = count === 0 || uploadInProgress;
        uploadBtn.innerHTML = `<i class="fas fa-upload"></i> Загрузить файл${count > 1 ? 'ы' : ''} (${count})`;
    }
}

async function uploadFiles() {
    if (selectedFiles.length === 0 || uploadInProgress) return;

    console.log(`🚀 Начинаем загрузку ${selectedFiles.length} файлов`);

    uploadInProgress = true;
    if (uploadBtn) uploadBtn.disabled = true;
    uploadArea.classList.add('uploading');
    if (progressSection) progressSection.style.display = 'block';
    if (uploadResults) uploadResults.innerHTML = '';

    let successCount = 0;
    let errorCount = 0;

    for (let i = 0; i < selectedFiles.length; i++) {
        const file = selectedFiles[i];
        const progress = ((i + 1) / selectedFiles.length) * 100;

        updateProgress(progress, i + 1, selectedFiles.length);

        try {
            console.log(`📤 Загружаем файл: ${file.name}`);
            const result = await uploadSingleFile(file);
            if (result.success) {
                successCount++;
                addUploadResult(file.name, 'success', result.message);
                console.log(`✅ Файл загружен: ${file.name}`);
            } else {
                errorCount++;
                addUploadResult(file.name, 'error', result.error);
                console.log(`❌ Ошибка загрузки: ${file.name} - ${result.error}`);
            }
        } catch (error) {
            errorCount++;
            addUploadResult(file.name, 'error', error.message);
            console.log(`💥 Исключение при загрузке: ${file.name} - ${error.message}`);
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
        console.log(`📡 Отправляем запрос для файла: ${file.name}`);
        const response = await fetch('/upload', {
            method: 'POST',
            body: formData
        });

        const result = await response.json();
        console.log(`📨 Ответ получен для файла: ${file.name}`, result);

        if (response.ok) {
            // Показываем информацию о загруженном файле
            displayFileInfo(result.file_info, result.upload_id);
            return { success: true, message: result.message, data: result.file_info };
        } else {
            return { success: false, error: result.detail || result.error || 'Неизвестная ошибка' };
        }
    } catch (error) {
        console.error(`🌐 Ошибка сети для файла: ${file.name}`, error);
        return { success: false, error: `Ошибка сети: ${error.message}` };
    }
}

function displayFileInfo(fileInfo, uploadId) {
    const fileInfoSection = document.getElementById('fileInfoSection');
    const fileInfoContent = document.getElementById('fileInfoContent');

    if (!fileInfoSection || !fileInfoContent) return;

    // Показываем секцию с информацией о файлах
    fileInfoSection.style.display = 'block';

    // 🎯 НОВОЕ: Информация о профиле
    const profileSection = fileInfo.profile_info ? createProfileSection(fileInfo.profile_info, fileInfo.column_mapping) : '';

    // Создаем HTML для отображения информации о файле
    const fileInfoHtml = `
        <div class="file-analysis" data-upload-id="${uploadId}">
            <div class="file-header">
                <h3><i class="fas fa-file-alt"></i> ${fileInfo.filename}</h3>
                <div class="file-badges">
                    <span class="file-type-badge">${fileInfo.file_extension}</span>
                    ${fileInfo.profile_info ? `<span class="profile-badge">${fileInfo.profile_info.detected_profile}</span>` : ''}
                </div>
            </div>
            
            ${profileSection}
            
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
                        <span class="stat-label">Колонок распознано</span>
                        <span class="stat-value">${fileInfo.mapped_columns_count || fileInfo.columns_count || 0}/${fileInfo.original_columns_count || fileInfo.columns_count || 0}</span>
                    </div>
                </div>
                
                <div class="stat-card">
                    <div class="stat-icon"><i class="fas fa-key"></i></div>
                    <div class="stat-info">
                        <span class="stat-label">Ключевых слов</span>
                        <span class="stat-value">${fileInfo.keywords_detected || fileInfo.keywords_count || 0}</span>
                    </div>
                </div>
            </div>
            
            ${fileInfo.column_mapping && Object.keys(fileInfo.column_mapping).length > 0 ? createColumnMappingSection(fileInfo.column_mapping, fileInfo.original_columns) : ''}
            
            ${fileInfo.columns && fileInfo.columns.length > 0 ? `
                <div class="columns-section">
                    <h4><i class="fas fa-table"></i> Структура данных:</h4>
                    <div class="columns-list">
                        ${fileInfo.columns.map((col, index) => `
                            <span class="column-tag ${col === 'keyword' ? 'primary-column' : ''}" title="Колонка ${index + 1}">
                                <i class="fas fa-${getColumnIcon(col)}"></i> ${col}
                            </span>
                        `).join('')}
                    </div>
                </div>
            ` : ''}
            
            ${fileInfo.sample_data && fileInfo.sample_data.length > 0 ? `
                <div class="sample-section">
                    <h4><i class="fas fa-eye"></i> Образец данных:</h4>
                    <div class="sample-table-container">
                        ${createSampleTable(fileInfo.sample_data)}
                    </div>
                </div>
            ` : ''}
            
            ${fileInfo.numeric_stats && Object.keys(fileInfo.numeric_stats).length > 0 ? createNumericStatsSection(fileInfo.numeric_stats) : ''}
            
            ${fileInfo.encoding ? `
                <div class="file-meta">
                    <span class="meta-item"><i class="fas fa-font"></i> Кодировка: ${fileInfo.encoding}</span>
                    <span class="meta-item"><i class="fas fa-clock"></i> Загружен: ${new Date(fileInfo.upload_time).toLocaleString()}</span>
                    ${fileInfo.profile_info ? `<span class="meta-item"><i class="fas fa-chart-line"></i> Точность: ${fileInfo.profile_info.mapping_completeness?.toFixed(1) || 0}%</span>` : ''}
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

    // Добавляем информацию о файле
    fileInfoContent.insertAdjacentHTML('beforeend', fileInfoHtml);

    // Показываем секцию обработки
    showProcessingSection();
}

// 🎯 ФУНКЦИИ для работы с профилями

function createProfileSection(profileInfo, columnMapping) {
    if (!profileInfo) return '';

    const mappingQuality = profileInfo.mapping_completeness || 0;
    const qualityClass = mappingQuality >= 80 ? 'success' : mappingQuality >= 50 ? 'warning' : 'error';

    return `
        <div class="profile-section">
            <div class="profile-header">
                <h4><i class="fas fa-fingerprint"></i> Обнаружен тип файла</h4>
                <span class="quality-badge quality-${qualityClass}">
                    ${mappingQuality.toFixed(1)}% точность
                </span>
            </div>
            <div class="profile-info">
                <div class="profile-card">
                    <div class="profile-icon">
                        <i class="fas fa-${getProfileIcon(profileInfo.detected_profile)}"></i>
                    </div>
                    <div class="profile-details">
                        <h5>${profileInfo.detected_profile}</h5>
                        <p>${profileInfo.profile_description}</p>
                        <small>Распознано ${profileInfo.mapped_columns} из ${profileInfo.total_columns} колонок</small>
                    </div>
                </div>
            </div>
        </div>
    `;
}

function createColumnMappingSection(columnMapping, originalColumns) {
    return `
        <div class="mapping-section">
            <h4><i class="fas fa-exchange-alt"></i> Сопоставление колонок</h4>
            <div class="mapping-grid">
                ${Object.entries(columnMapping).map(([standard, original]) => `
                    <div class="mapping-item">
                        <div class="original-column">
                            <span class="column-label">Исходная:</span>
                            <span class="column-name">${original}</span>
                        </div>
                        <div class="mapping-arrow">
                            <i class="fas fa-arrow-right"></i>
                        </div>
                        <div class="standard-column">
                            <span class="column-label">Стандартная:</span>
                            <span class="column-name standard">
                                <i class="fas fa-${getColumnIcon(standard)}"></i> ${standard}
                            </span>
                        </div>
                    </div>
                `).join('')}
            </div>
        </div>
    `;
}

function createNumericStatsSection(numericStats) {
    return `
        <div class="stats-section">
            <h4><i class="fas fa-chart-bar"></i> Статистика числовых данных</h4>
            <div class="stats-grid">
                ${Object.entries(numericStats).map(([column, stats]) => `
                    <div class="stats-card">
                        <h5><i class="fas fa-${getColumnIcon(column)}"></i> ${column}</h5>
                        <div class="stats-values">
                            <div class="stat-row">
                                <span>Минимум:</span>
                                <span>${formatNumber(stats.min)}</span>
                            </div>
                            <div class="stat-row">
                                <span>Максимум:</span>
                                <span>${formatNumber(stats.max)}</span>
                            </div>
                            <div class="stat-row">
                                <span>Среднее:</span>
                                <span>${formatNumber(stats.mean)}</span>
                            </div>
                            <div class="stat-row">
                                <span>Непустых:</span>
                                <span>${stats.non_zero_count}</span>
                            </div>
                        </div>
                    </div>
                `).join('')}
            </div>
        </div>
    `;
}

function createSampleTable(sampleData) {
    if (!sampleData || sampleData.length === 0) return '<p>Нет данных для отображения</p>';

    const headers = Object.keys(sampleData[0]);

    return `
        <table class="sample-table">
            <thead>
                <tr>
                    ${headers.map(header => `
                        <th>
                            <i class="fas fa-${getColumnIcon(header)}"></i>
                            ${header}
                        </th>
                    `).join('')}
                </tr>
            </thead>
            <tbody>
                ${sampleData.map(row => `
                    <tr>
                        ${headers.map(header => `
                            <td title="${row[header] || ''}">${row[header] || ''}</td>
                        `).join('')}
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

// Вспомогательные функции
function getProfileIcon(profileName) {
    const icons = {
        'Key Collector 4': 'key',
        'Яндекс.Директ': 'yandex',
        'Google Ads': 'google',
        'Простой список': 'list'
    };
    return icons[profileName] || 'file-alt';
}

function getColumnIcon(columnName) {
    const icons = {
        'keyword': 'key',
        'frequency': 'chart-line',
        'impressions': 'eye',
        'clicks': 'mouse-pointer',
        'ctr': 'percentage',
        'cpc': 'dollar-sign',
        'cost': 'money-bill',
        'competition': 'chart-bar',
        'kei': 'star'
    };
    return icons[columnName] || 'tag';
}

function formatNumber(num) {
    if (num >= 1000000) {
        return (num / 1000000).toFixed(1) + 'M';
    } else if (num >= 1000) {
        return (num / 1000).toFixed(1) + 'K';
    } else {
        return num.toFixed(2);
    }
}

function updateProgress(percentage, current, total) {
    if (progressFill) progressFill.style.width = `${percentage}%`;
    if (progressText) progressText.textContent = `${Math.round(percentage)}% (${current} из ${total} файлов)`;
}

function addUploadResult(fileName, type, message) {
    if (!uploadResults) return;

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
    if (!statusContent) return;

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
            <small class="status-time">${new Date().toLocaleTimeString()}</small>
        </div>
    `;
}

// Функции для обработки (заглушки для будущего)
async function startProcessing() {
    showStatus('Функция обработки будет реализована на следующем этапе', 'info');
}

console.log('✅ app.js полностью загружен');