"""Fix layout of all p1 HTML pages — add proper sidebar offset to main content."""
import os
import re

BASE_DIR = os.path.dirname(__file__)

# Self-contained layout CSS to inject into every p1 page
LAYOUT_CSS = """
<style id="p1-layout">
/* Self-contained sidebar + main layout */
*{box-sizing:border-box;}
body{margin:0;padding:0;background:#0d1117;color:#e6edf3;font-family:system-ui,-apple-system,sans-serif;line-height:1.6;}
/* Sidebar */
.sidebar{position:fixed;left:0;top:0;width:240px;height:100vh;overflow-y:auto;background:#161b22;border-right:1px solid #30363d;padding:0;z-index:100;}
.sidebar-header{padding:20px 16px 12px;border-bottom:1px solid #30363d;}
.sidebar-logo{font-size:14px;font-weight:800;color:#58a6ff;line-height:1.2;}
.sidebar-subtitle{font-size:11px;color:#8b949e;margin-top:3px;}
.sidebar-nav{padding:12px 0;}
.nav-section-title{font-size:10px;text-transform:uppercase;letter-spacing:1px;color:#8b949e;padding:12px 16px 4px;font-weight:700;}
.nav-item{display:block;padding:7px 16px;font-size:12.5px;color:#8b949e;text-decoration:none;transition:color 0.15s,background 0.15s;}
.nav-item:hover{color:#e6edf3;background:#1c2128;}
.nav-item.active{color:#58a6ff;background:#1c2128;border-left:2px solid #58a6ff;}
/* Main content area — offset by sidebar width */
.main-content{margin-left:240px;min-height:100vh;}
.content-wrapper{max-width:960px;margin:0 auto;padding:32px 40px 60px;}
/* Typography */
h1{font-size:26px;font-weight:800;margin:0 0 12px;background:linear-gradient(90deg,#58a6ff,#d2a8ff);-webkit-background-clip:text;-webkit-text-fill-color:transparent;}
h2{font-size:18px;color:#58a6ff;border-bottom:1px solid #30363d;padding-bottom:8px;margin:32px 0 16px;}
h3{font-size:15px;color:#d2a8ff;margin:20px 0 10px;}
h4{font-size:14px;color:#e6edf3;margin:12px 0 8px;}
p{color:#8b949e;margin:0 0 12px;}
a{color:#58a6ff;}
code{background:#161b22;border:1px solid #30363d;border-radius:4px;padding:1px 6px;font-family:monospace;font-size:12px;color:#a5d6ff;}
ul,ol{padding-left:20px;color:#8b949e;font-size:13px;}
li{margin:5px 0;}
.text-muted{color:#8b949e;font-size:14px;}
</style>"""

HTML_FILES = [
    "README.html",
    "architecture.html",
    "implementation_guide.html",
    "labs.html",
    "exercises.html",
    "solutions.html",
    "debugging.html",
    "testing.html",
    "interview_questions.html",
    "revision.html",
]

fixed = 0
for filename in HTML_FILES:
    path = os.path.join(BASE_DIR, filename)
    if not os.path.exists(path):
        print(f"SKIP (not found): {filename}")
        continue

    with open(path, "r", encoding="utf-8") as f:
        content = f.read()

    # Remove any existing p1-layout style to avoid duplicates
    content = re.sub(r'<style id="p1-layout">.*?</style>', '', content, flags=re.DOTALL)

    # Remove any old inline layout override styles that might conflict
    # Inject our layout CSS right before </head>
    if LAYOUT_CSS not in content:
        content = content.replace("</head>", LAYOUT_CSS + "\n</head>")

    # Also remove any conflicting style tags that set sidebar/main-content incorrectly
    # The platform.css link sometimes adds conflicting rules — remove it if present
    # (p1 pages should be self-contained)
    # Keep platform.css if it's there but our layout CSS overrides it

    with open(path, "w", encoding="utf-8") as f:
        f.write(content)

    fixed += 1
    print(f"Fixed: {filename}")

print(f"\nFixed {fixed} files. Layout is now self-contained with proper sidebar offset.")
