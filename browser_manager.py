import json
import os
import asyncio
from playwright.async_api import async_playwright, Browser, BrowserContext, Page

class BrowserManager:
    def __init__(self):
        self.playwright = None
        self.browser = None
        self.context = None
        self.cookies_path = "fb_cookies.json"

    async def start(self):
        """Starts the Playwright browser and context."""
        if not self.browser:
            self.playwright = await async_playwright().start()
            # process.env.show_browser can be used to toggle headless
            self.browser = await self.playwright.chromium.launch(headless=False)
            self.context = await self.browser.new_context(
                viewport={"width": 1280, "height": 720},
                user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
            )
            await self.load_cookies()
            print("Browser started.")

    async def stop(self):
        """Stops the browser."""
        if self.context:
            await self.context.close()
        if self.browser:
            await self.browser.close()
        if self.playwright:
            await self.playwright.stop()
        print("Browser stopped.")

    async def load_cookies(self):
        """Loads cookies from the JSON file and adds them to the context."""
        if os.path.exists(self.cookies_path):
            try:
                with open(self.cookies_path, 'r') as f:
                    cookies = json.load(f)
                
                # Sanitize cookies for Playwright
                sanitized_cookies = []
                for c in cookies:
                    # Playwright expects specific sameSite values or None
                    if 'sameSite' in c:
                        if c['sameSite'] not in ["Strict", "Lax", "None"]:
                            c['sameSite'] = "None" # Default to None if unknown
                    
                    # Remove unsupported fields if any (Playwright is generally lenient but let's be safe)
                    # Common issue: 'hostOnly', 'session' keys sometimes cause issues if they conflict with domain
                    if 'hostOnly' in c:
                        del c['hostOnly']
                    if 'session' in c:
                        del c['session']
                    
                    sanitized_cookies.append(c)

                await self.context.add_cookies(sanitized_cookies)
                print(f"Loaded {len(sanitized_cookies)} cookies.")
            except Exception as e:
                print(f"Error loading cookies: {e}")
        else:
            print("No cookies file found.")

    async def scrape_profile(self, profile_url: str):
        """Scrapes the last 5 posts from a profile."""
        if not self.context:
            await self.start()
        
        page = await self.context.new_page()
        try:
            await page.goto(profile_url, timeout=60000)
            await page.wait_for_load_state("networkidle")

            # Check if login is required (simple check)
            if "login" in page.url:
                return {"error": "Login required. Cookies might be invalid."}

            posts_data = []
            
            # Scroll a bit to load posts
            for _ in range(3):
                await page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
                await asyncio.sleep(2)
            
            # Select posts - This is the tricky part as classes are obfuscated.
            # We'll try to find elements that look like posts.
            # role="article" is a good bet for accessibility compliance.
            posts = await page.locator('div[role="article"]').all()
            
            print(f"Found {len(posts)} potential posts.")

            for i, post in enumerate(posts):
                # Try to expand "See more" if present
                try:
                    see_more = post.locator('div[role="button"][class*="x1i10hfl"]:has-text("See more")') 
                    if await see_more.count() == 0:
                         see_more = post.locator('div[role="button"]:has-text("See more")')
                    
                    if await see_more.count() > 0:
                        await see_more.first.click(timeout=2000)
                        await asyncio.sleep(0.5) 
                except Exception:
                    pass 

                try:
                    text = await post.inner_text()
                except:
                    text = ""
                    
                if not text.strip():
                     continue 
                
                # Heuristic to filter out comments that appear as "posts"
                # Main posts usually have "Share" action. Comments usually don't have a distinct "Share" text visible as a primary action button like posts.
                # But let's rely on the URL check first.

                # Attempt to extract the post URL (permalink)
                post_url = ""
                is_comment = False # Flag to mark if this element seems to be a comment
                
                try:
                    anchors = await post.locator("a").all()
                    for a in anchors:
                        href = await a.get_attribute("href")
                        if href:
                            # If we find a comment_id link as the *primary* link, it might be a comment.
                            if "comment_id=" in href:
                                is_comment = True 
                                # But sometimes a post has a comment link inside it? 
                                # We continue to see if there is a proper post link.
                            
                            if "/posts/" in href or "/permalink.php" in href or "/videos/" in href or "/photo.php" in href:
                                 if "theater" not in href and "ref=" not in href and "comment_id=" not in href: 
                                     post_url = href
                                     is_comment = False # We found a valid post link, so it's a post
                                     break
                            
                            a_text = await a.inner_text()
                            if len(a_text.strip()) > 0 and len(a_text) < 15 and any(char.isdigit() for char in a_text):
                                 if "comment_id=" not in href:
                                     post_url = href
                                     is_comment = False
                                     break
                except Exception as e:
                    print(f"DEBUG: Error finding anchors in post {i}: {e}")
                
                if is_comment and not post_url:
                    print(f"DEBUG: Skipped post {i} because it seems to be a comment.")
                    continue

                if not post_url:
                    # If no URL found, assume invalid or comment
                    continue
                else:
                     # Clean URL
                     if post_url.startswith("/"):
                         post_url = "https://www.facebook.com" + post_url
                     
                     # Improved cleanup: Keep parameters only if they are vital (like 'id' or 'v'). 
                     # Remove 'comment_id', '__cft__', etc.
                     if "?" in post_url:
                        base, params = post_url.split("?", 1)
                        if "id=" in params or "v=" in params:
                             # It's an ID based URL, maybe keep it but strip tracking?
                             # simplistic: just keep base if it looks like a permalink already
                             if "/posts/" in base or "/videos/" in base:
                                 post_url = base
                        else:
                             post_url = base

                if len(text) < 50:
                    continue

                # extract first comment
                first_comment = ""
                # Strategy: Look for text that appears after "View more comments" or likely area.
                # Or look for a nested article?
                try:
                    # Most comments have an aria-label "Comment by [Name]"
                    # But finding nested elements in flat list is hard.
                    # Let's search inside the current element for something that looks like a comment.
                    # We can look for the "Comment as [User]" input, and look at siblings before it?
                    # Or simpler: Split the text by "View more comments" or "All reactions"
                    
                    if "View more comments" in text:
                        parts = text.split("View more comments")
                        if len(parts) > 1:
                            # The part after is likely the comments
                            first_comment = parts[1].strip().split("\n")[0:5] # Take first few lines
                            first_comment = "\n".join(first_comment)
                    elif "All reactions:" in text and "Like" in text and "Comment" in text:
                         # Attempt to find text after the action bar
                         # This is heuristic and "text" based.
                         pass
                    
                    # Alternative: Try to find a distinct comment element inside
                    comment_el = post.locator('div[aria-label*="Comment by"]')
                    if await comment_el.count() > 0:
                         first_comment = await comment_el.first.inner_text()
                         
                except Exception as e:
                    print(f"DEBUG: Error extracting comment: {e}")

                print(f"DEBUG: Extracting post {i}. URL found: {post_url}")

                posts_data.append({
                    "id": len(posts_data), 
                    "text_preview": text[:100] + "..." if len(text) > 100 else text,
                    "full_text": text,
                    "post_url": post_url,
                    "first_comment": first_comment
                })
                
                if len(posts_data) >= 5:
                    break

            return {"profile": profile_url, "posts": posts_data}

        except Exception as e:
            return {"error": str(e)}
        finally:
            await page.close()

    async def reply_to_post(self, post_url: str, comment_text: str):
        """Replies to a specific post."""
        if not self.context:
            await self.start()
            
        page = await self.context.new_page()
        try:
            await page.goto(post_url, timeout=60000)
            
            # Wait for content
            await asyncio.sleep(3) 

            # Focus the comment box. 
            # Strategy: Look for "Write a comment" aria-label or placeholder
            # 'div[aria-label="Write a comment"]' or 'div[aria-label="Comment"]'
            
            comment_box = page.get_by_role("textbox", name="Write a comment")
            
            if not await comment_box.count():
                 comment_box = page.get_by_role("textbox", name="Comment")
            
            if await comment_box.count() > 0:
                await comment_box.click()
                await page.keyboard.type(comment_text, delay=50) # typing delay looks more human
                await asyncio.sleep(1)
                await page.keyboard.press("Enter")
                await asyncio.sleep(2) # Wait for submission
                return {"status": "success", "message": "Comment submitted (likely)"}
            else:
                return {"status": "failed", "message": "Could not find comment box."}

        except Exception as e:
            return {"status": "error", "message": str(e)}
        finally:
            await page.close()

# Singleton instance
browser_manager = BrowserManager()
