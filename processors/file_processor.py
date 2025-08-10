"""
Улучшенная версия file_processor.py с поддержкой профилей импорта
ЗАМЕНЯЕТ полностью существующий файл processors/file_processor.py
"""
import pandas as pd
import numpy as np
from pathlib import Path
from typing import Dict, List, Optional, Tuple
import re
from datetime import datetime

# Импортируем наш новый детектор профилей
try:
    from .import_profiles import FileProfileDetector, ImportProfile
except ImportError:
    # Fallback если модуль не найден
    print("⚠️ Модуль import_profiles не найден, используется базовая функциональность")
    FileProfileDetector = None
    ImportProfile = None

class EnhancedFileProcessor:
    """Файловый процессор с поддержкой профилей импорта"""
    
    def __init__(self):
        self.supported_formats = {'.csv', '.xlsx', '.xls', '.txt'}
        self.encoding_variants = ['utf-8', 'cp1251', 'utf-8-sig', 'latin1']
        
        # Инициализируем детектор профилей если доступен
        if FileProfileDetector:
            self.profile_detector = FileProfileDetector()
        else:
            self.profile_detector = None
    
    def process_file(self, file_path: Path) -> Dict:
        """
        Обрабатывает файл с автоматическим определением профиля
        """
        result = {
            'success': False,
            'file_info': {},
            'data': None,
            'profile_info': {},
            'column_mapping': {},
            'warnings': [],
            'errors': [],
            'processing_time': None
        }
        
        start_time = datetime.now()
        
        try:
            print(f"🔍 Начинаем обработку файла: {file_path}")
            
            # Получаем базовую информацию о файле
            file_info = self._get_file_info(file_path)
            result['file_info'] = file_info
            print(f"📊 Базовая информация получена: {file_info['file_size']} байт")
            
            # Загружаем сырые данные
            raw_df = self._load_data(file_path)
            
            if raw_df is not None and not raw_df.empty:
                print(f"✅ Данные загружены: {len(raw_df)} строк, {len(raw_df.columns)} колонок")
                
                # 🎯 НОВОЕ: Определяем профиль файла
                if self.profile_detector:
                    profile = self._detect_and_validate_profile(raw_df, file_path.name, result)
                    
                    if profile:
                        print(f"🎯 Обнаружен профиль: {profile.name}")
                        
                        # 🎯 НОВОЕ: Создаем маппинг колонок
                        column_mapping = self.profile_detector.map_columns(raw_df, profile)
                        result['column_mapping'] = column_mapping
                        print(f"🔗 Маппинг колонок: {column_mapping}")
                        
                        # 🎯 НОВОЕ: Преобразуем данные согласно профилю
                        transformed_df = self.profile_detector.transform_data(raw_df, profile, column_mapping)
                        print(f"🔄 Данные преобразованы: {len(transformed_df.columns)} стандартных колонок")
                        
                        # Обновляем информацию о профиле
                        result['profile_info'] = {
                            'detected_profile': profile.name,
                            'profile_description': profile.description,
                            'mapped_columns': len(column_mapping),
                            'total_columns': len(raw_df.columns),
                            'mapping_completeness': len(column_mapping) / len(raw_df.columns) * 100 if len(raw_df.columns) > 0 else 0
                        }
                        
                        # Анализируем преобразованные данные
                        analysis = self._analyze_transformed_data(transformed_df, raw_df, profile)
                        result['file_info'].update(analysis)
                        
                        result['data'] = transformed_df
                        result['success'] = True
                        
                    else:
                        # Если профиль не определен, используем базовый анализ
                        result['warnings'].append("Не удалось определить тип файла, используется базовый анализ")
                        analysis = self._analyze_data(raw_df)
                        result['file_info'].update(analysis)
                        result['data'] = raw_df
                        result['success'] = True
                else:
                    # Если детектор профилей недоступен
                    print("⚠️ Детектор профилей недоступен, используется базовый анализ")
                    result['warnings'].append("Используется базовый анализ файла")
                    analysis = self._analyze_data(raw_df)
                    result['file_info'].update(analysis)
                    result['data'] = raw_df
                    result['success'] = True
            else:
                result['errors'].append("Не удалось загрузить данные из файла")
        
        except Exception as e:
            error_msg = f"Ошибка обработки файла: {str(e)}"
            print(f"💥 {error_msg}")
            result['errors'].append(error_msg)
        
        finally:
            end_time = datetime.now()
            result['processing_time'] = (end_time - start_time).total_seconds()
            print(f"⏱️ Обработка завершена за {result['processing_time']:.2f} сек")
        
        return result
    
    def _detect_and_validate_profile(self, df: pd.DataFrame, filename: str, result: Dict) -> Optional[ImportProfile]:
        """Определяет и валидирует профиль файла"""
        
        if not self.profile_detector:
            return None
        
        print(f"🔍 Определяем профиль для файла: {filename}")
        
        # Определяем профиль
        profile = self.profile_detector.detect_profile(df, filename)
        
        if not profile:
            result['warnings'].append("Не удалось определить тип файла")
            return None
        
        print(f"✅ Профиль определен: {profile.name}")
        
        # Валидируем профиль
        column_mapping = self.profile_detector.map_columns(df, profile)
        
        # Проверяем обязательные поля
        missing_required = []
        for target_name, mapping in profile.column_mappings.items():
            if mapping.required and target_name not in column_mapping:
                missing_required.append(mapping.target_name)
        
        if missing_required:
            warning = f"Отсутствуют обязательные колонки: {', '.join(missing_required)}"
            result['warnings'].append(warning)
            print(f"⚠️ {warning}")
        
        # Проверяем качество маппинга
        mapping_quality = len(column_mapping) / len(profile.column_mappings) * 100 if len(profile.column_mappings) > 0 else 0
        
        if mapping_quality < 50:
            warning = f"Низкое качество распознавания структуры файла ({mapping_quality:.1f}%)"
            result['warnings'].append(warning)
            print(f"⚠️ {warning}")
        elif mapping_quality < 80:
            warning = f"Частичное распознавание структуры файла ({mapping_quality:.1f}%)"
            result['warnings'].append(warning)
            print(f"⚠️ {warning}")
        else:
            print(f"✅ Отличное качество распознавания: {mapping_quality:.1f}%")
        
        return profile
    
    def _analyze_transformed_data(self, transformed_df: pd.DataFrame, raw_df: pd.DataFrame, profile: ImportProfile) -> Dict:
        """Анализирует преобразованные данные"""
        
        print("📊 Анализируем преобразованные данные...")
        
        analysis = {
            'rows_count': len(transformed_df),
            'original_columns_count': len(raw_df.columns),
            'mapped_columns_count': len(transformed_df.columns),
            'columns': list(transformed_df.columns),
            'original_columns': list(raw_df.columns),
            'data_types': transformed_df.dtypes.astype(str).to_dict(),
            'profile_detected': profile.name,
            'sample_data': []
        }
        
        # Специальный анализ для ключевых слов
        if 'keyword' in transformed_df.columns:
            keywords = transformed_df['keyword'].dropna()
            analysis.update({
                'keywords_count': len(keywords),
                'unique_keywords': keywords.nunique(),
                'avg_keyword_length': keywords.str.len().mean() if len(keywords) > 0 else 0,
                'max_keyword_length': keywords.str.len().max() if len(keywords) > 0 else 0
            })
            print(f"🔑 Найдено ключевых слов: {len(keywords)} (уникальных: {keywords.nunique()})")
        
        # Анализ числовых полей
        numeric_stats = {}
        for col in transformed_df.select_dtypes(include=[np.number]).columns:
            series = transformed_df[col].dropna()
            if len(series) > 0:
                numeric_stats[col] = {
                    'min': float(series.min()),
                    'max': float(series.max()),
                    'mean': float(series.mean()),
                    'non_zero_count': int((series > 0).sum())
                }
                print(f"📈 {col}: мин={series.min()}, макс={series.max()}, среднее={series.mean():.2f}")
        
        analysis['numeric_stats'] = numeric_stats
        
        # Образец данных (первые 3 строки)
        sample_size = min(3, len(transformed_df))
        if sample_size > 0:
            # Очищаем данные от NaN для JSON сериализации
            sample_df = transformed_df.head(sample_size).fillna('')
            
            # Преобразуем все в строки для безопасности
            sample_data = []
            for _, row in sample_df.iterrows():
                clean_row = {}
                for col, value in row.items():
                    if pd.isna(value) or value in [np.inf, -np.inf]:
                        clean_row[str(col)] = ""
                    else:
                        clean_row[str(col)] = str(value)
                sample_data.append(clean_row)
            
            analysis['sample_data'] = sample_data
        
        print(f"✅ Анализ завершен: {analysis['rows_count']} строк, {analysis['mapped_columns_count']} колонок")
        return analysis
    
    def _load_data(self, file_path: Path) -> Optional[pd.DataFrame]:
        """Загружает данные из файла"""
        extension = file_path.suffix.lower()
        
        print(f"📂 Загружаем файл {extension}: {file_path.name}")
        
        if extension == '.csv':
            return self._load_csv(file_path)
        elif extension in ['.xlsx', '.xls']:
            return self._load_excel(file_path)
        elif extension == '.txt':
            return self._load_txt(file_path)
        else:
            raise ValueError(f"Неподдерживаемый формат файла: {extension}")
    
    def _load_csv(self, file_path: Path) -> Optional[pd.DataFrame]:
        """Загружает CSV с автоопределением параметров"""
        print(f"📋 Обрабатываем CSV файл...")
        
        for encoding in self.encoding_variants:
            try:
                print(f"🔤 Пробуем кодировку: {encoding}")
                
                # Пробуем автоопределение разделителя
                df = pd.read_csv(file_path, encoding=encoding, sep=None, engine='python')
                
                # Если одна колонка, пробуем другие разделители
                if len(df.columns) == 1:
                    print("🔍 Одна колонка найдена, пробуем другие разделители...")
                    for sep in [';', '\t', '|', ',']:
                        try:
                            df_test = pd.read_csv(file_path, encoding=encoding, sep=sep)
                            if len(df_test.columns) > 1:
                                df = df_test
                                print(f"✅ Найден разделитель '{sep}': {len(df.columns)} колонок")
                                break
                        except:
                            continue
                
                print(f"✅ CSV загружен: {len(df)} строк, {len(df.columns)} колонок, кодировка {encoding}")
                return df
                
            except UnicodeDecodeError:
                print(f"❌ Кодировка {encoding} не подходит")
                continue
            except Exception as e:
                print(f"❌ Ошибка с кодировкой {encoding}: {e}")
                continue
        
        print("💥 Не удалось загрузить CSV файл")
        return None
    
    def _load_excel(self, file_path: Path) -> Optional[pd.DataFrame]:
        """Загружает Excel файл"""
        try:
            print(f"📊 Загружаем Excel файл...")
            df = pd.read_excel(file_path, sheet_name=0)
            print(f"✅ Excel загружен: {len(df)} строк, {len(df.columns)} колонок")
            return df
        except Exception as e:
            print(f"💥 Ошибка загрузки Excel: {e}")
            return None
    
    def _load_txt(self, file_path: Path) -> Optional[pd.DataFrame]:
        """Загружает TXT как список ключевых слов"""
        print(f"📄 Загружаем TXT файл...")
        
        for encoding in self.encoding_variants:
            try:
                with open(file_path, 'r', encoding=encoding) as f:
                    lines = f.readlines()
                
                keywords = [line.strip() for line in lines if line.strip()]
                df = pd.DataFrame(keywords, columns=['keyword'])
                print(f"✅ TXT загружен: {len(df)} ключевых слов, кодировка {encoding}")
                return df
                
            except UnicodeDecodeError:
                print(f"❌ Кодировка {encoding} не подходит для TXT")
                continue
            except Exception as e:
                print(f"❌ Ошибка с кодировкой {encoding}: {e}")
                continue
        
        print("💥 Не удалось загрузить TXT файл")
        return None
    
    def _get_file_info(self, file_path: Path) -> Dict:
        """Получает базовую информацию о файле"""
        stat = file_path.stat()
        return {
            'filename': file_path.name,
            'file_size': stat.st_size,
            'file_size_mb': round(stat.st_size / (1024 * 1024), 2),
            'file_extension': file_path.suffix.lower(),
            'created_time': datetime.fromtimestamp(stat.st_ctime).isoformat(),
            'modified_time': datetime.fromtimestamp(stat.st_mtime).isoformat()
        }
    
    def _analyze_data(self, df: pd.DataFrame) -> Dict:
        """Базовый анализ данных (для случаев без профиля)"""
        print("📊 Базовый анализ данных...")
        
        # Очищаем данные для образца
        sample_size = min(3, len(df))
        sample_data = []
        
        if sample_size > 0:
            sample_df = df.head(sample_size).fillna('')
            for _, row in sample_df.iterrows():
                clean_row = {}
                for col, value in row.items():
                    if pd.isna(value) or value in [np.inf, -np.inf]:
                        clean_row[str(col)] = ""
                    else:
                        clean_row[str(col)] = str(value)
                sample_data.append(clean_row)
        
        return {
            'rows_count': len(df),
            'columns_count': len(df.columns),
            'columns': list(df.columns),
            'data_types': df.dtypes.astype(str).to_dict(),
            'sample_data': sample_data,
            'keywords_count': len(df) if len(df.columns) > 0 else 0
        }

# Функции для интеграции с существующим FastAPI кодом
def create_enhanced_processor():
    """Создает улучшенный процессор для использования в FastAPI"""
    return EnhancedFileProcessor()

# ЗАМЕНИТЬ функцию analyze_file_with_profile на эту:
def analyze_file_with_profile(file_path: Path, original_filename: str) -> Dict:
    """Анализирует файл с поддержкой профилей - ИСПРАВЛЕНА JSON сериализация"""
    print(f"🚀 Запускаем анализ файла с профилями: {original_filename}")
    
    processor = EnhancedFileProcessor()
    result = processor.process_file(file_path)
    
    if result['success']:
        file_info = convert_numpy_types(result['file_info'].copy())
        
        file_info.update({
            'filename': original_filename,
            'upload_time': datetime.now().isoformat(),
            'encoding': 'utf-8',
            'errors': result['warnings'] + result['errors'],
            'profile_info': convert_numpy_types(result.get('profile_info', {})),
            'column_mapping': result.get('column_mapping', {})
        })
        
        print(f"✅ Анализ завершен успешно: {file_info.get('rows_count', 0)} строк")
        return file_info
    else:
        print(f"💥 Анализ завершен с ошибками: {result['errors']}")
        return {
            'filename': original_filename,
            'upload_time': datetime.now().isoformat(),
            'errors': result['errors'],
            'rows_count': 0,
            'columns_count': 0
        }

# Обратная совместимость с существующим кодом
class FileProcessor(EnhancedFileProcessor):
    """Алиас для обратной совместимости"""
    pass

# ДОБАВИТЬ В КОНЕЦ файла processors/file_processor.py:

def convert_numpy_types(obj):
    """Конвертирует NumPy типы в обычные Python типы"""
    import numpy as np
    
    if isinstance(obj, dict):
        return {key: convert_numpy_types(value) for key, value in obj.items()}
    elif isinstance(obj, list):
        return [convert_numpy_types(item) for item in obj]
    elif isinstance(obj, np.integer):
        return int(obj)
    elif isinstance(obj, np.floating):
        return float(obj)
    elif isinstance(obj, np.ndarray):
        return obj.tolist()
    elif pd.isna(obj):
        return None
    elif obj in [np.inf, -np.inf]:
        return None
    else:
        return obj
