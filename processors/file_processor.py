"""
Модуль для обработки файлов с ключевыми словами
"""
import pandas as pd
import numpy as np
from pathlib import Path
from typing import Dict, List, Optional, Tuple
import re
from datetime import datetime

class FileProcessor:
    """Основной класс для обработки файлов с ключевыми словами"""
    
    def __init__(self):
        self.supported_formats = {'.csv', '.xlsx', '.xls', '.txt'}
        self.encoding_variants = ['utf-8', 'cp1251', 'utf-8-sig', 'latin1']
    
    def process_file(self, file_path: Path) -> Dict:
        """
        Обрабатывает файл и возвращает структурированную информацию
        
        Args:
            file_path: Путь к файлу
            
        Returns:
            Dict с информацией о файле и его содержимом
        """
        result = {
            'success': False,
            'file_info': {},
            'data': None,
            'errors': [],
            'processing_time': None
        }
        
        start_time = datetime.now()
        
        try:
            # Проверяем существование файла
            if not file_path.exists():
                result['errors'].append(f"Файл не найден: {file_path}")
                return result
            
            # Получаем базовую информацию о файле
            file_info = self._get_file_info(file_path)
            result['file_info'] = file_info
            
            # Загружаем данные в зависимости от формата
            df = self._load_data(file_path)
            
            if df is not None and not df.empty:
                # Анализируем данные
                analysis = self._analyze_data(df)
                result['file_info'].update(analysis)
                result['data'] = df
                result['success'] = True
            else:
                result['errors'].append("Не удалось загрузить данные из файла")
        
        except Exception as e:
            result['errors'].append(f"Ошибка обработки файла: {str(e)}")
        
        finally:
            end_time = datetime.now()
            result['processing_time'] = (end_time - start_time).total_seconds()
        
        return result
    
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
    
    def _load_data(self, file_path: Path) -> Optional[pd.DataFrame]:
        """Загружает данные из файла в DataFrame"""
        extension = file_path.suffix.lower()
        
        if extension == '.csv':
            return self._load_csv(file_path)
        elif extension in ['.xlsx', '.xls']:
            return self._load_excel(file_path)
        elif extension == '.txt':
            return self._load_txt(file_path)
        else:
            raise ValueError(f"Неподдерживаемый формат файла: {extension}")
    
    def _load_csv(self, file_path: Path) -> Optional[pd.DataFrame]:
        """Загружает CSV файл с автоопределением кодировки и разделителя"""
        for encoding in self.encoding_variants:
            try:
                # Пробуем автоопределение разделителя
                df = pd.read_csv(file_path, encoding=encoding, sep=None, engine='python')
                
                # Если получили только одну колонку, пробуем другие разделители
                if len(df.columns) == 1:
                    for sep in [';', '\t', '|', ',']:
                        try:
                            df_test = pd.read_csv(file_path, encoding=encoding, sep=sep)
                            if len(df_test.columns) > 1:
                                df = df_test
                                break
                        except:
                            continue
                
                return df
            except UnicodeDecodeError:
                continue
            except Exception:
                continue
        
        return None
    
    def _load_excel(self, file_path: Path) -> Optional[pd.DataFrame]:
        """Загружает Excel файл"""
        try:
            # Пробуем загрузить первый лист
            df = pd.read_excel(file_path, sheet_name=0)
            return df
        except Exception:
            return None
    
    def _load_txt(self, file_path: Path) -> Optional[pd.DataFrame]:
        """Загружает TXT файл как список ключевых слов"""
        for encoding in self.encoding_variants:
            try:
                with open(file_path, 'r', encoding=encoding) as f:
                    lines = f.readlines()
                
                # Очищаем строки от лишних символов
                keywords = [line.strip() for line in lines if line.strip()]
                
                # Создаем DataFrame с одной колонкой
                df = pd.DataFrame(keywords, columns=['keyword'])
                return df
            except UnicodeDecodeError:
                continue
            except Exception:
                continue
        
        return None
    
    def _analyze_data(self, df: pd.DataFrame) -> Dict:
        """Анализирует загруженные данные"""
        analysis = {
            'rows_count': len(df),
            'columns_count': len(df.columns),
            'columns': list(df.columns),
            'data_types': df.dtypes.astype(str).to_dict(),
            'has_headers': self._detect_headers(df),
            'keyword_column': self._detect_keyword_column(df),
            'keywords_count': 0,
            'unique_keywords': 0,
            'empty_rows': 0,
            'sample_data': []
        }
        
        # Подсчитываем статистику
        analysis['empty_rows'] = df.isnull().all(axis=1).sum()
        
        # Определяем колонку с ключевыми словами
        keyword_col = analysis['keyword_column']
        if keyword_col:
            keywords_series = df[keyword_col].dropna()
            analysis['keywords_count'] = len(keywords_series)
            analysis['unique_keywords'] = keywords_series.nunique()
        
        # Берем образец данных (первые 5 строк)
        sample_size = min(5, len(df))
        analysis['sample_data'] = df.head(sample_size).fillna('').to_dict('records')
        
        return analysis
    
    def _detect_headers(self, df: pd.DataFrame) -> bool:
        """Определяет наличие заголовков в данных"""
        if df.empty:
            return False
        
        # Проверяем, содержит ли первая строка типичные названия для ключевых слов
        first_row = df.iloc[0].astype(str).str.lower()
        header_keywords = [
            'keyword', 'ключ', 'запрос', 'фраза', 'слово', 'query',
            'частота', 'frequency', 'показы', 'impressions', 'cpc', 'цена'
        ]
        
        for value in first_row:
            if any(keyword in value for keyword in header_keywords):
                return True
        
        return False
    
    def _detect_keyword_column(self, df: pd.DataFrame) -> Optional[str]:
        """Определяет колонку с ключевыми словами"""
        if df.empty:
            return None
        
        # Ищем по названию колонки
        for col in df.columns:
            col_lower = str(col).lower()
            if any(word in col_lower for word in ['keyword', 'ключ', 'запрос', 'фраза', 'слово', 'query']):
                return col
        
        # Если не нашли по названию, ищем колонку с наибольшим количеством текстовых данных
        text_scores = {}
        for col in df.columns:
            # Подсчитываем количество строковых значений
            text_count = df[col].astype(str).apply(lambda x: len(x.split()) > 0).sum()
            text_scores[col] = text_count
        
        if text_scores:
            return max(text_scores, key=text_scores.get)
        
        # Если ничего не нашли, возвращаем первую колонку
        return df.columns[0] if len(df.columns) > 0 else None

# Пример использования
if __name__ == "__main__":
    processor = FileProcessor()
    
    # Тестируем на примере файла
    test_file = Path("data/test_keywords.csv")
    if test_file.exists():
        result = processor.process_file(test_file)
        print("Результат обработки:")
        print(f"Успех: {result['success']}")
        print(f"Информация о файле: {result['file_info']}")
        if result['errors']:
            print(f"Ошибки: {result['errors']}")