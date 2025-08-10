"""
Система профилей для импорта файлов с ключевыми словами
Поддерживает разные источники данных и форматы
"""

from dataclasses import dataclass
from typing import Dict, List, Optional, Union, Callable
import pandas as pd
import re

@dataclass
class ColumnMapping:
    """Описание маппинга колонки"""
    source_names: List[str]  # Возможные названия в файле
    target_name: str         # Унифицированное название
    data_type: str          # 'text', 'number', 'currency', 'percentage'
    required: bool = False   # Обязательное поле
    validator: Optional[Callable] = None  # Функция валидации
    transformer: Optional[Callable] = None  # Функция преобразования

@dataclass 
class ImportProfile:
    """Профиль импорта для определенного типа файлов"""
    name: str
    description: str
    column_mappings: Dict[str, ColumnMapping]
    file_indicators: List[str]  # Признаки этого типа файла
    default_encoding: str = 'utf-8'
    separator_hints: List[str] = None

class FileProfileDetector:
    """Детектор профилей файлов на основе содержимого"""
    
    def __init__(self):
        self.profiles = self._create_default_profiles()
    
    def _create_default_profiles(self) -> Dict[str, ImportProfile]:
        """Создает набор стандартных профилей импорта"""
        
        profiles = {}
        
        # 🎯 Профиль для Яндекс.Wordstat (XLSX/CSV) - ПРИОРИТЕТ 1
        profiles['yandex_wordstat'] = ImportProfile(
            name="Яндекс.Wordstat",
            description="Экспорт из Яндекс.Wordstat или планировщика ключевых слов",
            file_indicators=[
                "Формулировка", "Число запросов", "wordstat", "вордстат"
            ],
            column_mappings={
                'keyword': ColumnMapping(
                    source_names=["Формулировка", "Ключевая фраза", "Ключевое слово"],
                    target_name="keyword",
                    data_type="text",
                    required=True
                ),
                'frequency': ColumnMapping(
                    source_names=["Число запросов", "Частотность", "Показов в месяц"],
                    target_name="frequency",
                    data_type="number",
                    transformer=lambda x: self._parse_number(x)
                )
            }
        )
        
        # 🎯 Профиль для Bukvarix Desktop CSV - ПРИОРИТЕТ 2
        profiles['bukvarix_desktop_csv'] = ImportProfile(
            name="Bukvarix Desktop",
            description="Экспорт из программы Bukvarix Desktop (CSV)",
            file_indicators=[
                "Широкая частотность", "!Точная !частотность", '"!Точная !частотность"',
                "Ключевое слово;Слов;Символов"
            ],
            default_encoding='cp1251',
            separator_hints=[';'],
            column_mappings={
                'keyword': ColumnMapping(
                    source_names=["Ключевое слово"],
                    target_name="keyword",
                    data_type="text",
                    required=True
                ),
                'words_count': ColumnMapping(
                    source_names=["Слов"],
                    target_name="words_count",
                    data_type="number"
                ),
                'chars_count': ColumnMapping(
                    source_names=["Символов"],
                    target_name="chars_count",
                    data_type="number"
                ),
                'frequency_wide': ColumnMapping(
                    source_names=["Широкая частотность"],
                    target_name="frequency_wide",
                    data_type="number",
                    transformer=lambda x: self._parse_bukvarix_frequency(x)
                ),
                'frequency_exact': ColumnMapping(
                    source_names=["Точная частотность", '"!Точная !частотность"', "!Точная !частотность"],
                    target_name="frequency_exact",
                    data_type="number",
                    transformer=lambda x: self._parse_bukvarix_frequency(x)
                )
            }
        )
        
        # 🎯 Профиль для Bukvarix.com CSV - ПРИОРИТЕТ 3
        profiles['bukvarix_online'] = ImportProfile(
            name="Bukvarix.com",
            description="Экспорт из онлайн сервиса Bukvarix.com",
            file_indicators=[
                "Частотность Весь мир", "!Частотность !Весь !мир", '"!Частотность !Весь !мир"'
            ],
            separator_hints=[';'],
            column_mappings={
                'keyword': ColumnMapping(
                    source_names=["Ключевое слово"],
                    target_name="keyword",
                    data_type="text",
                    required=True
                ),
                'words_count': ColumnMapping(
                    source_names=["Слов"],
                    target_name="words_count",
                    data_type="number"
                ),
                'chars_count': ColumnMapping(
                    source_names=["Символов"],
                    target_name="chars_count",
                    data_type="number"
                ),
                'frequency_global': ColumnMapping(
                    source_names=["Частотность Весь мир"],
                    target_name="frequency_global",
                    data_type="number",
                    transformer=lambda x: self._parse_bukvarix_frequency(x)
                ),
                'frequency_exact': ColumnMapping(
                    source_names=["!Частотность !Весь !мир", '"!Частотность !Весь !мир"'],
                    target_name="frequency_exact",
                    data_type="number",
                    transformer=lambda x: self._parse_bukvarix_frequency(x)
                )
            }
        )
        
        # 🎯 Профиль для Bukvarix Desktop TXT - ПРИОРИТЕТ 4
        profiles['bukvarix_desktop_txt'] = ImportProfile(
            name="Bukvarix Desktop (TXT)",
            description="Простой список ключевых слов из Bukvarix Desktop",
            file_indicators=[
                "bukvarix", "desktop", ".txt", "геофизическим", "по геофизическим"
            ],
            column_mappings={
                'keyword': ColumnMapping(
                    source_names=["keyword", "ключевое слово", "фраза"],
                    target_name="keyword",
                    data_type="text",
                    required=True
                )
            }
        )
        
        # Профиль для Key Collector 4
        profiles['key_collector'] = ImportProfile(
            name="Key Collector 4",
            description="Экспорт из программы Key Collector 4",
            file_indicators=[
                "Ключевая фраза", "Частота «!»", "KEI", "Конкурентность",
                "Региональность", "Стоп-слова"
            ],
            column_mappings={
                'keyword': ColumnMapping(
                    source_names=["Ключевая фраза", "Ключевое слово", "Фраза", "Запрос"],
                    target_name="keyword",
                    data_type="text",
                    required=True
                ),
                'frequency': ColumnMapping(
                    source_names=["Частота «!»", "Частота", "Показы в месяц", "Frequency"],
                    target_name="frequency",
                    data_type="number",
                    transformer=lambda x: self._parse_number(x)
                ),
                'kei': ColumnMapping(
                    source_names=["KEI", "Эффективность"],
                    target_name="kei",
                    data_type="number"
                ),
                'competition': ColumnMapping(
                    source_names=["Конкурентность", "Конкуренция", "Competition"],
                    target_name="competition",
                    data_type="number"
                ),
                'regionality': ColumnMapping(
                    source_names=["Региональность", "Регион"],
                    target_name="regionality",
                    data_type="percentage"
                )
            }
        )
        
        # Профиль для Яндекс.Директ
        profiles['yandex_direct'] = ImportProfile(
            name="Яндекс.Директ",
            description="Экспорт статистики из Яндекс.Директ",
            file_indicators=[
                "Ключевое слово", "Показы", "Клики", "CTR", "Ср. цена клика",
                "Расход", "Конверсии", "Цена конверсии"
            ],
            column_mappings={
                'keyword': ColumnMapping(
                    source_names=["Ключевое слово", "Ключевая фраза"],
                    target_name="keyword", 
                    data_type="text",
                    required=True
                ),
                'impressions': ColumnMapping(
                    source_names=["Показы", "Impressions"],
                    target_name="impressions",
                    data_type="number"
                ),
                'clicks': ColumnMapping(
                    source_names=["Клики", "Clicks"],
                    target_name="clicks", 
                    data_type="number"
                ),
                'ctr': ColumnMapping(
                    source_names=["CTR", "Кликабельность"],
                    target_name="ctr",
                    data_type="percentage"
                ),
                'cpc': ColumnMapping(
                    source_names=["Ср. цена клика", "CPC", "Цена клика"],
                    target_name="cpc",
                    data_type="currency"
                ),
                'cost': ColumnMapping(
                    source_names=["Расход", "Стоимость", "Cost"],
                    target_name="cost",
                    data_type="currency"
                )
            }
        )
        
        # Профиль для Google Ads
        profiles['google_ads'] = ImportProfile(
            name="Google Ads",
            description="Экспорт из Google Ads (Keyword Planner или отчеты)",
            file_indicators=[
                "Keyword", "Avg. monthly searches", "Competition", "Top of page bid",
                "Ad impression share", "Search volume"
            ],
            column_mappings={
                'keyword': ColumnMapping(
                    source_names=["Keyword", "Search term"],
                    target_name="keyword",
                    data_type="text", 
                    required=True
                ),
                'search_volume': ColumnMapping(
                    source_names=["Avg. monthly searches", "Search volume", "Monthly searches"],
                    target_name="search_volume",
                    data_type="number"
                ),
                'competition': ColumnMapping(
                    source_names=["Competition", "Competition (indexed value)"],
                    target_name="competition_level",
                    data_type="text"
                ),
                'top_page_bid': ColumnMapping(
                    source_names=["Top of page bid (high range)", "Suggested bid"],
                    target_name="suggested_bid",
                    data_type="currency"
                )
            }
        )
        
        # Универсальный профиль для простых списков (ПОСЛЕДНИЙ!)
        profiles['simple_list'] = ImportProfile(
            name="Простой список",
            description="Текстовый файл или простая таблица с ключевыми словами",
            file_indicators=["keyword", "ключ", "запрос", "фраза"],
            column_mappings={
                'keyword': ColumnMapping(
                    source_names=["keyword", "ключ", "запрос", "фраза", "слово", "term"],
                    target_name="keyword",
                    data_type="text",
                    required=True
                )
            }
        )
        
        return profiles
    
    def detect_profile(self, df: pd.DataFrame, filename: str = "") -> Optional[ImportProfile]:
        """
        Определяет наиболее подходящий профиль для данного файла
        УЛУЧШЕННАЯ ЛОГИКА с приоритетами
        """
        if df.empty:
            return None
        
        print(f"🔍 Определяем профиль для файла: {filename}")
        print(f"📊 Колонки файла: {list(df.columns)}")
        
        # Получаем все названия колонок
        columns_str = ' '.join([str(col) for col in df.columns])
        
        # Анализируем содержимое первых строк
        sample_content = ""
        if len(df) > 0:
            for i in range(min(3, len(df))):
                sample_content += ' '.join([str(val) for val in df.iloc[i] if pd.notna(val)])
        
        # Объединяем всю информацию
        all_content = f"{filename} {columns_str} {sample_content}".lower()
        
        print(f"🔍 Анализируем контент: {all_content[:200]}...")
        
        # Проверяем профили в порядке приоритета (от специфичных к общим)
        profile_checks = [
            # 1. Яндекс.Wordstat (самый специфичный)
            ('yandex_wordstat', ['формулировка', 'число запросов']),
            
            # 2. Bukvarix Desktop CSV (специфичные колонки)
            ('bukvarix_desktop_csv', ['широкая частотность', '!точная !частотность', 'символов']),
            
            # 3. Bukvarix.com (онлайн версия)
            ('bukvarix_online', ['частотность весь мир', '!частотность !весь !мир']),
            
            # 4. Bukvarix Desktop TXT (по имени файла и содержимому)
            ('bukvarix_desktop_txt', ['bukvarix', 'desktop', '.txt', 'геофизическим']),
            
            # 5. Key Collector
            ('key_collector', ['ключевая фраза', 'частота «!»', 'kei', 'конкурентность']),
            
            # 6. Яндекс.Директ
            ('yandex_direct', ['показы', 'клики', 'ctr', 'ср. цена клика']),
            
            # 7. Google Ads
            ('google_ads', ['keyword', 'avg. monthly searches', 'competition', 'top of page bid']),
        ]
        
        # Проверяем каждый профиль
        for profile_name, indicators in profile_checks:
            score = 0
            matched_indicators = []
            
            for indicator in indicators:
                if indicator in all_content:
                    score += 1
                    matched_indicators.append(indicator)
            
            # Если найдены совпадения - это наш профиль
            if score > 0:
                print(f"✅ Найден профиль: {profile_name}")
                print(f"🎯 Совпадения: {matched_indicators}")
                return self.profiles[profile_name]
        
        # Если ничего специфичного не найдено, возвращаем простой список
        print("📋 Используем профиль 'Простой список'")
        return self.profiles['simple_list']
    
    def map_columns(self, df: pd.DataFrame, profile: ImportProfile) -> Dict[str, str]:
        """
        Создает маппинг колонок файла на стандартные названия
        
        Returns:
            Dict: {стандартное_название: колонка_в_файле}
        """
        column_mapping = {}
        df_columns_lower = {col: str(col).lower().strip() for col in df.columns}
        
        for target_name, mapping in profile.column_mappings.items():
            # Ищем наилучшее совпадение среди исходных названий
            best_match = None
            best_score = 0
            
            for source_name in mapping.source_names:
                source_lower = source_name.lower().strip()
                
                for actual_col, actual_col_lower in df_columns_lower.items():
                    # Точное совпадение
                    if source_lower == actual_col_lower:
                        best_match = actual_col
                        best_score = 100
                        break
                    
                    # Частичное совпадение 
                    if source_lower in actual_col_lower or actual_col_lower in source_lower:
                        score = len(source_lower) / max(len(actual_col_lower), len(source_lower)) * 50
                        if score > best_score:
                            best_match = actual_col
                            best_score = score
                
                if best_score == 100:  # Точное совпадение найдено
                    break
            
            if best_match:
                column_mapping[target_name] = best_match
        
        return column_mapping
    
    def transform_data(self, df: pd.DataFrame, profile: ImportProfile, column_mapping: Dict[str, str]) -> pd.DataFrame:
        """
        Преобразует данные согласно профилю
        """
        transformed_df = pd.DataFrame()
        
        for target_name, source_column in column_mapping.items():
            if source_column in df.columns:
                mapping = profile.column_mappings[target_name]
                
                # Копируем данные
                transformed_df[target_name] = df[source_column].copy()
                
                # Применяем преобразования
                if mapping.transformer:
                    transformed_df[target_name] = transformed_df[target_name].apply(
                        lambda x: mapping.transformer(x) if pd.notna(x) else x
                    )
                
                # Применяем валидацию
                if mapping.validator:
                    mask = transformed_df[target_name].apply(
                        lambda x: mapping.validator(x) if pd.notna(x) else True
                    )
                    if not mask.all():
                        print(f"⚠️ Найдены некорректные данные в колонке {target_name}")
        
        return transformed_df
    
    def _parse_number(self, value) -> Optional[float]:
        """Парсит числовые значения из разных форматов"""
        if pd.isna(value):
            return None
            
        # Убираем пробелы и преобразуем в строку
        str_val = str(value).strip()
        
        # Убираем разделители тысяч и заменяем запятые на точки
        str_val = re.sub(r'[^\d.,+-]', '', str_val)
        str_val = str_val.replace(',', '.')
        
        try:
            return float(str_val)
        except:
            return None
    
    def _parse_bukvarix_frequency(self, value) -> Optional[float]:
        """Парсит частотность из формата Bukvarix"""
        if pd.isna(value):
            return None
        
        # Убираем кавычки и восклицательные знаки
        str_val = str(value).strip().replace('"', '').replace('!', '').replace(' ', '')
        
        # Если пустая строка или дефис
        if not str_val or str_val == '-':
            return 0
        
        try:
            # Убираем разделители тысяч и заменяем запятые на точки
            str_val = re.sub(r'[^\d.,+-]', '', str_val)
            str_val = str_val.replace(',', '.')
            return float(str_val)
        except:
            return None

# Пример использования
if __name__ == "__main__":
    detector = FileProfileDetector()
    
    # Тестовые данные
    test_df = pd.DataFrame({
        'Ключевая фраза': ['купить телефон', 'смартфон цена'],
        'Частота «!»': ['1000', '500'],
        'KEI': [2.5, 1.8]
    })
    
    # Определяем профиль
    profile = detector.detect_profile(test_df)
    print(f"Обнаружен профиль: {profile.name}")
    
    # Создаем маппинг
    mapping = detector.map_columns(test_df, profile)
    print(f"Маппинг колонок: {mapping}")
    
    # Преобразуем данные
    transformed = detector.transform_data(test_df, profile, mapping)
    print(f"Преобразованные данные:\n{transformed}")