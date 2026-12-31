#!/usr/bin/env python3
"""Full audit script for AI Engineering Masterclass."""
import os, re, zipfile, shutil

BASE = os.path.dirname(os.path.abspath(__file__))
os.chdir(BASE)

PASS = "PASS"
FAIL = "FAIL"
WARN = "WARN"

results = []

def check(label, ok, detail=""):
    status = PASS if ok else FAIL
    results.append((status, label, detail))
    icon = "OK" if ok else "XX"
    print(f"  [{icon}] {label}" + (f" -- {detail}" if detail else ""))

print("\n" + "="*60)
print("AI ENGINEERING MASTERCLASS -- FULL AUDIT")
print("="*60)

# ---- 1. CHAPTER FILES ----
print("\n[1] CHAPTER HTML FILES")
chapters = {
    "vol1": ["ch01_llm_fundamentals","ch02_transformer_architecture","ch03_tokenization_attention","ch04_llm_apis","ch05_prompt_engineering","ch06_structured_outputs"],
    "vol2": ["ch07_embeddings","ch08_semantic_search","ch09_vector_databases"],
    "vol3": ["ch10_rag_fundamentals","ch11_advanced_rag","ch12_rag_evaluation"],
    "vol4": ["ch13_async_python","ch14_fastapi_ai_services","ch15_streaming_sse"],
    "vol5": ["ch16_agent_fundamentals","ch17_tool_calling","ch18_langchain_agents","ch19_langgraph","ch20_agent_memory","ch21_multi_agent"],
    "vol6": ["ch22_mcp_protocol","ch23_mcp_servers"],
    "vol7": ["ch24_llm_security","ch25_prompt_injection","ch26_model_evaluation","ch27_observability"],
    "vol8": ["ch28_finetuning_fundamentals","ch29_lora_qlora"],
    "vol9": ["ch30_docker","ch31_cicd","ch32_deployment","ch33_cost_latency","ch34_ai_system_design"],
    "vol10": ["ch35_interview_prep","ch36_system_design_interviews"],
}
ch_total = 0; ch_found = 0
for vol, chs in chapters.items():
    for ch in chs:
        ch_total += 1
        path = f"{vol}/{ch}.html"
        exists = os.path.exists(path)
        size = os.path.getsize(path) if exists else 0
        ok = exists and size > 5000
        if ok:
            ch_found += 1
        check(path, ok, f"{size:,} bytes" if exists else "MISSING")

print(f"\n  Chapters: {ch_found}/{ch_total}")

# ---- 2. PORTFOLIO PROJECTS ----
print("\n[2] PORTFOLIO PROJECTS")
# Only 2 projects exist based on what was generated
project_files = [
    "projects/p1_log_analyzer/src/log_analyzer.py",
    "projects/p1_log_analyzer/tests/test_log_analyzer.py",
    "projects/p1_log_analyzer/pyproject.toml",
    "projects/p1_log_analyzer/README.md",
    "projects/p1_log_analyzer/sample_data/sample_error.log",
    "projects/p2_semantic_search/src/similarity_metrics.py",
    "projects/p2_semantic_search/src/generate_dataset.py",
    "projects/p2_semantic_search/tests/test_similarity_metrics.py",
    "projects/p2_semantic_search/pyproject.toml",
    "projects/p2_semantic_search/README.md",
]
for p in project_files:
    exists = os.path.exists(p)
    size = os.path.getsize(p) if exists else 0
    check(p, exists and size > 100, f"{size} bytes" if exists else "MISSING")

# Check which projects are present
proj_dirs = []
if os.path.isdir("projects"):
    proj_dirs = [d for d in os.listdir("projects") if os.path.isdir(f"projects/{d}")]
print(f"  Project directories found: {proj_dirs}")

# ---- 3. CORE PLATFORM FILES ----
print("\n[3] CORE PLATFORM FILES")
core_files = {
    "index.html": 5000,
    "setup.html": 2000,
    "progress.html": 2000,
    "assets/css/platform.css": 1000,
    "assets/js/platform.js": 1000,
    "GENERATION_MANIFEST.md": 500,
}
for f, min_size in core_files.items():
    exists = os.path.exists(f)
    size = os.path.getsize(f) if exists else 0
    check(f, exists and size >= min_size, f"{size:,} bytes")

# ---- 4. PYTHON SOURCE FILES SYNTAX CHECK ----
print("\n[4] PYTHON SYNTAX CHECK")
py_files = []
for root, dirs, files in os.walk("projects"):
    dirs[:] = [d for d in dirs if d not in ["__pycache__", ".venv", "node_modules"]]
    for f in files:
        if f.endswith(".py"):
            py_files.append(os.path.join(root, f))

import subprocess
py_errors = 0
for pyf in py_files:
    result = subprocess.run(["python", "-m", "py_compile", pyf], capture_output=True)
    ok = result.returncode == 0
    if not ok:
        py_errors += 1
    check(pyf, ok, result.stderr.decode().strip()[:80] if not ok else "syntax OK")

# ---- 5. CONTENT QUALITY CHECKS ----
print("\n[5] CONTENT QUALITY CHECKS")

# Check for placeholder content (excluding valid HTML attributes like placeholder="...")
placeholder_patterns = [
    (r"TODO:", "TODO colon"),
    (r"Lorem ipsum", "Lorem ipsum"),
    (r"Coming soon", "Coming soon"),
    (r"content here", "content here"),
    # PLACEHOLDER only when it's standalone content, not an HTML attribute value
    (r'(?<!placeholder=["\'])(?<!placeholder=)PLACEHOLDER(?!["\'])', "PLACEHOLDER text"),
]

placeholder_found = []
for vol, chs in chapters.items():
    for ch in chs:
        path = f"{vol}/{ch}.html"
        if os.path.exists(path):
            content = open(path, encoding="utf-8", errors="ignore").read()
            for pattern, label in placeholder_patterns:
                if re.search(pattern, content, re.IGNORECASE):
                    placeholder_found.append(f"{path}: {label}")

check("No placeholder content in chapters", len(placeholder_found) == 0,
      f"Found: {placeholder_found[:3]}" if placeholder_found else "clean")

# Check for credentials/secrets
secret_patterns = [r"sk-[a-zA-Z0-9]{20,}", r"api_key\s*=\s*['\"][^'\"]{10,}", r"password\s*=\s*['\"][^'\"]{6,}"]
secrets_found = []
for vol, chs in chapters.items():
    for ch in chs:
        path = f"{vol}/{ch}.html"
        if os.path.exists(path):
            content = open(path, encoding="utf-8", errors="ignore").read()
            for pattern in secret_patterns:
                matches = re.findall(pattern, content, re.IGNORECASE)
                if matches:
                    secrets_found.append(f"{path}: {matches[0][:20]}...")
check("No hardcoded credentials", len(secrets_found) == 0,
      f"Found in: {secrets_found[:2]}" if secrets_found else "clean")

# Check content minimum size (all chapters should have substantial content)
small_chapters = []
for vol, chs in chapters.items():
    for ch in chs:
        path = f"{vol}/{ch}.html"
        if os.path.exists(path):
            size = os.path.getsize(path)
            if size < 10000:
                small_chapters.append(f"{path} ({size:,}b)")
check("All chapters have substantial content (>10KB)", len(small_chapters) == 0,
      f"Small: {small_chapters}" if small_chapters else "all good")

# ---- 6. NAVIGATION CHECKS ----
print("\n[6] NAVIGATION CHECKS")

# Check index.html has links to all volumes
if os.path.exists("index.html"):
    idx = open("index.html", encoding="utf-8", errors="ignore").read()
    nav_ok = all(f"vol{i}" in idx for i in range(1, 11))
    check("index.html links to all 10 volumes", nav_ok)
    check("index.html has vol10 link", "vol10" in idx)

# Check chapter-to-chapter navigation (spot check)
nav_links_ok = True
for vol, chs in list(chapters.items())[:3]:  # spot check first 3 vols
    for ch in chs[:2]:
        path = f"{vol}/{ch}.html"
        if os.path.exists(path):
            content = open(path, encoding="utf-8", errors="ignore").read()
            # Should have some navigation link
            has_nav = "../index.html" in content or "index.html" in content
            if not has_nav:
                nav_links_ok = False
                check(f"Navigation in {path}", False, "missing index link")
check("Chapter navigation links present (spot check)", nav_links_ok)

# ---- 7. PROGRESS TRACKING / PLATFORM FEATURES ----
print("\n[7] PLATFORM FEATURES")
if os.path.exists("assets/js/platform.js"):
    js = open("assets/js/platform.js", encoding="utf-8", errors="ignore").read()
    check("Progress tracking in platform.js", "localStorage" in js or "progress" in js.lower())
    check("Dark/light mode in platform.js", "dark" in js.lower() or "theme" in js.lower())

if os.path.exists("progress.html"):
    prog = open("progress.html", encoding="utf-8", errors="ignore").read()
    check("progress.html has tracking UI", "progress" in prog.lower() and len(prog) > 2000)

# ---- 8. MISSING PROJECTS (p3-p5) ----
print("\n[8] MISSING PROJECTS CHECK")
missing_projects = []
for i in range(3, 6):
    pdir = f"projects/p{i}_"
    # Check if any matching dir exists
    proj_match = [d for d in proj_dirs if d.startswith(f"p{i}_")] if os.path.isdir("projects") else []
    if not proj_match:
        missing_projects.append(f"p{i}")
        check(f"Project p{i} exists", False, "MISSING - needs creation")
    else:
        check(f"Project p{i} ({proj_match[0]}) exists", True)

# ---- SUMMARY ----
print("\n" + "="*60)
print("AUDIT SUMMARY")
print("="*60)
total_checks = len(results)
passed = sum(1 for r in results if r[0] == PASS)
failed = sum(1 for r in results if r[0] == FAIL)
print(f"Total checks: {total_checks}")
print(f"Passed:       {passed}")
print(f"Failed:       {failed}")
print(f"Pass rate:    {100*passed//total_checks}%")

print("\nFAILED CHECKS:")
for status, label, detail in results:
    if status == FAIL:
        print(f"  XX {label}: {detail}")

print("\nMissing projects (need creation):", missing_projects)
