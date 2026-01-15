import json
import os
import asyncio
from playwright.async_api import async_playwright

class ReplierService:
    def __init__(self):
        self.playwright = None
        self.browser = None
        self.context = None
        self.cookies_path = "../fb_cookies.json"

    async def start(self):
        """Starts the Playwright Chrome browser (Desktop)."""
        if not self.browser:
            self.playwright = await async_playwright().start()
            self.browser = await self.playwright.chromium.launch(headless=False)
            self.context = await self.browser.new_context(
                viewport={"width": 1280, "height": 720},
                user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
            )
            await self.load_cookies()
            print("Chrome Browser started (Replier).")

    async def stop(self):
        if self.context: await self.context.close()
        if self.browser: await self.browser.close()
        if self.playwright: await self.playwright.stop()

    async def load_cookies(self):
        if os.path.exists(self.cookies_path):
            try:
                with open(self.cookies_path, 'r') as f:
                    cookies = json.load(f)
                
                sanitized = []
                for c in cookies:
                    if 'sameSite' in c and c['sameSite'] not in ["Strict", "Lax", "None"]:
                        c['sameSite'] = "None"
                    if 'hostOnly' in c: del c['hostOnly']
                    if 'session' in c: del c['session']
                    sanitized.append(c)

                await self.context.add_cookies(sanitized)
            except Exception as e:
                print(f"Error loading cookies: {e}")

    async def reply_to_post(self, post_url: str, comment_text: str):
        # Always reload cookies to capture any fresh logins from the scraper
        if self.context:
            await self.load_cookies()
        else:
            await self.start()
            
        page = await self.context.new_page()
        try:
            # Ensure URL is www.facebook.com for desktop reply
            if "mbasic.facebook.com" in post_url:
                post_url = post_url.replace("mbasic.facebook.com", "www.facebook.com")
            if "m.facebook.com" in post_url:
                 post_url = post_url.replace("m.facebook.com", "www.facebook.com")

            print(f"Replying to: {post_url} (Cookies Refreshed)")
            await page.goto(post_url, timeout=60000)
            await asyncio.sleep(3)

            # Locate Comment Box (Desktop)
            # Try role="textbox" with names "Write a comment" or "Comment"
            comment_box = page.get_by_role("textbox", name="Write a comment")
            if not await comment_box.count():
                comment_box = page.get_by_role("textbox", name="Comment")
            
            if not await comment_box.count():
                # Fallback: Focus explicitly using aria-label
                comment_box = page.locator('div[aria-label="Write a comment"]')
            
            if await comment_box.count() > 0:
                await comment_box.first.click()
                await asyncio.sleep(1)
                await comment_box.first.type(comment_text, delay=100)
                await asyncio.sleep(1)
                await page.keyboard.press("Enter")
                print("Comment submitted (Enter key).")
                await asyncio.sleep(3)
                return {"status": "success", "message": "Comment posted."}
            else:
                 return {"status": "error", "message": "Comment box not found."}

        except Exception as e:
            return {"status": "error", "message": str(e)}
        finally:
            await page.close()

replier_service = ReplierService()
