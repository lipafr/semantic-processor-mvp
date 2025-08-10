"""
Веб-приложение FastAPI с endpoint для загрузки файлов
"""
from fastapi import FastAPI, Request, UploadFile, File, HTTPException
from fastapi.templating import Jinja2Templates
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse, JSONResponse
from pathlib import Path
import pandas as pd
import numpy as np
import openpyxl
from typing import List
import aiofiles
import os
from datetime import datetime
import uuid

# 🎯 НОВОЕ: Импорт системы профилей
try:
    from processors.file_processor import analyze_file_with_profile
    print("✅ Улучшенный процессор загружен")
    USE_ENHANCED_PROCESSOR = True
except ImportError as e:
    print(f"⚠️ Улучшенный процессор не доступен: {e}")
    print("📋 Используется базовая функциональность")
    USE_ENHANCED_PROCESSOR = False

app = FastAPI(title="Семантический процессор MVP", version="1.0.0")

# Статические файлы и шаблоны
app.mount("/static", StaticFiles(directory="web_app/static"), name="static")
templates = Jinja2Templates(directory="web_app/templates")

# Создаем папки если их нет
for folder in ['uploads', 'data', 'exports', 'logs']:
    Path(folder).mkdir(exist_ok=True)

@app.get("/", response_class=HTMLResponse)
async def home(request: Request):
    """Главная страница"""
    return templates.TemplateResponse("index.html", {"request": request})

@app.get("/health")
async def health():
    """Проверка работоспособности"""
    return {"status": "ok", "message": "Семантический процессор работает!"}

@app.post("/upload")
async def upload_file(file: UploadFile = File(...)):
    """
    Загрузка и первичная обработка файла с ключевыми словами
    
    Поддерживаемые форматы: CSV, Excel (.xlsx, .xls), TXT
    """
    try:
        # Проверяем тип файла
        allowed_extensions = {'.csv', '.xlsx', '.xls', '.txt'}
        file_extension = Path(file.filename).suffix.lower()
        
        if file_extension not in allowed_extensions:
            raise HTTPException(
                status_code=400, 
                detail=f"Неподдерживаемый формат файла: {file_extension}. Разрешены: {', '.join(allowed_extensions)}"
            )
        
        # Проверяем размер файла (50 МБ максимум)
        max_size = 50 * 1024 * 1024  # 50 MB
        file_content = await file.read()
        
        if len(file_content) > max_size:
            raise HTTPException(
                status_code=400,
                detail="Файл слишком большой. Максимальный размер: 50 МБ"
            )
        
        # Генерируем уникальное имя файла
        unique_filename = f"{uuid.uuid4()}_{file.filename}"
        file_path = Path("uploads") / unique_filename
        
        # Сохраняем файл
        async with aiofiles.open(file_path, 'wb') as f:
            await f.write(file_content)
        
        # Анализируем содержимое файла
        file_info = await analyze_file(file_path, file.filename, file_extension)
        
        return JSONResponse(content={
            "success": True,
            "message": f"Файл '{file.filename}' успешно загружен и проанализирован",
            "file_info": file_info,
            "upload_id": str(unique_filename)
        })
    
    except HTTPException:
        # Перебрасываем HTTP ошибки как есть
        raise
    except Exception as e:
        # Логируем неожиданные ошибки
        print(f"Ошибка при загрузке файла {file.filename}: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"Внутренняя ошибка сервера при обработке файла: {str(e)}"
        )

# 🎯 НОВАЯ функция analyze_file с профилями
async def analyze_file(file_path: Path, original_filename: str, file_extension: str) -> dict:
    """
    Анализ загруженного файла и извлечение информации о ключевых словах
    Версия с поддержкой профилей импорта
    """
    try:
        print(f"🔍 Начинаем анализ файла: {original_filename}")
        
        # Используем улучшенный процессор если доступен
        if USE_ENHANCED_PROCESSOR:
            print("🚀 Используем улучшенный процессор с профилями")
            file_info = analyze_file_with_profile(file_path, original_filename)
            print(f"✅ Анализ с профилями завершен")
            print(f"📊 Результат содержит profile_info: {'profile_info' in file_info}")
            return file_info
        else:
            print("📋 Используем базовый анализ (профили недоступны)")
            # Fallback на базовую функциональность
            return await analyze_file_basic(file_path, original_filename, file_extension)
    
    except Exception as e:
        error_msg = f"Критическая ошибка анализа: {str(e)}"
        print(f"💥 {error_msg}")
        import traceback
        traceback.print_exc()
        return {
            "filename": original_filename,
            "file_size": file_path.stat().st_size if file_path.exists() else 0,
            "file_extension": file_extension,
            "upload_time": datetime.now().isoformat(),
            "rows_count": 0,
            "columns_count": 0,
            "columns": [],
            "sample_data": [],
            "keywords_detected": 0,
            "has_headers": False,
            "encoding": "utf-8",
            "errors": [error_msg]
        }

# Резервная функция (ваш старый код)
async def analyze_file_basic(file_path: Path, original_filename: str, file_extension: str) -> dict:
    """
    Базовый анализ файла (резервная функциональность)
    """
    analysis_result = {
        "filename": original_filename,
        "file_size": file_path.stat().st_size,
        "file_extension": file_extension,
        "upload_time": datetime.now().isoformat(),
        "rows_count": 0,
        "columns_count": 0,
        "columns": [],
        "sample_data": [],
        "keywords_detected": 0,
        "has_headers": False,
        "encoding": "utf-8",
        "errors": []
    }
    
    try:
        # Обрабатываем в зависимости от типа файла
        if file_extension == '.csv':
            df = await process_csv_file(file_path, analysis_result)
        elif file_extension in ['.xlsx', '.xls']:
            df = await process_excel_file(file_path, analysis_result)
        elif file_extension == '.txt':
            df = await process_txt_file(file_path, analysis_result)
        else:
            raise ValueError(f"Неподдерживаемый тип файла: {file_extension}")
        
        if df is not None and not df.empty:
            # Очищаем данные от некорректных значений
            df = df.replace([np.inf, -np.inf, np.nan], '')
            
            # Обновляем статистику
            analysis_result["rows_count"] = len(df)
            analysis_result["columns_count"] = len(df.columns)
            analysis_result["columns"] = list(df.columns)
            analysis_result["has_headers"] = detect_headers(df)
            analysis_result["keywords_detected"] = count_keywords(df)
            
            # Берем образец данных
            sample_size = min(5, len(df))
            sample_df = df.head(sample_size).fillna('')
            
            sample_data = []
            for _, row in sample_df.iterrows():
                clean_row = {}
                for col, value in row.items():
                    if pd.isna(value) or value in [np.inf, -np.inf]:
                        clean_row[str(col)] = ""
                    else:
                        clean_row[str(col)] = str(value)
                sample_data.append(clean_row)
            
            analysis_result["sample_data"] = sample_data
        
        return analysis_result
    
    except Exception as e:
        error_msg = f"Ошибка базового анализа: {str(e)}"
        analysis_result["errors"].append(error_msg)
        return analysis_result
    
async def process_csv_file(file_path: Path, analysis_result: dict) -> pd.DataFrame:
    """Обработка CSV файла с подробной диагностикой"""
    try:
        print(f"🔍 Начинаем обработку CSV файла: {file_path}")
        print(f"📊 Размер файла: {file_path.stat().st_size} байт")
        
        # Пробуем разные кодировки
        encodings = ['utf-8', 'cp1251', 'utf-8-sig', 'latin1']
        df = None
        
        for encoding in encodings:
            try:
                print(f"📋 Пробуем кодировку: {encoding}")
                
                # Пробуем автоопределение разделителя
                df = pd.read_csv(file_path, encoding=encoding, sep=None, engine='python', nrows=100)
                analysis_result["encoding"] = encoding
                print(f"✅ Успешно прочитано с {encoding}: {len(df)} строк, {len(df.columns)} колонок")
                
                # Если получили только одну колонку, пробуем разные разделители
                if len(df.columns) == 1:
                    print("⚠️ Обнаружена только одна колонка, пробуем другие разделители...")
                    for sep in [';', '\t', '|', ',']:
                        try:
                            df_test = pd.read_csv(file_path, encoding=encoding, sep=sep, nrows=100)
                            if len(df_test.columns) > 1:
                                df = df_test
                                print(f"✅ Найден лучший разделитель '{sep}': {len(df.columns)} колонок")
                                break
                        except Exception as sep_error:
                            print(f"❌ Разделитель '{sep}' не сработал: {sep_error}")
                            continue
                
                break
                
            except UnicodeDecodeError as decode_error:
                print(f"❌ Ошибка кодировки {encoding}: {decode_error}")
                continue
            except Exception as e:
                error_msg = f"Ошибка чтения CSV с кодировкой {encoding}: {str(e)}"
                print(f"❌ {error_msg}")
                analysis_result["errors"].append(error_msg)
                continue
        
        if df is None:
            raise ValueError("Не удалось прочитать CSV файл ни с одной из поддерживаемых кодировок")
        
        print(f"📊 Итоговая статистика CSV:")
        print(f"   - Строк: {len(df)}")
        print(f"   - Колонок: {len(df.columns)}")
        print(f"   - Названия колонок: {list(df.columns)}")
        print(f"   - Кодировка: {analysis_result.get('encoding', 'unknown')}")
        
        # Показываем образец данных
        if len(df) > 0:
            print("📋 Первые строки данных:")
            for i, row in df.head(3).iterrows():
                print(f"   Строка {i}: {row.to_dict()}")
        
        return df
    
    except Exception as e:
        error_msg = f"Ошибка обработки CSV: {str(e)}"
        print(f"💥 {error_msg}")
        analysis_result["errors"].append(error_msg)
        return None

async def process_excel_file(file_path: Path, analysis_result: dict) -> pd.DataFrame:
    """Обработка Excel файла с подробной диагностикой"""
    try:
        print(f"🔍 Начинаем обработку Excel файла: {file_path}")
        print(f"📊 Размер файла: {file_path.stat().st_size} байт")
        print(f"📁 Расширение: {file_path.suffix}")
        
        # Проверяем, что файл существует и читается
        if not file_path.exists():
            raise FileNotFoundError(f"Файл не найден: {file_path}")
        
        df = None
        
        # Пробуем разные подходы для чтения Excel
        if file_path.suffix.lower() == '.xlsx':
            print("📋 Пробуем читать .xlsx с openpyxl...")
            try:
                # Метод 1: Стандартный подход с openpyxl
                df = pd.read_excel(file_path, sheet_name=0, engine='openpyxl', nrows=100)
                print(f"✅ Успешно прочитано с openpyxl: {len(df)} строк, {len(df.columns)} колонок")
                
                # Получаем информацию о листах
                try:
                    workbook = openpyxl.load_workbook(file_path, read_only=True)
                    analysis_result["sheets"] = workbook.sheetnames
                    analysis_result["active_sheet"] = workbook.active.title if workbook.active else "Sheet1"
                    print(f"📄 Найдены листы: {workbook.sheetnames}")
                    workbook.close()
                except Exception as sheet_error:
                    print(f"⚠️ Не удалось получить информацию о листах: {sheet_error}")
                    analysis_result["errors"].append(f"Предупреждение: {sheet_error}")
                
            except Exception as openpyxl_error:
                print(f"❌ Ошибка с openpyxl: {openpyxl_error}")
                analysis_result["errors"].append(f"Ошибка openpyxl: {openpyxl_error}")
                
                # Метод 2: Пробуем без указания движка
                try:
                    print("📋 Пробуем читать без указания движка...")
                    df = pd.read_excel(file_path, sheet_name=0, nrows=100)
                    print(f"✅ Успешно прочитано без движка: {len(df)} строк")
                except Exception as no_engine_error:
                    print(f"❌ Ошибка без движка: {no_engine_error}")
                    analysis_result["errors"].append(f"Ошибка без движка: {no_engine_error}")
                    raise Exception(f"Не удалось прочитать .xlsx: {openpyxl_error}")
        
        elif file_path.suffix.lower() == '.xls':
            print("📋 Пробуем читать .xls...")
            try:
                # Для старых .xls файлов пробуем разные движки
                df = pd.read_excel(file_path, sheet_name=0, nrows=100)
                print(f"✅ Успешно прочитан .xls: {len(df)} строк, {len(df.columns)} колонок")
            except Exception as xls_error:
                print(f"❌ Ошибка чтения .xls: {xls_error}")
                analysis_result["errors"].append(f"Ошибка .xls: {xls_error}")
                raise Exception(f"Не удалось прочитать .xls: {xls_error}")
        
        # Проверяем результат
        if df is None:
            raise Exception("DataFrame остался None после всех попыток чтения")
        
        if df.empty:
            print("⚠️ DataFrame пустой")
            analysis_result["errors"].append("Файл не содержит данных")
            return df
        
        print(f"📊 Итоговая статистика:")
        print(f"   - Строк: {len(df)}")
        print(f"   - Колонок: {len(df.columns)}")
        print(f"   - Названия колонок: {list(df.columns)}")
        print(f"   - Типы данных: {df.dtypes.to_dict()}")
        
        # Показываем образец данных
        if len(df) > 0:
            print("📋 Первые строки данных:")
            for i, row in df.head(3).iterrows():
                print(f"   Строка {i}: {row.to_dict()}")
        
        return df
        
    except Exception as e:
        error_msg = f"Критическая ошибка обработки Excel: {str(e)}"
        print(f"💥 {error_msg}")
        analysis_result["errors"].append(error_msg)
        return None

async def process_txt_file(file_path: Path, analysis_result: dict) -> pd.DataFrame:
    """Обработка TXT файла"""
    try:
        # Пробуем разные кодировки для текстового файла
        encodings = ['utf-8', 'cp1251', 'utf-8-sig']
        content = None
        
        for encoding in encodings:
            try:
                with open(file_path, 'r', encoding=encoding) as f:
                    content = f.read()
                analysis_result["encoding"] = encoding
                break
            except UnicodeDecodeError:
                continue
        
        if content is None:
            raise ValueError("Не удалось прочитать TXT файл")
        
        # Разбиваем на строки и создаем DataFrame
        lines = [line.strip() for line in content.split('\n') if line.strip()]
        df = pd.DataFrame(lines, columns=['keyword'])
        
        return df
    
    except Exception as e:
        analysis_result["errors"].append(f"Ошибка обработки TXT: {str(e)}")
        return None

def detect_headers(df: pd.DataFrame) -> bool:
    """Определяем, есть ли заголовки в файле"""
    if df.empty:
        return False
    
    # Простая эвристика: если первая строка содержит только текст без чисел,
    # и отличается от остальных строк, то это заголовки
    first_row = df.iloc[0] if len(df) > 0 else None
    
    if first_row is None:
        return False
    
    # Проверяем, содержит ли первая строка типичные названия колонок
    common_headers = ['keyword', 'ключ', 'запрос', 'фраза', 'слово', 'частота', 'frequency', 'показы', 'impressions']
    
    for value in first_row.astype(str).str.lower():
        if any(header in value for header in common_headers):
            return True
    
    return False

def count_keywords(df: pd.DataFrame) -> int:
    """Подсчитываем количество уникальных ключевых слов"""
    if df.empty:
        return 0
    
    # Ищем колонку с ключевыми словами
    keyword_column = None
    
    # Проверяем названия колонок
    for col in df.columns:
        col_lower = str(col).lower()
        if any(word in col_lower for word in ['keyword', 'ключ', 'запрос', 'фраза', 'слово']):
            keyword_column = col
            break
    
    # Если не нашли по названию, берем первую колонку
    if keyword_column is None and len(df.columns) > 0:
        keyword_column = df.columns[0]
    
    if keyword_column is not None:
        # Подсчитываем уникальные непустые значения
        unique_keywords = df[keyword_column].dropna().nunique()
        return unique_keywords
    
    return 0

@app.get("/uploads/{upload_id}/info")
async def get_upload_info(upload_id: str):
    """Получение информации о загруженном файле"""
    file_path = Path("uploads") / upload_id
    
    if not file_path.exists():
        raise HTTPException(status_code=404, detail="Файл не найден")
    
    # Здесь можно вернуть сохраненную информацию о файле
    # Пока возвращаем базовую информацию
    return {
        "upload_id": upload_id,
        "file_size": file_path.stat().st_size,
        "upload_time": datetime.fromtimestamp(file_path.stat().st_mtime).isoformat()
    }