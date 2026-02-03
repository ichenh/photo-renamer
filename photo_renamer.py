#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
photo_renamer.py
================================================================================
Description:
    Standardizes photo/video filenames to the format "YYYYMMDD-original_filename".
    Conforms to industrial-grade CLI standards, ensuring idempotency and safety.

Usage:
    Usage: python photo_renamer.py [TARGET_DIR] [OPTIONS]

    Options:
        -r, --recursive     Recursively process subdirectories (default only processes the current directory)
        -n, --dry-run       Dry-run mode: Shows the planned actions without making any changes
        -y, --yes           Silent mode: Automatically confirms, no interactive prompts
        -v, --verbose       Verbose mode: Outputs detailed logs for all file operations (default only shows progress bar)
        -e, --ext <list>    Process only specified file extensions, comma-separated (e.g., -e jpg,mp4,arw)
        -w, --rewrite       Force rewrite: Recalculate the date for files with existing date prefixes
        -h, --help          Display help information

Dependencies:
    pip install pillow
================================================================================
"""

import argparse
import sys
import re
from datetime import datetime
from pathlib import Path
from typing import Optional, List, Dict, Set, Tuple

# ================= Dependency Check =================
try:
    from PIL import Image, ExifTags, UnidentifiedImageError
except ImportError:
    sys.stderr.write("CRITICAL ERROR: Library 'Pillow' is missing.\n")
    sys.stderr.write("Please run: pip install pillow\n")
    sys.exit(1)

# ================= Global Constants =================
# Regex: Match filenames starting with "8-digit-number-"
DATE_PREFIX_RE = re.compile(r'^(\d{8})-')

# Compatible date formats (EXIF standard and common vendor variations)
DATE_FORMATS = [
    "%Y:%m:%d %H:%M:%S",
    "%Y-%m-%d %H:%M:%S",
    "%Y/%m/%d %H:%M:%S",
]

# EXIF tag mapping optimization
TAG_NAME_TO_ID = {v: k for k, v in ExifTags.TAGS.items()}
DT_KEYS = [
    TAG_NAME_TO_ID.get("DateTimeOriginal"),  # Priority: Original shot time
    TAG_NAME_TO_ID.get("DateTimeDigitized"), # Secondary: Digitization time
    TAG_NAME_TO_ID.get("DateTime"),          # Alternative: Modification time
]

# ================= Core Logic =================

def get_exif_datetime(path: Path) -> Optional[datetime]:
    """
    Parse EXIF datetime.
    Returns: datetime object or None (video/no EXIF/error)
    """
    try:
        with Image.open(path) as im:
            exif = im.getexif()
            # Compatibility with older Pillow versions
            if not exif:
                exif = getattr(im, "_getexif", lambda: None)()
            
            if not exif:
                return None

            for k in DT_KEYS:
                if k and k in exif:
                    val = exif[k]
                    # Data cleaning: Remove null bytes (Nikon/Sony devices occasionally)
                    if isinstance(val, str):
                        val = val.strip('\x00').strip()
                        for fmt in DATE_FORMATS:
                            try:
                                return datetime.strptime(val, fmt)
                            except ValueError:
                                continue
    except (UnidentifiedImageError, OSError, ValueError):
        # Non-image files or corrupted headers are expected exceptions
        return None
    except Exception:
        return None
    return None


def get_fs_datetime(path: Path) -> datetime:
    """[Fallback] Get the file system modification time (mtime)."""
    try:
        ts = path.stat().st_mtime
        return datetime.fromtimestamp(ts)
    except OSError:
        return datetime.now()


def compute_target_date(path: Path) -> str:
    """Calculate the target date string in YYYYMMDD format."""
    dt = get_exif_datetime(path)
    if not dt:
        dt = get_fs_datetime(path)
    return dt.strftime("%Y%m%d")


def resolve_collision(path: Path) -> Path:
    """
    Conflict resolution strategy: Automatically increment the filename.
    e.g. photo.jpg -> photo_1.jpg -> photo_2.jpg
    """
    if not path.exists():
        return path
    
    stem = path.stem
    suffix = path.suffix
    counter = 1
    while True:
        new_path = path.with_name(f"{stem}_{counter}{suffix}")
        if not new_path.exists():
            return new_path
        counter += 1


def plan_file_action(path: Path, rewrite: bool) -> Optional[Tuple[str, str]]:
    """
    Analyze a single file and decide the action type.
    Returns: (new_filename, action_type) or None
    """
    filename = path.name
    match = DATE_PREFIX_RE.match(filename)
    has_prefix = bool(match)
    current_prefix = match.group(1) if match else None
    
    target_date = compute_target_date(path)
    
    # Case 1: No prefix -> Add one
    if not has_prefix:
        return f"{target_date}-{filename}", "RENAME"
    
    # Case 2: With prefix and force rewrite -> Check if update is needed
    if rewrite:
        if current_prefix == target_date:
            return None # Date matches, skip
        
        base_name = DATE_PREFIX_RE.sub("", filename, count=1)
        return f"{target_date}-{base_name}", "UPDATE"
        
    # Case 3: With prefix and no force rewrite -> Skip
    return None


def scan_and_plan(root_dir: Path, allow_ext: Set[str], recursive: bool, rewrite: bool):
    """Scan the directory and generate a task list."""
    plan = []
    stats = {
        "total_scanned": 0, "planned": 0,
        "skipped_ext": 0, "skipped_prefixed": 0, "skipped_noop": 0
    }
    
    # Iterator selection
    iterator = root_dir.rglob("*") if recursive else root_dir.iterdir()
    
    print(f"Scanning directory: {root_dir}")
    print(f"Mode: {'Recursive' if recursive else 'Flat (Current dir only)'}")
    
    try:
        # Convert to list to get total number (for progress bar estimation)
        files = [p for p in iterator if p.is_file()]
    except OSError as e:
        sys.stderr.write(f"Error accessing directory: {e}\n")
        sys.exit(1)

    stats["total_scanned"] = len(files)

    for idx, path in enumerate(files, 1):
        # Scan progress (refresh every 100 files)
        if idx % 100 == 0:
            print(f"\rAnalyzing... [{idx}/{stats['total_scanned']}]", end="", flush=True)

        # 1. Extension filtering
        if allow_ext:
            ext = path.suffix.lstrip(".").lower()
            if ext not in allow_ext:
                stats["skipped_ext"] += 1
                continue

        # 2. Plan the action
        result = plan_file_action(path, rewrite)
        
        if result is None:
            if DATE_PREFIX_RE.match(path.name):
                stats["skipped_prefixed"] += 1
            else:
                stats["skipped_noop"] += 1
            continue

        new_filename, action_type = result
        dest_path = path.with_name(new_filename)

        # 3. Collision detection (Simulation)
        if dest_path.exists():
            unique_path = resolve_collision(dest_path)
            if unique_path != dest_path:
                action_type += " (AUTO-RESOLVE)"
                dest_path = unique_path
        
        plan.append({
            "src": path,
            "dst": dest_path,
            "action": action_type
        })
        stats["planned"] += 1

    print(f"\rScan complete. Files to process: {stats['planned']}".ljust(60))
    return plan, stats


def print_preview(plan: List[Dict]):
    """Print a preview summary (First 10)."""
    if not plan:
        print("No changes needed.")
        return
    
    sorted_plan = sorted(plan, key=lambda x: x["src"].name)
    limit = 10
    total = len(plan)
    
    # Fix display logic: Show the smaller value of limit and total
    display_count = min(limit, total)
    
    print(f"\n--- Plan Preview (Showing {display_count}/{total}) ---")
    for item in sorted_plan[:limit]:
        print(f"[{item['action']}] {item['src'].name} -> {item['dst'].name}")
    
    if total > limit:
        print(f"... and {total - limit} more.")
    print("-" * 40)


def execute_plan(plan: List[Dict], verbose: bool = False) -> int:
    """Execute the renaming plan."""
    success = 0
    total = len(plan)
    
    print(f"\n>>> Executing ({'Verbose' if verbose else 'Quiet'} Mode)...")
    
    for idx, item in enumerate(plan, 1):
        src = item["src"]
        dst = item["dst"]
        
        try:
            src.rename(dst)
            success += 1
            
            if verbose:
                # Verbose mode: Keep logs
                print(f"[{idx}/{total}] OK: {src.name} -> {dst.name}")
            else:
                # Default mode: Single line refresh
                # Use ljust to fill spaces and prevent old characters from lingering
                msg = f"Progress: [{idx}/{total}] {src.name}"
                print(f"\r{msg[:75].ljust(80)}", end="", flush=True)
                
        except OSError as e:
            if not verbose: print() # Ensure error message starts on a new line
            sys.stderr.write(f"[ERROR] Failed to rename {src.name}: {e}\n")
    
    if not verbose: print()
    print(f"Done. Successfully renamed: {success}/{total}")
    return success


# ================= Argument Parsing and Entry =================

def parse_arguments():
    parser = argparse.ArgumentParser(
        description="Standard Industrial Photo Renamer",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="Example:\n  python photo_renamer.py ./photos -r -v -e jpg,arw"
    )
    
    # Positional argument
    parser.add_argument("folder", help="Target directory path")

    # Optional arguments (Short & Long flags)
    parser.add_argument("-r", "--recursive", action="store_true",
                        help="Enable recursive scanning (subdirectories)")
    
    parser.add_argument("-n", "--dry-run", action="store_true",
                        help="Preview mode: Show plan without executing changes")
    
    parser.add_argument("-y", "--yes", action="store_true",
                        help="Non-interactive mode: Skip confirmation prompts")
    
    parser.add_argument("-v", "--verbose", action="store_true",
                        help="Verbose output: Print every file operation detail")
    
    parser.add_argument("-e", "--ext", type=str, default="",
                        help="Filter by extensions (comma-separated, e.g., jpg,mp4)")
    
    parser.add_argument("-w", "--rewrite", action="store_true",
                        help="Force rewrite: Update prefix even if it exists")

    return parser.parse_args()


if __name__ == "__main__":
    args = parse_arguments()
    root_dir = Path(args.folder)
    
    # Path check
    if not root_dir.exists():
        sys.stderr.write(f"Error: Directory not found: {root_dir}\n")
        sys.exit(1)

    # Extension parsing
    allow_ext = set()
    if args.ext.strip():
        allow_ext = {e.strip().lower() for e in args.ext.split(",") if e.strip()}

    # 1. Scan and plan
    plan, stats = scan_and_plan(
        root_dir, 
        allow_ext, 
        recursive=args.recursive, 
        rewrite=args.rewrite
    )

    # 2. Dry-run mode
    if args.dry_run:
        print_preview(plan)
        print("\n[Dry-Run] No files were modified.")
        sys.exit(0)

    # 3. Interactive confirmation logic
    if not plan:
        print("No files match criteria.")
        sys.exit(0)

    should_run = False
    if args.yes:
        should_run = True
    else:
        print_preview(plan)
        print(f"\nTotal files to rename: {len(plan)}")
        try:
            ans = input("Proceed with changes? [y/N]: ").strip().lower()
            if ans == 'y':
                should_run = True
            else:
                print("Operation cancelled.")
        except KeyboardInterrupt:
            print("\nOperation cancelled.")
            sys.exit(130)

    # 4. Execute
    if should_run:
        execute_plan(plan, verbose=args.verbose)
        sys.exit(0)
