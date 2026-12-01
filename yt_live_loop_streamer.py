#!/usr/bin/env python3
"""
YT Live Loop Streamer
Ekta video file ke loop kore YouTube Live e stream korar desktop tool.
Needs: Python 3.9+ and ffmpeg installed (https://ffmpeg.org/download.html)
Stream key is YOUR own YouTube stream key - never share it with anyone.
"""
import json
import os
import subprocess
import sys
import threading
import time

CONFIG_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "yt_loop_config.json")
RTMP_DEFAULT = "rtmp://a.rtmp.youtube.com/live2"

PRESETS = {
    "1080p (6000 kbps)": {"scale": "1920:1080", "vbitrate": "6000k", "maxrate": "6000k", "bufsize": "12000k"},
    "720p (4500 kbps)": {"scale": "1280:720", "vbitrate": "4500k", "maxrate": "4500k", "bufsize": "9000k"},
    "480p (2500 kbps)": {"scale": "854:480", "vbitrate": "2500k", "maxrate": "2500k", "bufsize": "5000k"},
    "Source / Copy (no re-encode, fastest)": None,
}


def build_command(video_path, rtmp_url, preset_name, auto_restart_note=False):
    """Loop stream er ffmpeg command banay."""
    preset = PRESETS.get(preset_name)
    cmd = [
        find_ffmpeg() or "ffmpeg",
        "-re",                      # real-time pace e porbe
        "-stream_loop", "-1",       # infinite loop
        "-i", video_path,
    ]
    if preset is None:
        # Copy mode: video age theke H.264 + AAC holei YouTube e cholbe
        cmd += ["-c", "copy"]
    else:
        w, h = preset["scale"].split(":")
        cmd += [
            "-vf", f"scale={w}:{h}:force_original_aspect_ratio=decrease,pad={w}:{h}:(ow-iw)/2:(oh-ih)/2",
            "-c:v", "libx264", "-preset", "veryfast",
            "-b:v", preset["vbitrate"], "-maxrate", preset["maxrate"], "-bufsize", preset["bufsize"],
            "-pix_fmt", "yuv420p", "-g", "60",
            "-c:a", "aac", "-b:a", "128k", "-ar", "44100",
        ]
    cmd += ["-f", "flv", rtmp_url]
    return cmd


def find_ffmpeg():
    """Bundled ffmpeg (EXE er vitore / pashe) age khuje, na pele system PATH e khuje."""
from shutil import which
    candidates = []
    meipass = getattr(sys, "_MEIPASS", None)
    if meipass:
        candidates += [os.path.join(meipass, "ffmpeg.exe"), os.path.join(meipass, "ffmpeg")]
    if getattr(sys, "frozen", False):
        candidates.append(os.path.join(os.path.dirname(sys.executable), "ffmpeg.exe"))
    here = os.path.dirname(os.path.abspath(__file__))
    candidates += [os.path.join(here, "ffmpeg.exe"), os.path.join(here, "ffmpeg")]
    for c in candidates:
        if os.path.isfile(c):
            return c
    return which("ffmpeg") or which("ffmpeg.exe")


def run_selftest():
    """GUI chara basic check: ffmpeg ache kina + command thik banche kina."""
    ok = True
    ff = find_ffmpeg()
    print("ffmpeg:", ff or "NOT FOUND")
    if not ff:
        ok = False
    cmd = build_command("test.mp4", RTMP_DEFAULT + "/TESTKEY", "720p (4500 kbps)")
    print("command:", " ".join(cmd))
    assert "-stream_loop" in cmd and "-1" in cmd, "loop flag missing"
    assert cmd[-1].endswith("/TESTKEY"), "rtmp url wrong"
    cmd2 = build_command("test.mp4", RTMP_DEFAULT + "/TESTKEY", "Source / Copy (no re-encode, fastest)")
    assert "copy" in cmd2, "copy mode missing"
    print("SELFTEST:", "PASS" if ok else "FAIL (ffmpeg missing)")
    return 0 if ok else 1


# ---------------- GUI ----------------
def main_gui():
    import tkinter as tk
    from tkinter import filedialog, messagebox, scrolledtext

    class App(tk.Tk):
        def __init__(self):
            super().__init__()
            self.title("YT Live Loop Streamer")
            self.geometry("680x560")
            self.minsize(620, 500)
            self.proc = None
            self.streaming = False
            self.start_time = None
            self.restart_count = 0

            self.video_var = tk.StringVar()
            self.key_var = tk.StringVar()
            self.preset_var = tk.StringVar(value="720p (4500 kbps)")
            self.rtmp_var = tk.StringVar(value=RTMP_DEFAULT)
            self.restart_var = tk.BooleanVar(value=True)
            self.savekey_var = tk.BooleanVar(value=False)
            self.status_var = tk.StringVar(value="Status: Stopped")
            self.time_var = tk.StringVar(value="Elapsed: 00:00:00")

            self._load_config()
            self._build_ui()
            self._tick()
            self.protocol("WM_DELETE_WINDOW", self._on_close)

        def _build_ui(self):
            pad = {"padx": 10, "pady": 5}
            frm = tk.Frame(self)
            frm.pack(fill="both", expand=True, padx=8, pady=8)

            tk.Label(frm, text="Video file:").grid(row=0, column=0, sticky="w", **pad)
            tk.Entry(frm, textvariable=self.video_var, width=52).grid(row=0, column=1, sticky="we", **pad)
            tk.Button(frm, text="Browse...", command=self._browse).grid(row=0, column=2, **pad)

            tk.Label(frm, text="YouTube Stream Key:").grid(row=1, column=0, sticky="w", **pad)
            self.key_entry = tk.Entry(frm, textvariable=self.key_var, width=52, show="*")
            self.key_entry.grid(row=1, column=1, sticky="we", **pad)
            self.show_btn = tk.Button(frm, text="Show", command=self._toggle_key)
            self.show_btn.grid(row=1, column=2, **pad)

            tk.Label(frm, text="Quality:").grid(row=2, column=0, sticky="w", **pad)
            tk.OptionMenu(frm, self.preset_var, *PRESETS.keys()).grid(row=2, column=1, sticky="w", **pad)

            tk.Label(frm, text="RTMP Server:").grid(row=3, column=0, sticky="w", **pad)
            tk.Entry(frm, textvariable=self.rtmp_var, width=52).grid(row=3, column=1, sticky="we", **pad)

            opts = tk.Frame(frm)
            opts.grid(row=4, column=0, columnspan=3, sticky="w", **pad)
            tk.Checkbutton(opts, text="Connection pore gele auto-restart (5s por)", variable=self.restart_var).pack(side="left")
            tk.Checkbutton(opts, text="Stream key save kore rakho (nijer PC tei thakbe)", variable=self.savekey_var).pack(side="left")

            btns = tk.Frame(frm)
            btns.grid(row=5, column=0, columnspan=3, **pad)
            self.start_btn = tk.Button(btns, text="▶  Start Live Loop", bg="#c0392b", fg="white",
                                       font=("", 11, "bold"), width=20, command=self._start)
            self.start_btn.pack(side="left", padx=5)
            self.stop_btn = tk.Button(btns, text="■  Stop", width=14, state="disabled", command=self._stop_manual)
            self.stop_btn.pack(side="left", padx=5)
            tk.Button(btns, text="Check ffmpeg", command=self._check_ffmpeg).pack(side="left", padx=5)

            tk.Label(frm, textvariable=self.status_var, font=("", 10, "bold")).grid(row=6, column=0, columnspan=2, sticky="w", **pad)
            tk.Label(frm, textvariable=self.time_var).grid(row=6, column=2, sticky="e", **pad)

            tk.Label(frm, text="Log:").grid(row=7, column=0, sticky="w", **pad)
            self.log = scrolledtext.ScrolledText(frm, height=14, state="disabled", font=("Consolas", 8))
            self.log.grid(row=8, column=0, columnspan=3, sticky="nsew", **pad)
            frm.rowconfigure(8, weight=1)
            frm.columnconfigure(1, weight=1)

            self._log_line("Ready. Age YouTube Studio > Go Live > Stream e giye stream key nao, ekhane boshao.")
            self._log_line("Note: Loop live e gele video ta je pre-recorded, title/description e likhe rakha valo.")

        # ---------- helpers ----------
        def _browse(self):
            p = filedialog.askopenfilename(filetypes=[("Video", "*.mp4 *.mkv *.mov *.webm *.avi"), ("All", "*.*")])
            if p:
                self.video_var.set(p)

        def _toggle_key(self):
            if self.key_entry.cget("show") == "*":
                self.key_entry.config(show="")
                self.show_btn.config(text="Hide")
            else:
                self.key_entry.config(show="*")
                self.show_btn.config(text="Show")

        def _check_ffmpeg(self):
            ff = find_ffmpeg()
            if ff:
                messagebox.showinfo(find_ffmpeg() or "ffmpeg", f"ffmpeg pawa geche:\n{ff}")
            else:
                messagebox.showerror(find_ffmpeg() or "ffmpeg", "ffmpeg pawa jay ni!\nhttps://ffmpeg.org/download.html theke install kore PATH e add koro.")

        def _log_line(self, text):
            self.log.config(state="normal")
            self.log.insert("end", text.rstrip() + "\n")
            self.log.see("end")
            self.log.config(state="disabled")

        def _load_config(self):
            try:
                with open(CONFIG_FILE, "r", encoding="utf-8") as f:
                    cfg = json.load(f)
                self._cfg = cfg
            except Exception:
                self._cfg = {}

        def _apply_config(self):
            cfg = getattr(self, "_cfg", {})
            if cfg.get("video"):
                self.video_var.set(cfg["video"])
            if cfg.get("key"):
                self.key_var.set(cfg["key"])
                self.savekey_var.set(True)
            if cfg.get("preset") in PRESETS:
                self.preset_var.set(cfg["preset"])
            if cfg.get("rtmp"):
                self.rtmp_var.set(cfg["rtmp"])

        def _save_config(self):
            cfg = {
                "video": self.video_var.get().strip(),
                "preset": self.preset_var.get(),
                "rtmp": self.rtmp_var.get().strip(),
                "key": self.key_var.get().strip() if self.savekey_var.get() else "",
            }
            try:
                with open(CONFIG_FILE, "w", encoding="utf-8") as f:
                    json.dump(cfg, f)
            except Exception:
                pass

        # ---------- streaming ----------
        def _start(self):
            video = self.video_var.get().strip()
            key = self.key_var.get().strip()
            if not video or not os.path.isfile(video):
                messagebox.showerror("Error", "Age ekta sothik video file select koro.")
                return
            if not key:
                messagebox.showerror("Error", "YouTube stream key boshao.")
                return
            if not find_ffmpeg():
                self._check_ffmpeg()
                return
            self._apply_config_done = True
            self._save_config()
            self.streaming = True
            self.restart_count = 0
            self.start_time = time.time()
            self.start_btn.config(state="disabled")
            self.stop_btn.config(state="normal")
            self.status_var.set("Status: LIVE (looping)")
            self._launch_ffmpeg()

        def _launch_ffmpeg(self):
            rtmp_full = self.rtmp_var.get().strip().rstrip("/") + "/" + self.key_var.get().strip()
            cmd = build_command(self.video_var.get().strip(), rtmp_full, self.preset_var.get())
            safe_cmd = cmd[:-1] + ["<RTMP_URL_HIDDEN>"]
            self._log_line("Starting: " + " ".join(safe_cmd))
            try:
                self.proc = subprocess.Popen(
                    cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                    text=True, encoding="utf-8", errors="replace",
                    creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0,
                )
            except Exception as e:
                self._log_line(f"ffmpeg start fail: {e}")
                self._stopped_ui()
                return
            threading.Thread(target=self._read_output, daemon=True).start()

        def _read_output(self):
            try:
                for line in self.proc.stdout:
                    self.after(0, self._log_line, line)
            except Exception:
                pass
            code = self.proc.wait() if self.proc else None
            self.after(0, self._on_ffmpeg_exit, code)

        def _on_ffmpeg_exit(self, code):
            if not self.streaming:
                return
            self._log_line(f"ffmpeg bondho hoye geche (code {code}).")
            if self.restart_var.get():
                self.restart_count += 1
                self._log_line(f"Auto-restart #{self.restart_count} — 5 second por abar start hobe...")
                self.after(5000, lambda: self._launch_ffmpeg() if self.streaming else None)
            else:
                self._stopped_ui()

        def _stop_manual(self):
            self.streaming = False
            if self.proc and self.proc.poll() is None:
                try:
                    self.proc.terminate()
                except Exception:
                    pass
            self._stopped_ui()
            self._log_line("Stream bondho kora hoyeche.")

        def _stopped_ui(self):
            self.streaming = False
            self.start_btn.config(state="normal")
            self.stop_btn.config(state="disabled")
            self.status_var.set("Status: Stopped")

        def _tick(self):
            if self.streaming and self.start_time:
                s = int(time.time() - self.start_time)
                self.time_var.set(f"Elapsed: {s//3600:02d}:{(s%3600)//60:02d}:{s%60:02d}")
            self.after(1000, self._tick)

        def _on_close(self):
            self._save_config()
            if self.proc and self.proc.poll() is None:
                try:
                    self.proc.terminate()
                except Exception:
                    pass
            self.destroy()

    app = App()
    app._apply_config()
    app.mainloop()


if __name__ == "__main__":
    if "--selftest" in sys.argv:
        sys.exit(run_selftest())
    main_gui()
