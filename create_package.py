#!/usr/bin/env python3
"""
AI Engineering Masterclass — Package Creator
=============================================
Creates AI_Engineering_Masterclass_Vol1.zip with all completed content.

Usage:
    python create_package.py           # Package what's complete
    python create_package.py --all     # Package everything including pending

Run from: AI_Engineering_Masterclass/ directory
"""
import os
import sys
import zipfile
import hashlib
import json
from pathlib import Path
from datetime import datetime


# ── CONFIGURATION ──────────────────────────────────────────────────
BASE_DIR = Path(__file__).parent
OUTPUT_DIR = BASE_DIR.parent  # Package goes outside the content directory

# Files/directories to EXCLUDE from the package
EXCLUDE_PATTERNS = {
    "__pycache__",
    ".venv",
    "venv",
    ".env",
    "node_modules",
    ".pytest_cache",
    ".mypy_cache",
    ".ruff_cache",
    "*.pyc",
    ".DS_Store",
    "Thumbs.db",
    "*.egg-info",
}

# Files that MUST be present for a valid package
REQUIRED_FILES = [
    "index.html",
    "setup.html",
    "assets/css/platform.css",
    "assets/js/platform.js",
    "vol1/ch01_llm_fundamentals.html",
    "projects/p1_log_analyzer/src/log_analyzer.py",
    "projects/p1_log_analyzer/tests/test_log_analyzer.py",
    "projects/p1_log_analyzer/README.md",
    "GENERATION_MANIFEST.md",
]


def should_exclude(path: Path) -> bool:
    """Check if a file/directory should be excluded from the package."""
    for part in path.parts:
        if part in EXCLUDE_PATTERNS:
            return True
        if part.startswith(".") and part not in (".env.example", ".gitignore"):
            return True
    name = path.name
    if name.endswith(".pyc"):
        return True
    if name == ".env" and name != ".env.example":
        return True
    return False


def validate_package(base_dir: Path) -> list[str]:
    """Validate that all required files exist. Returns list of missing files."""
    missing = []
    for required in REQUIRED_FILES:
        filepath = base_dir / required
        if not filepath.exists():
            missing.append(required)
    return missing


def calculate_file_hash(filepath: Path) -> str:
    """Calculate MD5 hash of a file for integrity checking."""
    md5 = hashlib.md5()
    with open(filepath, "rb") as f:
        for chunk in iter(lambda: f.read(8192), b""):
            md5.update(chunk)
    return md5.hexdigest()


def create_manifest_json(base_dir: Path, files: list[tuple]) -> dict:
    """Create a JSON manifest of the package contents."""
    return {
        "package_name": "AI_Engineering_Masterclass",
        "version": "1.0.0-vol1",
        "created": datetime.now().isoformat(),
        "total_files": len(files),
        "total_size_bytes": sum(size for _, _, size in files),
        "contents": {
            "platform": ["index.html", "setup.html", "assets/css/platform.css", "assets/js/platform.js"],
            "volumes_complete": ["vol1/ch01_llm_fundamentals.html"],
            "volumes_pending": [f"vol{v}/ch{c}" for v in range(1, 11) for c in range(2, 37)],
            "projects_complete": ["projects/p1_log_analyzer/"],
            "projects_pending": ["p2", "p3", "p4", "p5"],
        },
        "how_to_open": "Open index.html in any modern web browser",
        "requirements": "API keys from aistudio.google.com (free) and console.groq.com (free)",
    }


def create_zip(output_name: str = "AI_Engineering_Masterclass_Vol1") -> Path:
    """Create the ZIP package."""
    
    print(f"\n{'='*60}")
    print("  AI Engineering Masterclass — Package Creator")
    print(f"{'='*60}")
    print(f"  Source:  {BASE_DIR}")
    print(f"  Output:  {OUTPUT_DIR / output_name}.zip")
    print(f"{'='*60}\n")
    
    # Validate required files
    print("🔍 Validating required files...")
    missing = validate_package(BASE_DIR)
    if missing:
        print(f"\n❌ VALIDATION FAILED — Missing files:")
        for f in missing:
            print(f"   • {f}")
        print("\nPackaging aborted. Create missing files before packaging.")
        return None
    print("✅ All required files present\n")
    
    # Collect files
    print("📁 Collecting files...")
    files_to_package = []
    total_size = 0
    
    for filepath in sorted(BASE_DIR.rglob("*")):
        if filepath.is_file():
            rel_path = filepath.relative_to(BASE_DIR)
            if not should_exclude(rel_path):
                size = filepath.stat().st_size
                files_to_package.append((filepath, str(rel_path), size))
                total_size += size
    
    print(f"  Found {len(files_to_package)} files ({total_size / 1024:.1f} KB)\n")
    
    # Create ZIP
    zip_path = OUTPUT_DIR / f"{output_name}.zip"
    print(f"📦 Creating {zip_path.name}...")
    
    file_checksums = []
    
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
        for filepath, arcname, size in files_to_package:
            # Add to ZIP with the directory structure preserved
            inner_path = f"{output_name}/{arcname}"
            zf.write(filepath, inner_path)
            
            checksum = calculate_file_hash(filepath)
            file_checksums.append({
                "path": arcname,
                "size_bytes": size,
                "md5": checksum
            })
            
            if size > 10000:  # Only print large files
                print(f"  + {arcname} ({size/1024:.1f} KB)")
        
        # Add manifest JSON
        manifest = create_manifest_json(BASE_DIR, [(f, a, s) for f, a, s in files_to_package])
        manifest["file_checksums"] = file_checksums
        manifest_json = json.dumps(manifest, indent=2)
        zf.writestr(f"{output_name}/PACKAGE_MANIFEST.json", manifest_json)
        
        # Add README for the package root
        readme = f"""# AI Engineering Masterclass
## Volume 1 — LLM Foundations (Partial Package)

Packaged: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
Files: {len(files_to_package)} files

## HOW TO USE

1. Extract this ZIP file to any location
2. Open `{output_name}/index.html` in Chrome or Firefox
3. No internet required for reading — works completely offline
4. API keys required only when running Python code examples

## WHAT'S INCLUDED

- Complete learning platform (HTML, CSS, JavaScript)
- Chapter 1: LLM Fundamentals (complete with labs, exercises, quiz)
- Environment Setup Guide
- Portfolio Project 1: LLM-Powered Log Analyzer (complete Python code + tests)
- Generation Manifest (tracks completion status)

## WHAT'S PENDING

- Chapters 2-36 (see GENERATION_MANIFEST.md for full status)
- Portfolio Projects 2-5

## GETTING STARTED

1. Read setup.html first (environment setup)
2. Get free API keys:
   - Gemini: aistudio.google.com
   - Groq: console.groq.com
3. Start Chapter 1: vol1/ch01_llm_fundamentals.html

## RUNNING PORTFOLIO PROJECT 1

```bash
cd projects/p1_log_analyzer
uv sync
source .venv/bin/activate
python src/log_analyzer.py --file sample_data/sample_error.log
uv run pytest tests/ -v -m "not integration"
```
"""
        zf.writestr(f"{output_name}/QUICK_START.txt", readme)
    
    zip_size = zip_path.stat().st_size
    
    print(f"\n{'='*60}")
    print(f"✅ Package created successfully!")
    print(f"{'='*60}")
    print(f"  File:   {zip_path.name}")
    print(f"  Size:   {zip_size / 1024:.1f} KB ({zip_size / 1024 / 1024:.2f} MB)")
    print(f"  Files:  {len(files_to_package)} files packaged")
    print(f"\nTo use:")
    print(f"  1. Extract {zip_path.name}")
    print(f"  2. Open {output_name}/index.html")
    print(f"{'='*60}\n")
    
    return zip_path


def verify_zip(zip_path: Path) -> bool:
    """Verify the ZIP file is valid and readable."""
    try:
        with zipfile.ZipFile(zip_path, "r") as zf:
            # Test the ZIP file integrity
            bad_files = zf.testzip()
            if bad_files:
                print(f"❌ Corrupt file in ZIP: {bad_files}")
                return False
            
            # Check required files are present
            names = set(zf.namelist())
            package_name = zip_path.stem
            
            required_in_zip = [
                f"{package_name}/index.html",
                f"{package_name}/assets/css/platform.css",
                f"{package_name}/assets/js/platform.js",
            ]
            
            for req in required_in_zip:
                if req not in names:
                    print(f"❌ Missing from ZIP: {req}")
                    return False
            
            print(f"✅ ZIP integrity verified — {len(names)} files, all readable")
            return True
            
    except zipfile.BadZipFile as e:
        print(f"❌ Invalid ZIP file: {e}")
        return False


if __name__ == "__main__":
    output_name = "AI_Engineering_Masterclass_Vol1"
    
    if "--help" in sys.argv or "-h" in sys.argv:
        print(__doc__)
        sys.exit(0)
    
    if "--name" in sys.argv:
        idx = sys.argv.index("--name")
        if idx + 1 < len(sys.argv):
            output_name = sys.argv[idx + 1]
    
    zip_path = create_zip(output_name)
    
    if zip_path:
        print("🔍 Verifying package integrity...")
        if verify_zip(zip_path):
            print(f"\n🎉 Package ready: {zip_path}")
            sys.exit(0)
        else:
            print("\n❌ Package verification failed")
            sys.exit(1)
    else:
        sys.exit(1)
