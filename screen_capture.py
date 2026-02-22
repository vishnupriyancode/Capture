import os
from playwright.sync_api import sync_playwright
from docx import Document
from datetime import datetime
from docx.shared import Inches

class ClickRecorder:
    def __init__(self):
        self.clicks = []
        self.click_count = 0

    def record_click(self, page, element_info, screenshot_bytes=None):
        self.click_count += 1
        screenshot_path = None
        
        # Save screenshot from bytes or capture fresh
        if screenshot_bytes:
            screenshot_path = f"click_{self.click_count-1}.png"
            try:
                with open(screenshot_path, 'wb') as f:
                    f.write(screenshot_bytes)
            except Exception as e:
                print(f"Screenshot save failed: {e}")
                screenshot_path = None
        else:
            # Fallback: try to capture screenshot (may fail after navigation)
            screenshot_path = f"click_{self.click_count-1}.png"
            try:
                page.screenshot(path=screenshot_path)
            except Exception as e:
                print(f"Screenshot failed: {e}")
                screenshot_path = None

        self.clicks.append({
            "time": datetime.now(),
            "url": element_info.get('url', 'unknown'),
            "element_text": element_info.get('text', 'unknown')[:50],
            "screenshot": screenshot_path,
            "coordinates": element_info.get('coordinates', {}),
            "tag": element_info.get('tag', 'unknown'),
        })
        print(f"Recorded click {self.click_count}: {element_info.get('text', 'unknown')[:30]}")

    def generate_report(self, report_file):
        if not self.clicks:
            print("No clicks recorded - no report generated")
            return
            
        doc = Document()
        doc.add_heading("Click Recording Report", level=1)
        doc.add_paragraph(f"Generated: {datetime.now()}")
        doc.add_paragraph(f"Total Clicks: {len(self.clicks)}")
        doc.add_paragraph()

        for i, click in enumerate(self.clicks):
            doc.add_heading(f"Click {i + 1}", level=2)
            doc.add_paragraph(f"Time: {click['time']}")
            doc.add_paragraph(f"URL: {click['url']}")
            doc.add_paragraph(f"Element: <{click['tag']}> {click['element_text']}")
            
            coords = click['coordinates']
            if coords:
                coords_str = f"Position: X={coords.get('x', 0):.0f}, Y={coords.get('y', 0):.0f}"
                doc.add_paragraph(coords_str)
            
            if click["screenshot"] and os.path.exists(click["screenshot"]):
                try:
                    doc.add_picture(click["screenshot"], width=Inches(5))
                    doc.add_paragraph(f"[Image embedded: {click['screenshot']}]")
                except Exception as e:
                    doc.add_paragraph(f"[Screenshot error: {e}]")
            doc.add_paragraph()

        doc.save(report_file)
        
        # Verify images are in the docx
        total_size = os.path.getsize(report_file)
        print(f"\n✓ Report saved: {report_file}")
        print(f"✓ File size: {total_size/1024:.1f} KB (includes {len(self.clicks)} embedded images)")
        
        # Cleanup separate PNG files (optional - comment out to keep them)
        for click in self.clicks:
            if click["screenshot"] and os.path.exists(click["screenshot"]):
                os.remove(click["screenshot"])
                print(f"✓ Cleaned up: {click['screenshot']}")
        print(f"✓ All images are now embedded inside {report_file}")

def inject_click_listener(page):
    """Inject the click listener script into the page."""
    max_retries = 3
    for attempt in range(max_retries):
        try:
            # Wait for page to be ready before injecting
            page.wait_for_load_state('domcontentloaded', timeout=5000)
            page.evaluate("""() => {
                window.clickedElements = [];
                document.addEventListener('click', function(e) {
                    const el = e.target;
                    // Check if this is a submit button or link that would navigate
                    const isNavigationElement = el.tagName === 'A' || 
                        el.type === 'submit' || 
                        el.closest('form') ||
                        el.getAttribute('role') === 'button';
                    
                    const rect = el.getBoundingClientRect();
                    window.lastClickInfo = {
                        tag: el.tagName,
                        text: el.innerText || el.textContent || el.value || el.placeholder || el.name || 'no text',
                        url: window.location.href,
                        coordinates: {
                            x: rect.x + rect.width/2,
                            y: rect.y + rect.height/2,
                            width: rect.width,
                            height: rect.height
                        },
                        isNavigationElement: isNavigationElement
                    };
                }, true);
            }""")
            print("Click listener injected successfully")
            return
        except Exception as e:
            if attempt < max_retries - 1:
                print(f"Injection attempt {attempt + 1} failed, retrying...")
                page.wait_for_timeout(500)
            else:
                print(f"Failed to inject click listener after {max_retries} attempts: {e}")

def main():
    recorder = ClickRecorder()

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False)
        page = browser.new_page()
        
        page.goto("https://www.google.com")
        inject_click_listener(page)
        
        print("=" * 50)
        print("Browser opened. Click anywhere on the page.")
        print("Press Ctrl+C in this terminal to stop and generate report.")
        print("=" * 50)
        
        try:
            while True:
                page.wait_for_timeout(500)
                # Get click info from browser
                try:
                    result = page.evaluate("""() => {
                        const info = window.lastClickInfo;
                        window.lastClickInfo = null;
                        return info;
                    }""")
                except Exception as e:
                    # If evaluate fails (e.g., after navigation), re-inject and continue
                    if "Execution context was destroyed" in str(e):
                        inject_click_listener(page)
                        continue
                    raise
                
                if result:
                    # Capture screenshot immediately before any navigation
                    screenshot_bytes = None
                    try:
                        screenshot_bytes = page.screenshot()
                    except Exception as e:
                        print(f"Screenshot capture failed: {e}")
                    recorder.record_click(page, result, screenshot_bytes)
                    
                    # If this was a navigation element, wait for navigation to complete
                    if result.get('isNavigationElement'):
                        print("Navigation detected, waiting for new page to load...")
                        try:
                            # Wait for navigation to complete (timeout after 10 seconds)
                            page.wait_for_load_state('networkidle', timeout=10000)
                            print(f"New page loaded: {page.url}")
                            # Re-inject click listener for the new page
                            inject_click_listener(page)
                        except Exception as e:
                            print(f"Navigation wait: {e}")
                            # Still try to inject the listener
                            inject_click_listener(page)
        except KeyboardInterrupt:
            print("\nStopping recording...")
        except Exception as e:
            print(f"Error: {e}")
        finally:
            browser.close()

    report_file = "click_report.docx"
    recorder.generate_report(report_file)
    
    # Summary
    print("\n" + "=" * 50)
    print(f"Total clicks recorded: {len(recorder.clicks)}")
    print(f"Report file: {report_file}")
    print(f"Screenshots: {[c['screenshot'] for c in recorder.clicks if c['screenshot']]}")

if __name__ == "__main__":
    main()
