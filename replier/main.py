from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from service import replier_service
import uvicorn
import asyncio
import sys

if sys.platform == 'win32':
    asyncio.set_event_loop_policy(asyncio.WindowsProactorEventLoopPolicy())

app = FastAPI(title="FB Replier Service (Chrome)")

class ReplyRequest(BaseModel):
    post_url: str
    comment_text: str

@app.on_event("startup")
async def startup_event():
    print("Initializing Replier Service...")
    await replier_service.start()
    print("\nReplier running on Port 8001.\nUse 'ngrok http 8001' or similar for external access if needed.\n")

@app.on_event("shutdown")
async def shutdown():
    await replier_service.stop()

@app.post("/reply")
async def reply(request: ReplyRequest):
    result = await replier_service.reply_to_post(request.post_url, request.comment_text)
    if result["status"] == "error":
        raise HTTPException(status_code=500, detail=result["message"])
    return result

if __name__ == "__main__":
    uvicorn.run("main:app", host="127.0.0.1", port=8001, reload=False)
