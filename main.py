from fastapi import FastAPI, HTTPException, Body
from pydantic import BaseModel
from browser_manager import browser_manager
import uvicorn
import asyncio
import sys

# Force ProactorEventLoop on Windows to support subprocesses (required for Playwright)
if sys.platform == 'win32':
    asyncio.set_event_loop_policy(asyncio.WindowsProactorEventLoopPolicy())

app = FastAPI(title="Agent-V1 Social Automation")

class ScrapeRequest(BaseModel):
    profile_url: str

class ReplyRequest(BaseModel):
    post_url: str
    comment_text: str

@app.on_event("startup")
async def startup_event():
    loop = asyncio.get_running_loop()
    print(f"DEBUG: Current Event Loop: {type(loop)}")
    print("Starting up... initializing browser.")
    await browser_manager.start()
    
    # Attempt to fetch and display Ngrok URL
    try:
        import aiohttp
        async with aiohttp.ClientSession() as session:
            async with session.get("http://127.0.0.1:4040/api/tunnels") as resp:
                if resp.status == 200:
                    data = await resp.json()
                    tunnels = data.get("tunnels", [])
                    public_url = next((t.get("public_url") for t in tunnels if t.get("proto") == "https"), None)
                    if public_url:
                        print(f"\nCreated Ngrok Tunnel: {public_url}\n")
    except Exception:
        pass # Ngrok might not be running or not accessible

@app.on_event("shutdown")
async def shutdown_event():
    print("Shutting down... closing browser.")
    await browser_manager.stop()

@app.post("/scrape")
async def scrape_profile(request: ScrapeRequest):
    """
    Scrapes the last 5 posts from the given profile URL.
    """
    result = await browser_manager.scrape_profile(request.profile_url)
    if "error" in result:
        raise HTTPException(status_code=500, detail=result["error"])
    return result

@app.post("/reply")
async def reply_to_post(request: ReplyRequest):
    """
    Navigates to a post and comments on it.
    """
    result = await browser_manager.reply_to_post(request.post_url, request.comment_text)
    if result["status"] == "error":
        raise HTTPException(status_code=500, detail=result["message"])
    return result

if __name__ == "__main__":
    # Reload is disabled because it interferes with Windows event loop policies for Playwright
    print("NOTE: Auto-reload is disabled for compatibility.")
    uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=False)
