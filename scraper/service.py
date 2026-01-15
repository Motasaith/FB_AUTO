import json
import os
import asyncio
from playwright.async_api import async_playwright

class ScraperService:
    def __init__(self):
        self.playwright = None
        self.browser = None
        self.context = None
        self.cookies_path = "../fb_cookies.json"

    async def start(self):
        """Starts the Playwright Firefox browser (Desktop Mode)."""
        if not self.browser:
            self.playwright = await async_playwright().start()
            # SWITCH TO FIREFOX as requested, but using Desktop logic
            self.browser = await self.playwright.firefox.launch(headless=False)
            self.context = await self.browser.new_context(
                viewport={"width": 1280, "height": 720},
                # Using a generic Firefox Desktop UA
                user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:109.0) Gecko/20100101 Firefox/115.0"
            )
            await self.load_cookies()
            print("Firefox Browser started (Scraper/Desktop Mode).")

    async def stop(self):
        if self.context: await self.context.close()
        if self.browser: await self.browser.close()
        if self.playwright: await self.playwright.stop()

    async def load_cookies(self):
        if os.path.exists(self.cookies_path):
            try:
                with open(self.cookies_path, 'r') as f:
                    cookies = json.load(f)
                
                sanitized_cookies = []
                for c in cookies:
                    if 'sameSite' in c:
                        if c['sameSite'] not in ["Strict", "Lax", "None"]:
                            c['sameSite'] = "None"
                    if 'hostOnly' in c: del c['hostOnly']
                    if 'session' in c: del c['session']
                    sanitized_cookies.append(c)

                await self.context.add_cookies(sanitized_cookies)
                print(f"Loaded {len(sanitized_cookies)} cookies.")
            except Exception as e:
                print(f"Error loading cookies: {e}")
        else:
            print("No cookies file found.")

    async def perform_login(self):
        """Manual Login Helper."""
        if not self.context:
            await self.start()
        
        page = await self.context.new_page()
        try:
            print("Opening Facebook for manual login...")
            await page.goto("https://www.facebook.com", timeout=60000)
            
            print("Waiting for login (3 mins)...")
            for _ in range(36): 
                await asyncio.sleep(5)
                try:
                    # Check for 'div[role="feed"]' or stories
                    if await page.locator('div[role="feed"]').count() > 0 or \
                       await page.locator('div[aria-label="Stories"]').count() > 0:
                        print("Login detected!")
                        break
                except:
                    pass
            
            # Save cookies
            try:
                cookies = await self.context.cookies()
                with open(self.cookies_path, 'w') as f:
                    json.dump(cookies, f, indent=4)
                return {"status": "success", "message": "Cookies saved."}
            except Exception as e:
                return {"status": "error", "message": str(e)}

        except Exception as e:
            return {"status": "error", "message": str(e)}
        finally:
            await page.close()

    async def scrape_profile(self, profile_url: str):
        """Scrapes the last 5 posts from a profile (Desktop Logic - No Cookies)."""
        if not self.browser:
            await self.start()
        
        # Create a fresh context for scraping (No Cookies loaded)
        # This gives us a "clean slate" standard Firefox window.
        clean_context = await self.browser.new_context(
            viewport={"width": 1280, "height": 720},
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:109.0) Gecko/20100101 Firefox/115.0"
        )
        
        page = await clean_context.new_page()
        try:
            # Ensure URL is desktop
            if "mbasic.facebook.com" in profile_url:
                profile_url = profile_url.replace("mbasic.facebook.com", "www.facebook.com")
            
            print(f"Navigating to {profile_url} (Clean Context)...")
            await page.goto(profile_url, timeout=60000)
            await page.wait_for_load_state("networkidle")

            if "login" in page.url:
                # Without cookies, this is very likely to happen.
                print("Note: Redirected to login. Public view might be blocked.")
                return {"error": "Login required. Cookies not used as requested."}

            posts_data = []
            
            # Scroll to load
            for _ in range(3):
                await page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
                await asyncio.sleep(2)
            
            # Select posts
            posts = await page.locator('div[role="article"]').all()
            print(f"Found {len(posts)} potential posts.")

            for i, post in enumerate(posts):
                if len(posts_data) >= 5: break

                # Expand 'See more'
                try:
                    see_more = post.locator('div[role="button"][class*="x1i10hfl"]:has-text("See more")') 
                    if await see_more.count() == 0:
                         see_more = post.locator('div[role="button"]:has-text("See more")')
                    if await see_more.count() > 0:
                        await see_more.first.click(timeout=2000)
                        await asyncio.sleep(0.5) 
                except: pass 

                try:
                    text = await post.inner_text()
                except: text = ""
                    
                if not text.strip() or len(text) < 50:
                     continue 
                
                # Extract URL
                post_url = ""
                try:
                    anchors = await post.locator("a").all()
                    for a in anchors:
                        href = await a.get_attribute("href")
                        if href:
                            if "/posts/" in href or "/permalink.php" in href or "/videos/" in href or "/photo.php" in href:
                                 if "theater" not in href and "ref=" not in href and "comment_id=" not in href: 
                                     post_url = href
                                     break
                            if "/watch" in href or "/reel" in href:
                                post_url = href
                                break
                except: pass

                if not post_url: continue

                # Clean URL
                if post_url.startswith("/"):
                    post_url = "https://www.facebook.com" + post_url
                
                if "?" in post_url:
                    base, params = post_url.split("?", 1)
                    if "id=" in params or "v=" in params:
                         pass
                    else:
                         post_url = base

                # Extract first comment
                first_comment = ""
                try:
                    if "View more comments" in text:
                        parts = text.split("View more comments")
                        if len(parts) > 1:
                            first_comment = parts[1].strip().split("\n")[0]
                    
                    if not first_comment:
                         comment_el = post.locator('div[aria-label*="Comment by"]')
                         if await comment_el.count() > 0:
                             first_comment = await comment_el.first.inner_text()
                except: pass

                posts_data.append({
                    "id": len(posts_data), 
                    "text_preview": text[:100] + "..." if len(text) > 100 else text,
                    "full_text": text,
                    "post_url": post_url,
                    "first_comment": first_comment
                })

            return {"profile": profile_url, "posts": posts_data}

        except Exception as e:
            return {"error": str(e)}
        finally:
            if page: await page.close()
            if clean_context: await clean_context.close()

scraper_service = ScraperService()
