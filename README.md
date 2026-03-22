# xmp-to-dng

Convert Lightroom `.xmp` presets to `.dng` files for use in **Lightroom Mobile** — no plugins, no manual clicking, works for 1000+ presets at once.

---

## Why this exists

Lightroom Mobile can't import `.xmp` presets directly. The workaround is to apply each preset to a photo and export it as a DNG — but doing that manually for hundreds of presets is painful. This tool automates the entire process.

---

## Features

- Recursively scans subfolders for all `.xmp` presets
- Mirrors your subfolder structure in the output folder
- Resumable — skips already-converted files if interrupted
- Two versions: a **GUI** (click to browse) and a **CLI** (script with config)
- Covers all major develop settings: tone, HSL, curves, grain, vignette, color grading, noise reduction, and more
- No Lightroom Classic required during conversion

---

## Requirements

- **Python 3.x** — [python.org](https://python.org)
- **exiftool** — [exiftool.org](https://exiftool.org)
- A **dummy DNG/RAW file** — any neutral photo in DNG, RAW, NEF, CR2, ARW, or JPG format

### Installing exiftool (Windows)

1. Go to [exiftool.org](https://exiftool.org) and download the *Windows Executable* (.zip)
2. Extract it — you'll get `exiftool(-k).exe`
3. Rename it to `exiftool.exe`
4. Move `exiftool.exe` to `C:\Windows\`
5. Move `exiftool_files` to `C:\Windows\`
5. Verify: open Command Prompt and run `exiftool -ver`

### Installing exiftool (macOS)

```bash
brew install exiftool
```

---

## Usage

### GUI version (recommended)

```bash
python xmp_to_dng_gui.py
```

1. Click **Browse** next to each field to select:
   - Your dummy DNG/RAW file
   - The root folder containing your `.xmp` presets
   - The output folder for converted DNGs
2. Click **Convert Presets →**
3. Watch the live log and progress bar
4. Done — your DNGs are in the output folder

![GUI screenshot placeholder](docs/screenshot.png)

### CLI version

Open `xmp_to_dng.py` in any text editor and edit the three lines in the `CONFIG` section:

```python
DUMMY_DNG   = r"C:\path\to\your\dummy.dng"
XMP_ROOT    = r"C:\path\to\your\xmp\presets"
OUTPUT_ROOT = r"C:\path\to\output\dngs"
```

Then run:

```bash
python xmp_to_dng.py
```

---

## Importing DNGs into Lightroom Mobile

1. Transfer the output folder to your phone (via USB, Google Drive, iCloud, etc.)
2. Open **Lightroom Mobile**
3. Open any DNG from the folder
4. Tap **⋯ → Create Preset**
5. Name it and save — it's now available across all your photos

---

## What settings are supported

| Category | Settings |
|---|---|
| Tone | Exposure, Contrast, Highlights, Shadows, Whites, Blacks |
| Presence | Clarity, Dehaze, Vibrance, Saturation |
| White Balance | Temperature, Tint |
| HSL | Hue, Saturation, Luminance for all 8 color ranges |
| Tone Curve | Parametric Shadows, Darks, Lights, Highlights |
| Split Toning | Shadow/Highlight Hue, Saturation, Balance |
| Sharpening | Amount, Radius, Detail, Edge Masking |
| Noise Reduction | Luminance, Color |
| Vignette | Post-crop amount, midpoint, feather, roundness, style |
| Grain | Amount, Size, Frequency |
| Other | Process Version, Camera Profile, Look Name |

---

## Log output

| Symbol | Meaning |
|---|---|
| `OK` | Preset converted successfully |
| `WARN` | No recognized settings found in the XMP — DNG saved as plain copy |
| `SKIP` | File already existed, skipped (resumable mode) |
| `FAIL` | exiftool error — check the message for details |

---

## Troubleshooting

**`exiftool not found`**
Make sure `exiftool.exe` is in `C:\Windows\` and run `exiftool -ver` in Command Prompt to confirm.

**`No .xmp files found`**
Double-check the XMP root folder path. The script scans recursively so you only need the top-level folder.

**Presets look wrong in Lightroom Mobile**
Some presets may use settings not yet in the tag map. Open an issue with the `.xmp` file contents and it can be added.

**Script froze / interrupted mid-run**
Just run it again with *Skip already-converted files* enabled — it will pick up where it left off.

---

## Contributing

Pull requests welcome. If you find presets that don't convert correctly, open an issue and include the `.xmp` file contents so the parser can be improved.

---

## License

MIT — free to use, modify, and distribute.
