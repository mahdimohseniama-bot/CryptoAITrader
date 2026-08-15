from fastapi import FastAPI
from fastapi.responses import HTMLResponse

app = FastAPI(title="Profit Lock API")

@app.get("/", response_class=HTMLResponse)
def root():
    return """
    <html>
        <head><title>Profit Lock</title></head>
        <body>
            <h1>✅ API is running</h1>
            <p>Profit Lock backend is alive.</p>
        </body>
    </html>
    """
