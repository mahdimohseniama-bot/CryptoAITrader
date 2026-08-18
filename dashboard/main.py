from pathlib import Path
from fastapi import FastAPI, Request
from fastapi.templating import Jinja2Templates
from fastapi.responses import HTMLResponse
import random

app = FastAPI()
BASE_DIR = Path(__file__).resolve().parent
templates = Jinja2Templates(directory=str(BASE_DIR / 'templates'))

@app.get("/", response_class=HTMLResponse)
async def read_dashboard(request: Request):
    # این دیکشنری ساده، اطلاعات ربات را به HTML می‌فرستد
    context = {
        "request": request, 
        "balance": 10000.0,
        "pnl": 240.50,
        "mode": "MANUAL"
    }
    return templates.TemplateResponse(
        request=request,
        name="index.html",
        context=context,
    )
