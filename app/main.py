from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse
from app.scraper import check_tor_connection, search_dark_web
from app.ai_processor import summarize_results

app = FastAPI()

# Mount static files for the frontend
app.mount("/static", StaticFiles(directory="static"), name="static")

@app.get("/health")
def health_check():
    """Verifies Tor connectivity."""
    return check_tor_connection()

@app.get("/search")
def search(q: str, model: str = "openai"):
    """
    Main search endpoint.
    1. Scrapes dark web.
    2. Processes with AI (OpenAI or Gemini).
    3. Returns JSON.
    """
    print(f"Received search query: {q} using model: {model}")
    html_contents = search_dark_web(q)
    
    if html_contents:
        # Pass the 'model' parameter to the processor
        results = summarize_results(html_contents, q, model=model)
        return {"status": "success", "results": results}
    else:
        # Return mock data if Tor fails (for user experience during demo)
        print("Scraping failed, returning mock error data.")
        return {
            "status": "error", 
            "message": "Could not connect to Tor or scrape target.",
            "results": summarize_results(None, q, model=model) # This triggers the fallback mock
        }

@app.get("/", response_class=HTMLResponse)
async def read_root():
    """Serves the frontend."""
    try:
        with open("static/index.html", "r") as f:
            return f.read()
    except FileNotFoundError:
        return "<h1>Frontend not found. Please ensure static/index.html exists.</h1>"
