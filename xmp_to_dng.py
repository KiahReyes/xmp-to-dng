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
import re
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


# XMP develop tags we care about — these map directly to exiftool writable tags
# Add or remove entries here if you need to support more/fewer settings
XMP_TAG_MAP = {
    # Tone
    "Exposure2012":         "XMP-crs:Exposure2012",
    "Contrast2012":         "XMP-crs:Contrast2012",
    "Highlights2012":       "XMP-crs:Highlights2012",
    "Shadows2012":          "XMP-crs:Shadows2012",
    "Whites2012":           "XMP-crs:Whites2012",
    "Blacks2012":           "XMP-crs:Blacks2012",
    # Presence
    "Clarity2012":          "XMP-crs:Clarity2012",
    "Dehaze":               "XMP-crs:Dehaze",
    "Vibrance":             "XMP-crs:Vibrance",
    "Saturation":           "XMP-crs:Saturation",
    # White balance
    "Temperature":          "XMP-crs:Temperature",
    "Tint":                 "XMP-crs:Tint",
    # Sharpening
    "Sharpness":            "XMP-crs:Sharpness",
    "SharpenRadius":        "XMP-crs:SharpenRadius",
    "SharpenDetail":        "XMP-crs:SharpenDetail",
    "SharpenEdgeMasking":   "XMP-crs:SharpenEdgeMasking",
    # Noise reduction
    "LuminanceSmoothing":   "XMP-crs:LuminanceSmoothing",
    "LuminanceNoiseReductionDetail": "XMP-crs:LuminanceNoiseReductionDetail",
    "ColorNoiseReduction":  "XMP-crs:ColorNoiseReduction",
    # HSL
    "HueAdjustmentRed":     "XMP-crs:HueAdjustmentRed",
    "HueAdjustmentOrange":  "XMP-crs:HueAdjustmentOrange",
    "HueAdjustmentYellow":  "XMP-crs:HueAdjustmentYellow",
    "HueAdjustmentGreen":   "XMP-crs:HueAdjustmentGreen",
    "HueAdjustmentAqua":    "XMP-crs:HueAdjustmentAqua",
    "HueAdjustmentBlue":    "XMP-crs:HueAdjustmentBlue",
    "HueAdjustmentPurple":  "XMP-crs:HueAdjustmentPurple",
    "HueAdjustmentMagenta": "XMP-crs:HueAdjustmentMagenta",
    "SaturationAdjustmentRed":     "XMP-crs:SaturationAdjustmentRed",
    "SaturationAdjustmentOrange":  "XMP-crs:SaturationAdjustmentOrange",
    "SaturationAdjustmentYellow":  "XMP-crs:SaturationAdjustmentYellow",
    "SaturationAdjustmentGreen":   "XMP-crs:SaturationAdjustmentGreen",
    "SaturationAdjustmentAqua":    "XMP-crs:SaturationAdjustmentAqua",
    "SaturationAdjustmentBlue":    "XMP-crs:SaturationAdjustmentBlue",
    "SaturationAdjustmentPurple":  "XMP-crs:SaturationAdjustmentPurple",
    "SaturationAdjustmentMagenta": "XMP-crs:SaturationAdjustmentMagenta",
    "LuminanceAdjustmentRed":      "XMP-crs:LuminanceAdjustmentRed",
    "LuminanceAdjustmentOrange":   "XMP-crs:LuminanceAdjustmentOrange",
    "LuminanceAdjustmentYellow":   "XMP-crs:LuminanceAdjustmentYellow",
    "LuminanceAdjustmentGreen":    "XMP-crs:LuminanceAdjustmentGreen",
    "LuminanceAdjustmentAqua":     "XMP-crs:LuminanceAdjustmentAqua",
    "LuminanceAdjustmentBlue":     "XMP-crs:LuminanceAdjustmentBlue",
    "LuminanceAdjustmentPurple":   "XMP-crs:LuminanceAdjustmentPurple",
    "LuminanceAdjustmentMagenta":  "XMP-crs:LuminanceAdjustmentMagenta",
    # Split toning / Color grading
    "SplitToningShadowHue":        "XMP-crs:SplitToningShadowHue",
    "SplitToningShadowSaturation": "XMP-crs:SplitToningShadowSaturation",
    "SplitToningHighlightHue":     "XMP-crs:SplitToningHighlightHue",
    "SplitToningHighlightSaturation": "XMP-crs:SplitToningHighlightSaturation",
    "SplitToningBalance":          "XMP-crs:SplitToningBalance",
    # Tone curve
    "ParametricShadows":    "XMP-crs:ParametricShadows",
    "ParametricDarks":      "XMP-crs:ParametricDarks",
    "ParametricLights":     "XMP-crs:ParametricLights",
    "ParametricHighlights": "XMP-crs:ParametricHighlights",
    # Vignette
    "LensManualDistortionAmount": "XMP-crs:LensManualDistortionAmount",
    "VignetteAmount":       "XMP-crs:VignetteAmount",
    "PostCropVignetteAmount":      "XMP-crs:PostCropVignetteAmount",
    "PostCropVignetteMidpoint":    "XMP-crs:PostCropVignetteMidpoint",
    "PostCropVignetteFeather":     "XMP-crs:PostCropVignetteFeather",
    "PostCropVignetteRoundness":   "XMP-crs:PostCropVignetteRoundness",
    "PostCropVignetteStyle":       "XMP-crs:PostCropVignetteStyle",
    # Grain
    "GrainAmount":          "XMP-crs:GrainAmount",
    "GrainSize":            "XMP-crs:GrainSize",
    "GrainFrequency":       "XMP-crs:GrainFrequency",
    # Process version
    "ProcessVersion":       "XMP-crs:ProcessVersion",
    "CameraProfile":        "XMP-crs:CameraProfile",
    "LookName":             "XMP-crs:LookName",
}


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


def parse_xmp(xmp_path):
    """
    Parse develop settings from an .xmp file.
    Returns a dict of {setting_name: value} for known tags.
    """
    settings = {}
    try:
        with open(xmp_path, "r", encoding="utf-8", errors="ignore") as f:
            content = f.read()

        for tag in XMP_TAG_MAP:
            # Match both attribute style: crs:Tag="value"
            # and element style: <crs:Tag>value</crs:Tag>
            patterns = [
                rf'crs:{tag}="([^"]+)"',
                rf'<crs:{tag}>([^<]+)</crs:{tag}>',
            ]
            for pattern in patterns:
                match = re.search(pattern, content)
                if match:
                    settings[tag] = match.group(1).strip()
                    break

    except Exception as e:
        print(f"  WARNING: Could not parse {xmp_path}: {e}")

    return settings


def build_exiftool_args(settings):
    """Convert parsed settings dict to exiftool -TAG=VALUE arguments."""
    args = []
    for tag_name, value in settings.items():
        exiftool_tag = XMP_TAG_MAP.get(tag_name)
        if exiftool_tag:
            args.append(f"-{exiftool_tag}={value}")
    return args


def convert_xmp_to_dng(xmp_path, dummy_dng, output_path):
    """
    Copy the dummy DNG, then write XMP develop settings into it via exiftool.
    Returns True on success, False on failure.
    """
    # Make sure output directory exists
    output_path.parent.mkdir(parents=True, exist_ok=True)

    # Copy dummy DNG to output location
    shutil.copy2(dummy_dng, output_path)

    # Parse the XMP settings
    settings = parse_xmp(xmp_path)
    if not settings:
        print(f"  WARNING: No recognized settings found in {xmp_path.name} — DNG will be a plain copy")

    # Build exiftool command
    exiftool_args = build_exiftool_args(settings)
    if not exiftool_args:
        return True  # Still save the plain DNG, just no settings to write

    cmd = [
        "exiftool",
        "-overwrite_original",   # Don't create _original backup files
        *exiftool_args,
        str(output_path)
    ]

    try:
        result = subprocess.run(
            cmd,
            capture_output=True, text=True, check=True
        )
        return True
    except subprocess.CalledProcessError as e:
        print(f"  ERROR writing tags to {output_path.name}: {e.stderr.strip()}")
        # Clean up failed output
        if output_path.exists():
            output_path.unlink()
        return False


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

    for i, xmp_path in enumerate(all_xmps, 1):
        # Mirror subfolder structure in output
        relative = xmp_path.relative_to(xmp_root)
        output_path = output_root / relative.with_suffix(".dng")

        # Skip if already converted (useful for resuming interrupted runs)
        if output_path.exists():
            print(f"[{i}/{len(all_xmps)}] SKIP (already exists): {relative}")
            skip_count += 1
            continue

        print(f"[{i}/{len(all_xmps)}] Converting: {relative}")
        ok = convert_xmp_to_dng(xmp_path, DUMMY_DNG, output_path)

        if ok:
            success_count += 1
        else:
            fail_count += 1

    # --- Summary ---
    print("\n" + "=" * 60)
    print("Done!")
    print(f"  Converted : {success_count}")
    print(f"  Skipped   : {skip_count} (already existed)")
    print(f"  Failed    : {fail_count}")
    print(f"\nDNGs saved to: {OUTPUT_ROOT}")
    if fail_count > 0:
        print("Check the output above for details on any failures.")
    print("=" * 60)


if __name__ == "__main__":
    main()
