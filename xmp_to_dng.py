"""
xmp_to_dng.py
-------------
Converts 1000+ Lightroom .xmp presets to DNG files suitable for Lightroom Mobile.

Requirements:
  - Python 3.x
  - exiftool installed and on PATH (exiftool -ver should work in Command Prompt)
  - A dummy DNG file (any neutral RAW/DNG photo)

Usage:
  1. Edit the CONFIG section below
  2. Open Command Prompt in the folder containing this script
  3. Run: python xmp_to_dng.py
"""

import os
import shutil
import subprocess
import sys
from pathlib import Path

# =============================================================================
# CONFIG — Edit these paths before running
# =============================================================================

# Path to your dummy DNG (a neutral, flat RAW/DNG photo — any will do)
DUMMY_DNG = r"C:\path\to\your\dummy.dng"

# Root folder containing all your .xmp presets (subfolders are scanned recursively)
XMP_ROOT = r"C:\path\to\your\xmp\presets"

# Where the output DNGs will be saved (will be created if it doesn't exist)
# Subfolder structure from XMP_ROOT will be mirrored here
OUTPUT_ROOT = r"C:\path\to\output\dngs"

# =============================================================================
# END CONFIG
# =============================================================================


def check_exiftool():
    """Verify exiftool is accessible."""
    try:
        result = subprocess.run(
            ["exiftool", "-ver"],
            capture_output=True, text=True, check=True
        )
        print(f"exiftool version: {result.stdout.strip()}")
        return True
    except FileNotFoundError:
        print("ERROR: exiftool not found. Make sure exiftool.exe is in C:\\Windows\\")
        print("Download from: https://exiftool.org")
        return False
    except subprocess.CalledProcessError as e:
        print(f"ERROR: exiftool check failed: {e}")
        return False


def read_xmp(xmp_path):
    """Read raw XMP content from file. Returns string or None."""
    try:
        with open(xmp_path, "r", encoding="utf-8", errors="ignore") as f:
            return f.read().strip()
    except Exception as e:
        print(f"  WARNING: Could not read {xmp_path}: {e}")
        return None


def has_develop_settings(xmp_content):
    """Check if the XMP has actual develop settings worth embedding."""
    if not xmp_content:
        return False
    return 'xmlns:crs=' in xmp_content and 'crs:HasSettings="True"' in xmp_content


def convert_xmp_to_dng(xmp_path, dummy_dng, output_path):
    """
    Copy the dummy DNG, then embed the full XMP block into it via exiftool.
    Returns (ok: bool, reason: str).
    """
    output_path.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(dummy_dng, output_path)

    xmp_content = read_xmp(xmp_path)
    if not has_develop_settings(xmp_content):
        return True, "no_settings"

    cmd = [
        "exiftool",
        "-overwrite_original",
        f"-xmp={xmp_content}",
        str(output_path)
    ]

    try:
        subprocess.run(cmd, capture_output=True, text=True, check=True)
        return True, "ok"
    except subprocess.CalledProcessError as e:
        print(f"  ERROR: {e.stderr.strip()}")
        if output_path.exists():
            output_path.unlink()
        return False, e.stderr.strip()


def main():
    print("=" * 60)
    print("XMP → DNG Converter for Lightroom Mobile")
    print("=" * 60)

    # --- Validate config ---
    errors = []
    if not os.path.isfile(DUMMY_DNG):
        errors.append(f"Dummy DNG not found: {DUMMY_DNG}")
    if not os.path.isdir(XMP_ROOT):
        errors.append(f"XMP root folder not found: {XMP_ROOT}")
    if errors:
        for e in errors:
            print(f"CONFIG ERROR: {e}")
        print("\nPlease edit the CONFIG section at the top of this script and try again.")
        sys.exit(1)

    if not check_exiftool():
        sys.exit(1)

    # --- Find all .xmp files ---
    xmp_root = Path(XMP_ROOT)
    output_root = Path(OUTPUT_ROOT)
    all_xmps = list(xmp_root.rglob("*.xmp"))

    if not all_xmps:
        print(f"No .xmp files found under {XMP_ROOT}")
        sys.exit(1)

    print(f"\nFound {len(all_xmps)} .xmp presets")
    print(f"Output folder: {OUTPUT_ROOT}\n")

    # --- Convert ---
    success_count = 0
    fail_count = 0
    skip_count = 0
    no_settings_count = 0

    for i, xmp_path in enumerate(all_xmps, 1):
        # Mirror subfolder structure in output
        relative = xmp_path.relative_to(xmp_root)
        output_path = output_root / relative.with_suffix(".dng")

        # Skip if already converted (useful for resuming interrupted runs)
        if output_path.exists():
            print(f"[{i}/{len(all_xmps)}] SKIP  {relative}")
            skip_count += 1
            continue

        ok, reason = convert_xmp_to_dng(xmp_path, DUMMY_DNG, output_path)

        if ok:
            success_count += 1
            if reason == "no_settings":
                no_settings_count += 1
                print(f"[{i}/{len(all_xmps)}] WARN  {relative}")
            else:
                print(f"[{i}/{len(all_xmps)}] OK    {relative}")
        else:
            fail_count += 1
            print(f"[{i}/{len(all_xmps)}] FAIL  {relative}  →  {reason}")

    # --- Summary ---
    print("\n" + "=" * 60)
    print("Done!")
    print(f"  Converted         : {success_count}")
    print(f"  Skipped           : {skip_count} (already existed)")
    print(f"  No settings found : {no_settings_count}")
    print(f"  Failed            : {fail_count}")
    print(f"\nDNGs saved to: {OUTPUT_ROOT}")
    if fail_count > 0:
        print("Check the output above for details on any failures.")
    print("=" * 60)


if __name__ == "__main__":
    main()
