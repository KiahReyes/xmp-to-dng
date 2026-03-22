"""
xmp_to_dng_gui.py
-----------------
Converts Lightroom .xmp presets to DNG files for Lightroom Mobile.
GUI version — no config editing needed, just browse for your folders.

Requirements:
  - Python 3.x (tkinter is included)
  - exiftool installed and on PATH
"""

import os
import re
import shutil
import subprocess
import sys
import threading
from pathlib import Path
import tkinter as tk
from tkinter import filedialog, messagebox, ttk


# =============================================================================
# XMP tag map — develop settings we extract and write into the DNG
# =============================================================================
XMP_TAG_MAP = {
    "Exposure2012":         "XMP-crs:Exposure2012",
    "Contrast2012":         "XMP-crs:Contrast2012",
    "Highlights2012":       "XMP-crs:Highlights2012",
    "Shadows2012":          "XMP-crs:Shadows2012",
    "Whites2012":           "XMP-crs:Whites2012",
    "Blacks2012":           "XMP-crs:Blacks2012",
    "Clarity2012":          "XMP-crs:Clarity2012",
    "Dehaze":               "XMP-crs:Dehaze",
    "Vibrance":             "XMP-crs:Vibrance",
    "Saturation":           "XMP-crs:Saturation",
    "Temperature":          "XMP-crs:Temperature",
    "Tint":                 "XMP-crs:Tint",
    "Sharpness":            "XMP-crs:Sharpness",
    "SharpenRadius":        "XMP-crs:SharpenRadius",
    "SharpenDetail":        "XMP-crs:SharpenDetail",
    "SharpenEdgeMasking":   "XMP-crs:SharpenEdgeMasking",
    "LuminanceSmoothing":   "XMP-crs:LuminanceSmoothing",
    "LuminanceNoiseReductionDetail": "XMP-crs:LuminanceNoiseReductionDetail",
    "ColorNoiseReduction":  "XMP-crs:ColorNoiseReduction",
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
    "SplitToningShadowHue":        "XMP-crs:SplitToningShadowHue",
    "SplitToningShadowSaturation": "XMP-crs:SplitToningShadowSaturation",
    "SplitToningHighlightHue":     "XMP-crs:SplitToningHighlightHue",
    "SplitToningHighlightSaturation": "XMP-crs:SplitToningHighlightSaturation",
    "SplitToningBalance":          "XMP-crs:SplitToningBalance",
    "ParametricShadows":    "XMP-crs:ParametricShadows",
    "ParametricDarks":      "XMP-crs:ParametricDarks",
    "ParametricLights":     "XMP-crs:ParametricLights",
    "ParametricHighlights": "XMP-crs:ParametricHighlights",
    "VignetteAmount":       "XMP-crs:VignetteAmount",
    "PostCropVignetteAmount":      "XMP-crs:PostCropVignetteAmount",
    "PostCropVignetteMidpoint":    "XMP-crs:PostCropVignetteMidpoint",
    "PostCropVignetteFeather":     "XMP-crs:PostCropVignetteFeather",
    "PostCropVignetteRoundness":   "XMP-crs:PostCropVignetteRoundness",
    "PostCropVignetteStyle":       "XMP-crs:PostCropVignetteStyle",
    "GrainAmount":          "XMP-crs:GrainAmount",
    "GrainSize":            "XMP-crs:GrainSize",
    "GrainFrequency":       "XMP-crs:GrainFrequency",
    "ProcessVersion":       "XMP-crs:ProcessVersion",
    "CameraProfile":        "XMP-crs:CameraProfile",
    "LookName":             "XMP-crs:LookName",
}


# =============================================================================
# Core conversion logic (same as CLI version)
# =============================================================================

def parse_xmp(xmp_path):
    settings = {}
    try:
        with open(xmp_path, "r", encoding="utf-8", errors="ignore") as f:
            content = f.read()
        for tag in XMP_TAG_MAP:
            patterns = [
                rf'crs:{tag}="([^"]+)"',
                rf'<crs:{tag}>([^<]+)</crs:{tag}>',
            ]
            for pattern in patterns:
                match = re.search(pattern, content)
                if match:
                    settings[tag] = match.group(1).strip()
                    break
    except Exception:
        pass
    return settings


def convert_xmp_to_dng(xmp_path, dummy_dng, output_path):
    output_path.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(dummy_dng, output_path)
    settings = parse_xmp(xmp_path)
    if not settings:
        return True, "no_settings"

    args = []
    for tag_name, value in settings.items():
        exiftool_tag = XMP_TAG_MAP.get(tag_name)
        if exiftool_tag:
            args.append(f"-{exiftool_tag}={value}")

    if not args:
        return True, "no_settings"

    cmd = ["exiftool", "-overwrite_original", *args, str(output_path)]
    try:
        subprocess.run(cmd, capture_output=True, text=True, check=True)
        return True, "ok"
    except subprocess.CalledProcessError as e:
        if output_path.exists():
            output_path.unlink()
        return False, str(e.stderr.strip())


# =============================================================================
# GUI
# =============================================================================

class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("XMP → DNG Converter")
        self.resizable(False, False)
        self.configure(bg="#1a1a2e")
        self._build_ui()
        self._conversion_thread = None
        self._cancel_flag = threading.Event()

    # ------------------------------------------------------------------ UI build

    def _build_ui(self):
        ACCENT   = "#e94560"
        BG       = "#1a1a2e"
        PANEL    = "#16213e"
        TEXT     = "#eaeaea"
        MUTED    = "#8892a4"
        ENTRY_BG = "#0f3460"
        BTN_BG   = "#e94560"
        BTN_FG   = "#ffffff"
        FONT     = ("Segoe UI", 10)
        FONT_SM  = ("Segoe UI", 9)
        FONT_LG  = ("Segoe UI", 13, "bold")

        # Title bar
        title_frame = tk.Frame(self, bg=BG, pady=18)
        title_frame.pack(fill="x", padx=28)
        tk.Label(title_frame, text="XMP → DNG", font=("Segoe UI", 22, "bold"),
                 fg=ACCENT, bg=BG).pack(side="left")
        tk.Label(title_frame, text="  Lightroom Preset Converter",
                 font=("Segoe UI", 13), fg=MUTED, bg=BG).pack(side="left", pady=6)

        # Divider
        tk.Frame(self, bg=ACCENT, height=2).pack(fill="x", padx=28)

        # Paths panel
        paths_frame = tk.Frame(self, bg=PANEL, padx=24, pady=20)
        paths_frame.pack(fill="x", padx=28, pady=16)

        self.dummy_var  = tk.StringVar()
        self.xmp_var    = tk.StringVar()
        self.output_var = tk.StringVar()

        def path_row(parent, label, var, mode):
            row = tk.Frame(parent, bg=PANEL)
            row.pack(fill="x", pady=6)
            tk.Label(row, text=label, font=FONT, fg=MUTED, bg=PANEL,
                     width=18, anchor="w").pack(side="left")
            entry = tk.Entry(row, textvariable=var, font=FONT_SM,
                             bg=ENTRY_BG, fg=TEXT, insertbackground=TEXT,
                             relief="flat", bd=0)
            entry.pack(side="left", fill="x", expand=True, ipady=6, padx=(0, 8))

            def browse(m=mode, v=var):
                if m == "file":
                    path = filedialog.askopenfilename(
                        title="Select dummy DNG/RAW",
                        filetypes=[("Image files", "*.dng *.raw *.nef *.cr2 *.arw *.jpg *.jpeg"), ("All files", "*.*")]
                    )
                elif m == "folder_in":
                    path = filedialog.askdirectory(title="Select XMP presets folder")
                else:
                    path = filedialog.askdirectory(title="Select output folder")
                if path:
                    v.set(path)

            tk.Button(row, text="Browse", font=FONT_SM,
                      bg=BTN_BG, fg=BTN_FG, relief="flat",
                      activebackground=ACCENT, activeforeground=BTN_FG,
                      cursor="hand2", padx=12, pady=4,
                      command=browse).pack(side="left")

        path_row(paths_frame, "Dummy DNG / RAW",  self.dummy_var,  "file")
        path_row(paths_frame, "XMP Presets Folder", self.xmp_var,  "folder_in")
        path_row(paths_frame, "Output Folder",    self.output_var, "folder_out")

        # Options row
        opts_frame = tk.Frame(self, bg=BG, padx=28, pady=10)
        opts_frame.pack(fill="x")

        self.skip_existing_var = tk.BooleanVar(value=True)
        tk.Checkbutton(opts_frame, text="Skip already-converted files (resumable)",
                       variable=self.skip_existing_var,
                       font=FONT_SM, fg=MUTED, bg=BG,
                       selectcolor=ENTRY_BG, activebackground=BG,
                       activeforeground=TEXT).pack(side="left")

        self.preset_count_label = tk.Label(opts_frame, text="", font=FONT_SM,
                                           fg=MUTED, bg=BG)
        self.preset_count_label.pack(side="right")

        # Update preset count when XMP folder changes
        self.xmp_var.trace_add("write", self._update_preset_count)

        # Convert / Cancel buttons side by side
        btn_frame = tk.Frame(self, bg=BG, pady=4)
        btn_frame.pack(padx=28, fill="x")
        self.convert_btn = tk.Button(
            btn_frame, text="Convert Presets →",
            font=("Segoe UI", 11, "bold"),
            bg=BTN_BG, fg=BTN_FG, relief="flat",
            activebackground="#c73652", activeforeground=BTN_FG,
            cursor="hand2", pady=10,
            command=self._start_conversion
        )
        self.convert_btn.pack(side="left", fill="x", expand=True, padx=(0, 6))

        self.cancel_btn = tk.Button(
            btn_frame, text="Cancel",
            font=("Segoe UI", 11, "bold"),
            bg="#2e2e4e", fg="#f87171", relief="flat",
            activebackground="#3e3e5e", activeforeground="#f87171",
            cursor="hand2", pady=10, state="disabled",
            command=self._cancel_conversion
        )
        self.cancel_btn.pack(side="left", ipadx=20)

        # Progress
        progress_frame = tk.Frame(self, bg=BG, padx=28, pady=10)
        progress_frame.pack(fill="x")

        self.progress_var = tk.DoubleVar()
        style = ttk.Style(self)
        style.theme_use("clam")
        style.configure("Red.Horizontal.TProgressbar",
                        troughcolor=PANEL, background=ACCENT,
                        bordercolor=BG, lightcolor=ACCENT, darkcolor=ACCENT)
        self.progress_bar = ttk.Progressbar(
            progress_frame, variable=self.progress_var,
            style="Red.Horizontal.TProgressbar",
            maximum=100, length=400
        )
        self.progress_bar.pack(fill="x")

        self.status_label = tk.Label(progress_frame, text="Ready",
                                     font=FONT_SM, fg=MUTED, bg=BG, anchor="w")
        self.status_label.pack(fill="x", pady=4)

        # Log box
        log_frame = tk.Frame(self, bg=BG, padx=28, pady=20)
        log_frame.pack(fill="both", expand=True)

        # Log header row with Save and Copy buttons
        log_header = tk.Frame(log_frame, bg=BG)
        log_header.pack(fill="x")
        tk.Label(log_header, text="Log", font=FONT_SM, fg=MUTED, bg=BG,
                 anchor="w").pack(side="left")
        tk.Button(log_header, text="Save Log",
                  font=FONT_SM, bg="#2e2e4e", fg=MUTED, relief="flat",
                  activebackground="#3e3e5e", activeforeground=TEXT,
                  cursor="hand2", padx=8, pady=2,
                  command=self._save_log).pack(side="right", padx=(4, 0))
        tk.Button(log_header, text="Copy Log",
                  font=FONT_SM, bg="#2e2e4e", fg=MUTED, relief="flat",
                  activebackground="#3e3e5e", activeforeground=TEXT,
                  cursor="hand2", padx=8, pady=2,
                  command=self._copy_log).pack(side="right")

        log_inner = tk.Frame(log_frame, bg=PANEL)
        log_inner.pack(fill="both", expand=True)

        self.log = tk.Text(log_inner, height=12, font=("Consolas", 9),
                           bg=PANEL, fg=TEXT, insertbackground=TEXT,
                           relief="flat", bd=0, state="disabled",
                           wrap="none")
        v_scroll = tk.Scrollbar(log_inner, command=self.log.yview,
                                bg=PANEL, troughcolor=PANEL)
        h_scroll = tk.Scrollbar(log_inner, orient="horizontal",
                                command=self.log.xview,
                                bg=PANEL, troughcolor=PANEL)
        self.log.configure(yscrollcommand=v_scroll.set,
                           xscrollcommand=h_scroll.set)
        v_scroll.pack(side="right", fill="y")
        h_scroll.pack(side="bottom", fill="x")
        self.log.pack(side="left", fill="both", expand=True, padx=8, pady=8)

        # Tag colors
        self.log.tag_config("ok",      foreground="#4ade80")
        self.log.tag_config("warn",    foreground="#facc15")
        self.log.tag_config("error",   foreground="#f87171")
        self.log.tag_config("info",    foreground="#60a5fa")
        self.log.tag_config("muted",   foreground=MUTED)

        self.geometry("720x720")
        self.resizable(True, True)

    # ------------------------------------------------------------------ helpers

    def _log(self, msg, tag="muted"):
        self.log.configure(state="normal")
        self.log.insert("end", msg + "\n", tag)
        self.log.see("end")
        self.log.configure(state="disabled")

    def _update_preset_count(self, *_):
        folder = self.xmp_var.get()
        if os.path.isdir(folder):
            count = sum(1 for _ in Path(folder).rglob("*.xmp"))
            self.preset_count_label.config(text=f"{count:,} presets found")
        else:
            self.preset_count_label.config(text="")

    def _set_ui_running(self, running: bool):
        self.convert_btn.config(state="disabled" if running else "normal")
        self.cancel_btn.config(state="normal" if running else "disabled")

    def _cancel_conversion(self):
        self._cancel_flag.set()
        self.cancel_btn.config(state="disabled")
        self.status_label.config(text="Cancelling — finishing current file...")

    def _save_log(self):
        content = self.log.get("1.0", "end").strip()
        if not content:
            messagebox.showinfo("Save Log", "Nothing in the log yet.")
            return
        path = filedialog.asksaveasfilename(
            title="Save log as",
            defaultextension=".txt",
            filetypes=[("Text files", "*.txt"), ("All files", "*.*")],
            initialfile="xmp_to_dng_log.txt"
        )
        if path:
            with open(path, "w", encoding="utf-8") as f:
                f.write(content)
            messagebox.showinfo("Saved", f"Log saved to:\n{path}")

    def _copy_log(self):
        content = self.log.get("1.0", "end").strip()
        if not content:
            messagebox.showinfo("Copy Log", "Nothing in the log yet.")
            return
        self.clipboard_clear()
        self.clipboard_append(content)
        messagebox.showinfo("Copied", "Log copied to clipboard.")

    # ------------------------------------------------------------------ conversion

    def _start_conversion(self):
        dummy  = self.dummy_var.get().strip()
        xmp    = self.xmp_var.get().strip()
        output = self.output_var.get().strip()

        errors = []
        if not dummy or not os.path.isfile(dummy):
            errors.append("• Dummy DNG/RAW file not found or not selected.")
        if not xmp or not os.path.isdir(xmp):
            errors.append("• XMP presets folder not found or not selected.")
        if not output:
            errors.append("• Output folder not selected.")
        if errors:
            messagebox.showerror("Missing paths", "\n".join(errors))
            return

        # Check exiftool
        try:
            subprocess.run(["exiftool", "-ver"], capture_output=True, check=True)
        except FileNotFoundError:
            messagebox.showerror(
                "exiftool not found",
                "exiftool.exe is not on your PATH.\n\n"
                "Download from exiftool.org, rename to exiftool.exe,\n"
                "and move it to C:\\Windows\\"
            )
            return

        self._set_ui_running(True)
        self._cancel_flag.clear()
        self.progress_var.set(0)
        self.log.configure(state="normal")
        self.log.delete("1.0", "end")
        self.log.configure(state="disabled")

        skip = self.skip_existing_var.get()
        self._conversion_thread = threading.Thread(
            target=self._run_conversion,
            args=(dummy, xmp, output, skip),
            daemon=True
        )
        self._conversion_thread.start()

    def _run_conversion(self, dummy, xmp_root, output_root, skip_existing):
        xmp_root_path    = Path(xmp_root)
        output_root_path = Path(output_root)
        all_xmps         = list(xmp_root_path.rglob("*.xmp"))
        total            = len(all_xmps)

        if total == 0:
            self.after(0, lambda: self._log("No .xmp files found in that folder.", "error"))
            self.after(0, lambda: self._set_ui_running(False))
            return

        self.after(0, lambda: self._log(f"Found {total:,} presets. Starting conversion...\n", "info"))

        success = fail = skipped = no_settings = 0

        for i, xmp_path in enumerate(all_xmps, 1):
            # Check for cancellation
            if self._cancel_flag.is_set():
                self.after(0, lambda n=i: self._log(f"\nCancelled after {n-1} files.", "warn"))
                self.after(0, lambda: self.status_label.config(text="Cancelled"))
                self.after(0, lambda: self._set_ui_running(False))
                return
            relative    = xmp_path.relative_to(xmp_root_path)
            output_path = output_root_path / relative.with_suffix(".dng")

            if skip_existing and output_path.exists():
                skipped += 1
                pct = (i / total) * 100
                self.after(0, lambda p=pct, n=i, t=total: (
                    self.progress_var.set(p),
                    self.status_label.config(text=f"{n:,} / {t:,}  —  skipping existing files")
                ))
                continue

            ok, reason = convert_xmp_to_dng(xmp_path, dummy, output_path)
            pct = (i / total) * 100

            if ok:
                success += 1
                if reason == "no_settings":
                    no_settings += 1
                    msg  = f"[{i}/{total}] WARN  {relative}"
                    tag  = "warn"
                else:
                    msg  = f"[{i}/{total}] OK    {relative}"
                    tag  = "ok"
            else:
                fail += 1
                msg  = f"[{i}/{total}] FAIL  {relative}  →  {reason}"
                tag  = "error"

            self.after(0, lambda m=msg, tg=tag, p=pct, n=i, t=total: (
                self._log(m, tg),
                self.progress_var.set(p),
                self.status_label.config(text=f"{n:,} / {t:,}")
            ))

        # Done
        def finish():
            self.progress_var.set(100)
            self._log(
                f"\n{'='*50}\n"
                f"Done!\n"
                f"  Converted : {success:,}\n"
                f"  Skipped   : {skipped:,}\n"
                f"  No settings found : {no_settings:,}\n"
                f"  Failed    : {fail:,}\n"
                f"Output: {output_root}",
                "info"
            )
            self.status_label.config(text=f"Done — {success:,} converted, {fail:,} failed")
            self._set_ui_running(False)
            if fail == 0:
                messagebox.showinfo("Complete", f"All done!\n{success:,} DNGs saved to:\n{output_root}")
            else:
                messagebox.showwarning("Complete with errors",
                    f"{success:,} converted, {fail:,} failed.\nCheck the log for details.")

        self.after(0, finish)


# =============================================================================
# Entry point
# =============================================================================
if __name__ == "__main__":
    app = App()
    app.mainloop()
