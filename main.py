"""
Главный файл приложения
"""
import uvicorn
from pathlib import Path

# Создаём папки если их нет
for folder in ['data', 'uploads', 'exports', 'logs']:
    Path(folder).mkdir(exist_ok=True)

if __name__ == "__main__":
    uvicorn.run(
        "web_app.app:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )