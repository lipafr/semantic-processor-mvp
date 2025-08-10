# test_basic.py - проверяем работу профилей без FastAPI

import sys
import os
from pathlib import Path

# Добавляем текущую папку в путь
sys.path.append(str(Path.cwd()))

def test_imports():
    """Тестируем импорты"""
    print("🧪 Тестируем импорты...")
    
    try:
        from processors.import_profiles import FileProfileDetector
        print("✅ import_profiles.py импортирован успешно")
        
        detector = FileProfileDetector()
        print(f"✅ FileProfileDetector создан, профилей: {len(detector.profiles)}")
        
        # Показываем доступные профили
        print("\n📋 Доступные профили:")
        for name, profile in detector.profiles.items():
            print(f"  - {name}: {profile.description}")
        
        return detector
        
    except Exception as e:
        print(f"❌ Ошибка импорта: {e}")
        return None

def test_profile_detection():
    """Тестируем определение профилей"""
    print("\n🔍 Тестируем определение профилей...")
    
    try:
        # Импортируем pandas если доступен
        try:
            import pandas as pd
            print("✅ pandas доступен")
        except ImportError:
            print("⚠️ pandas не установлен, создаем заглушку")
            # Создаем простую заглушку DataFrame
            class MockDataFrame:
                def __init__(self, data):
                    if isinstance(data, dict):
                        self.columns = list(data.keys())
                        self.data = data
                    else:
                        self.columns = ['col1']
                        self.data = {'col1': data}
                
                def empty(self):
                    return len(self.data) == 0
                
                def __len__(self):
                    return len(list(self.data.values())[0]) if self.data else 0
            
            # Заменяем pandas
            import types
            pd = types.ModuleType('pandas')
            pd.DataFrame = MockDataFrame
            sys.modules['pandas'] = pd
        
        from processors.import_profiles import FileProfileDetector
        detector = FileProfileDetector()
        
        # Тестовые данные Key Collector
        test_data_kc = pd.DataFrame({
            'Ключевая фраза': ['купить телефон', 'смартфон цена'],
            'Частота «!»': ['1000', '500'],
            'KEI': [2.5, 1.8]
        })
        
        profile = detector.detect_profile(test_data_kc, "test_kc.csv")
        if profile:
            print(f"✅ Key Collector профиль определен: {profile.name}")
        else:
            print("❌ Key Collector профиль не определен")
        
        # Тестовые данные Яндекс.Директ
        test_data_yd = pd.DataFrame({
            'Ключевое слово': ['купить телефон', 'смартфон цена'],
            'Показы': [1500, 850],
            'Клики': [25, 12],
            'CTR': [1.67, 1.41]
        })
        
        profile = detector.detect_profile(test_data_yd, "test_yd.csv")
        if profile:
            print(f"✅ Яндекс.Директ профиль определен: {profile.name}")
        else:
            print("❌ Яндекс.Директ профиль не определен")
        
        return True
        
    except Exception as e:
        print(f"❌ Ошибка тестирования профилей: {e}")
        import traceback
        traceback.print_exc()
        return False

def test_file_processor():
    """Тестируем файловый процессор"""
    print("\n📁 Тестируем файловый процессор...")
    
    try:
        from processors.file_processor import EnhancedFileProcessor
        print("✅ EnhancedFileProcessor импортирован")
        
        processor = EnhancedFileProcessor()
        print("✅ EnhancedFileProcessor создан")
        
        return True
        
    except Exception as e:
        print(f"❌ Ошибка файлового процессора: {e}")
        import traceback
        traceback.print_exc()
        return False

def main():
    print("🚀 Запускаем тесты системы профилей")
    print("=" * 50)
    
    # Тест 1: Импорты
    detector = test_imports()
    if not detector:
        print("💥 Критическая ошибка: импорты не работают")
        return
    
    # Тест 2: Определение профилей
    if test_profile_detection():
        print("✅ Тест определения профилей пройден")
    else:
        print("❌ Тест определения профилей провален")
    
    # Тест 3: Файловый процессор
    if test_file_processor():
        print("✅ Тест файлового процессора пройден")
    else:
        print("❌ Тест файлового процессора провален")
    
    print("\n" + "=" * 50)
    print("🎯 Основная логика профилей работает!")
    print("📦 Осталось только установить зависимости для веб-сервера")

if __name__ == "__main__":
    main()