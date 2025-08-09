"""
Веб-приложение FastAPI
"""
from fastapi import FastAPI, Request
from fastapi.templating import Jinja2Templates
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse

app = FastAPI(title="Семантический процессор MVP", version="1.0.0")

# Статические файлы и шаблоны
app.mount("/static", StaticFiles(directory="web_app/static"), name="static")
templates = Jinja2Templates(directory="web_app/templates")

@app.get("/", response_class=HTMLResponse)
async def home(request: Request):
    """Главная страница"""
    return templates.TemplateResponse("index.html", {"request": request})

@app.get("/health")
async def health():
    """Проверка работоспособности"""
    return {"status": "ok", "message": "Семантический процессор работает!"}