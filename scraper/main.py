from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from service import scraper_service
import uvicorn
import asyncio
import sys

if sys.platform == 'win32':
    asyncio.set_event_loop_policy(asyncio.WindowsProactorEventLoopPolicy())

app = FastAPI(title="FB Scraper Service (Firefox)")

class ScrapeRequest(BaseModel):
    profile_url: str

@app.on_event("startup")
async def startup_event():
    print("Initializing Scraper Service...")
    await scraper_service.start()
    
    # Ngrok Display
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
    except: pass

@app.on_event("shutdown")
async def shutdown():
    await scraper_service.stop()

@app.post("/scrape")
async def scrape_profile(request: ScrapeRequest):
    result = await scraper_service.scrape_profile(request.profile_url)
    if "error" in result:
        raise HTTPException(status_code=500, detail=result["error"])
    return result

@app.post("/login")
async def manual_login():
    result = await scraper_service.perform_login()
    if result["status"] == "error":
        raise HTTPException(status_code=500, detail=result["message"])
    return result

if __name__ == "__main__":
    uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=False)
