#!/usr/bin/env python3
"""IndianMC Launcher v1.0.3 — ready version. Legal Minecraft launcher (Tkinter).
TLauncher-style layout: sidebar, hero banner, big PLAY, progress bar.
Java + game auto-download. Microsoft account owning Minecraft required."""
import queue, threading, time, webbrowser, tkinter as tk
from tkinter import ttk, messagebox
import indianmc_core as core

BG, SIDE, CARD, FG, MUTED = "#0b1220", "#0f1a2e", "#1e293b", "#f1f5f9", "#94a3b8"
ORANGE, GREEN, SAFFRON = "#f97316", "#16a34a", "#ff9933"
VERSION = "1.0.3"

class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title(f"IndianMC Launcher v{VERSION}"); self.geometry("1024x640"); self.minsize(900, 560)
        self.configure(bg=BG)
        self.settings = core.Settings.load(); self._q = queue.Queue(); self.after(100, self._poll_q)
        style = ttk.Style(self); style.theme_use("clam")
        for s in ("TFrame", "TLabel"): style.configure(s, background=BG, foreground=FG)
        style.configure("TButton", background=CARD, foreground=FG, padding=9, borderwidth=0)
        style.configure("Play.TButton", background=GREEN, foreground="white",
                        font=("TkDefaultFont", 18, "bold"), padding=16)
        style.configure("Accent.TButton", background=ORANGE, foreground="white",
                        font=("TkDefaultFont", 12, "bold"), padding=11)
        style.configure("Horizontal.TProgressbar", background=ORANGE, troughcolor=CARD, borderwidth=0)
        style.configure("TCheckbutton", background=BG, foreground=FG)
        style.map("TCheckbutton", background=[("active", BG)], foreground=[("active", FG)])
        style.configure("TCombobox", fieldbackground=CARD, background=CARD, foreground=FG)

        bottom = tk.Frame(self, bg=SIDE); bottom.pack(side="bottom", fill="x")
        self.progress = ttk.Progressbar(bottom, mode="indeterminate", length=240)
        self.progress.pack(side="right", padx=14, pady=10)
        self.status = tk.Label(bottom, bg=SIDE, fg=MUTED, anchor="w", padx=14)
        self.status.pack(side="left", fill="x", expand=True, pady=10)

        side = tk.Frame(self, bg=SIDE, width=210); side.pack(side="left", fill="y"); side.pack_propagate(False)
        tk.Label(side, text="🇮🇳 IndianMC", bg=SIDE, fg=FG, font=("TkDefaultFont", 20, "bold")).pack(pady=(22, 0))
        tk.Label(side, text="LAUNCHER", bg=SIDE, fg=SAFFRON, font=("TkDefaultFont", 11, "bold")).pack()
        tk.Frame(side, bg=SAFFRON, height=3).pack(fill="x", padx=24, pady=10)
        tk.Frame(side, bg="#ffffff", height=3).pack(fill="x", padx=24)
        tk.Frame(side, bg=GREEN, height=3).pack(fill="x", padx=24, pady=(0, 14))
        self.nav = {}
        for key, label in [("play", "▶  Khelo / Play"), ("profiles", "👤  Profiles"),
                           ("settings", "⚙  Settings"), ("news", "📰  News / Vote")]:
            # tk.Label, not tk.Button: macOS Tk native buttons ignore bg/fg
            # and render as white boxes with invisible white text.
            b = tk.Label(side, text=label, bg=SIDE, fg=FG, anchor="w",
                         font=("TkDefaultFont", 13), padx=22, pady=11, cursor="hand2")
            b.pack(fill="x")
            b.bind("<Button-1>", lambda _e, k=key: self.show(k))
            b.bind("<Enter>", lambda _e, k=key: self.nav[k].config(bg=CARD))
            b.bind("<Leave>", lambda _e, k=key: self.nav[k].config(
                bg=CARD if getattr(self, "_current", "play") == k else SIDE))
            self.nav[key] = b
        self.account = tk.Label(side, bg=SIDE, fg=MUTED, wraplength=180, justify="left")
        self.account.pack(side="bottom", padx=18, pady=(0, 6), anchor="w")
        self.signin_btn = ttk.Button(side, text="Microsoft Sign In", style="Accent.TButton",
                                     command=self.sign_in)
        self.signin_btn.pack(side="bottom", fill="x", padx=16, pady=(0, 18))
        self._signin_cancel = None; self._signin_dlg = None

        main = tk.Frame(self, bg=BG); main.pack(side="left", fill="both", expand=True)
        self.pages = {}
        for key in ("play", "profiles", "settings", "news"):
            self.pages[key] = tk.Frame(main, bg=BG)
        self.play_page(self.pages["play"]); self.profiles_page(self.pages["profiles"])
        self.settings_page(self.pages["settings"]); self.news_page(self.pages["news"])

        self.show("play"); self.refresh_account(); self.load_versions_async()
        self.log("Ready — Sign in karo, phir KHELO dabao. Java + game auto download hoga.")

    # ---------- plumbing ----------
    def show(self, key):
        self._current = key
        for k, f in self.pages.items():
            if k == key:
                f.pack(fill="both", expand=True)
            else:
                f.pack_forget()
        for k, b in self.nav.items():
            b.config(bg=CARD if k == key else SIDE, fg=FG)
    def log(self, msg): self._q.put(("status", str(msg)))
    def busy(self, on=True): self._q.put(("busy", on))
    def ui(self, fn): self._q.put(("call", fn))
    def _poll_q(self):
        # One bad UI callback must NEVER kill the queue (v1.0.2 bug: an
        # exception here stopped rescheduling, so sign-in looked dead).
        try:
            while True:
                kind, payload = self._q.get_nowait()
                try:
                    if kind == "status": self.status.config(text=payload)
                    elif kind == "busy":
                        self.progress.start(12) if payload else self.progress.stop()
                    elif kind == "versions":
                        ids, cur, latest = payload
                        self.version.config(values=ids); self.version.set(cur if cur in ids else latest)
                    elif kind == "call": payload()
                except Exception as e:
                    try: self.status.config(text=f"UI error: {e}")
                    except Exception: pass
        except queue.Empty: pass
        finally:
            self.after(100, self._poll_q)
    def refresh_account(self):
        s = self.settings
        if s.account_name:
            self.account.config(text=f"● Signed in: {s.account_name}", fg="#4ade80")
            self.signin_btn.config(text=f"✓ {s.account_name} — Dobara Sign In")
        else:
            self.account.config(text="○ Sign in nahi hai\nMicrosoft account chahiye", fg=MUTED)
            self.signin_btn.config(text="Microsoft Sign In")

    # ---------- pages ----------
    def play_page(self, f):
        hero = tk.Canvas(f, height=250, bg="#14532d", highlightthickness=0); hero.pack(fill="x")
        hero.create_rectangle(0, 0, 1200, 84, fill=SAFFRON, outline="")
        hero.create_rectangle(0, 84, 1200, 167, fill="#f8fafc", outline="")
        hero.create_rectangle(0, 167, 1200, 250, fill="#138808", outline="")
        hero.create_text(36, 62, anchor="w", text="INDIAPUR", fill="#0b1220",
                         font=("TkDefaultFont", 44, "bold"))
        hero.create_text(38, 118, anchor="w", text="Season 4 LIVE  •  indiapur.xyz  •  India ka SMP",
                         fill="#0b1220", font=("TkDefaultFont", 17, "bold"))
        hero.create_text(38, 205, anchor="w", text="Java + Minecraft auto download  •  Low-RAM friendly  •  Official account",
                         fill="white", font=("TkDefaultFont", 13))
        row = tk.Frame(f, bg=BG); row.pack(pady=(26, 6))
        tk.Label(row, text="Version:", bg=BG, fg=FG, font=("TkDefaultFont", 12)).pack(side="left")
        self.version = ttk.Combobox(row, width=24, state="readonly", values=["latest-release"])
        self.version.set("latest-release"); self.version.pack(side="left", padx=10)
        self.snapshots = tk.BooleanVar(value=False)
        ttk.Checkbutton(row, text="Snapshots", variable=self.snapshots,
                        command=self.load_versions_async).pack(side="left")
        ttk.Button(f, text="▶   KHELO — JOIN INDIAPUR", style="Play.TButton",
                   command=self.play).pack(pady=16, ipadx=70)
        tk.Label(f, text="Pehli baar game + Java download hoga (one time). Phir seedha game khulega.\n"
                         "Offline/cracked mode nahi hai — Minecraft: Java Edition kharida hona chahiye.",
                 bg=BG, fg=MUTED, justify="center").pack(pady=8)
        cards = tk.Frame(f, bg=BG); cards.pack(pady=14)
        for label, url in [("🌐 indiapur.xyz", "https://indiapur.xyz"), ("💬 Discord", core.DISCORD_URL),
                           ("🧩 MCplugins", "https://www.mcplugins.xyz")]:
            ttk.Button(cards, text=label, command=lambda u=url: webbrowser.open(u)).pack(side="left", padx=6, ipadx=14)

    def profiles_page(self, f):
        tk.Label(f, text="Profiles", bg=BG, fg=FG, font=("TkDefaultFont", 20, "bold")).pack(anchor="w", padx=24, pady=20)
        self.profile_list = tk.Listbox(f, bg=CARD, fg=FG, height=9, font=("TkDefaultFont", 12))
        self.profile_list.pack(fill="x", padx=24); self.refresh_profiles()
        row = tk.Frame(f, bg=BG); row.pack(pady=14)
        for label, cmd in [("Use selected", self.use_profile), ("Add profile", self.add_profile),
                           ("Delete", self.del_profile)]:
            ttk.Button(row, text=label, command=cmd).pack(side="left", padx=5)
    def refresh_profiles(self):
        self.profile_list.delete(0, "end")
        for i, p in enumerate(self.settings.profiles):
            self.profile_list.insert("end", f"{'★ ' if i == self.settings.active_profile else ''}{p['name']} — {p['version']} — {p['ram_mb']} MB — {p.get('server','')}")
    def use_profile(self):
        sel = self.profile_list.curselection()
        if sel: self.settings.active_profile = sel[0]; self.settings.save(); self.refresh_profiles(); self.sync_settings()
    def add_profile(self):
        self.settings.profiles.append(core.asdict(core.Profile(name=f"Profile {len(self.settings.profiles)+1}")))
        self.settings.save(); self.refresh_profiles()
    def del_profile(self):
        sel = self.profile_list.curselection()
        if sel and len(self.settings.profiles) > 1:
            del self.settings.profiles[sel[0]]; self.settings.active_profile = 0
            self.settings.save(); self.refresh_profiles()

    def settings_page(self, f):
        tk.Label(f, text="Settings", bg=BG, fg=FG, font=("TkDefaultFont", 20, "bold")).grid(row=0, column=0, sticky="w", padx=24, pady=18)
        self.vars = {}
        fields = [("profile_name", "Profile name"), ("ram_mb", "RAM (MB)"),
                  ("java_path", "Java path (blank = AUTO download)"), ("jvm_args", "Extra JVM args"),
                  ("server", "Server (blank = menu)"), ("ms_client_id", "Microsoft client ID (built-in)")]
        for i, (key, label) in enumerate(fields, 1):
            tk.Label(f, text=label, bg=BG, fg=FG).grid(row=i, column=0, sticky="e", padx=16, pady=7)
            v = tk.StringVar(); self.vars[key] = v
            tk.Entry(f, textvariable=v, width=56, bg=CARD, fg=FG, insertbackground=FG).grid(row=i, column=1, sticky="w")
        self.ram = tk.Scale(f, from_=1024, to=16384, resolution=512, orient="horizontal", bg=BG, fg=FG,
                            label="RAM slider", length=360,
                            command=lambda x: self.vars["ram_mb"].set(str(int(float(x)))))
        self.ram.grid(row=len(fields)+1, column=1, sticky="w")
        presets = tk.Frame(f, bg=BG); presets.grid(row=len(fields)+2, column=1, sticky="w", pady=6)
        for mb, label in [(2048, "2GB Low RAM"), (3072, "3GB"), (4096, "4GB"), (6144, "6GB+")]:
            ttk.Button(presets, text=label, command=lambda m=mb: (self.vars["ram_mb"].set(str(m)), self.ram.set(m))).pack(side="left", padx=3)
        ttk.Button(f, text="Save settings", style="Accent.TButton", command=self.save_settings).grid(
            row=len(fields)+3, column=1, pady=14, sticky="w")
        self.sync_settings()
    def sync_settings(self):
        p = self.settings.profile()
        for k, v in {"profile_name": p.name, "ram_mb": p.ram_mb, "java_path": p.java_path,
                     "jvm_args": p.jvm_args, "server": p.server,
                     "ms_client_id": self.settings.ms_client_id}.items():
            self.vars[k].set(str(v))
        self.ram.set(p.ram_mb)
    def save_settings(self):
        p, v = self.settings.profile(), self.vars
        p.name = v["profile_name"].get() or p.name
        try: p.ram_mb = max(512, int(v["ram_mb"].get()))
        except ValueError: messagebox.showerror("IndianMC Launcher", "RAM number hona chahiye"); return
        p.java_path, p.jvm_args, p.server = v["java_path"].get(), v["jvm_args"].get(), v["server"].get()
        if self.version.get(): p.version = self.version.get()
        self.settings.ms_client_id = v["ms_client_id"].get().strip() or core.DEFAULT_MS_CLIENT_ID
        self.settings.set_profile(p); self.settings.save(); self.refresh_profiles(); self.log("Settings saved ✓")

    def news_page(self, f):
        tk.Label(f, text="Indiapur Season 4 LIVE hai!", bg=BG, fg=FG,
                 font=("TkDefaultFont", 20, "bold")).pack(pady=(26, 6))
        tk.Label(f, text="Roz vote karo — har vote par game me $250, 5 vote = fly + crate key",
                 bg=BG, fg=MUTED).pack(pady=4)
        for i, url in enumerate(core.VOTE_LINKS, 1):
            ttk.Button(f, text=f"🗳  Vote {i}", command=lambda u=url: webbrowser.open(u)).pack(pady=4, ipadx=50)
        ttk.Button(f, text="💬  Discord join karo", style="Accent.TButton",
                   command=lambda: webbrowser.open(core.DISCORD_URL)).pack(pady=16, ipadx=30)

    # ---------- actions ----------
    def load_versions_async(self):
        want_snap, cur = self.snapshots.get(), self.settings.profile().version
        def work():
            try:
                m = core.fetch_manifest()
                ids = [v["id"] for v in core.list_versions(m, ("release", "snapshot") if want_snap else ("release",))]
                self._q.put(("versions", (ids, cur, m["latest"]["release"])))
                self.log(f"{len(ids)} versions ready ✓")
            except Exception as e:
                self.log("Versions load nahi hue — internet check karo, phir app restart karo.")
        threading.Thread(target=work, daemon=True).start()

    # ---------- Microsoft sign-in (device code) ----------
    def _signin_dialog(self, code, uri):
        """Persistent non-modal dialog. Microsoft does NOT prefill the code,
        so the code stays visible here, is copied to the clipboard, and the
        waiting status updates live — sign-in can never look 'dead'."""
        self._close_signin_dialog()
        dlg = tk.Toplevel(self); dlg.title("Microsoft Sign In — IndianMC")
        dlg.configure(bg=BG); dlg.geometry("520x430"); dlg.resizable(False, False)
        dlg.transient(self); dlg.lift(); dlg.focus_force()
        tk.Label(dlg, text="Browser me ye code daalo, phir sign in karo",
                 bg=BG, fg=FG, font=("TkDefaultFont", 15, "bold"), wraplength=470).pack(pady=(20, 4))
        tk.Label(dlg, text="Sirf Microsoft me sign in karne se kuch nahi hoga —\n"
                           "pehle ye code daalna zaroori hai. Code copy ho gaya hai, paste kar do.",
                 bg=BG, fg=MUTED, justify="center").pack(pady=4)
        code_var = tk.StringVar(value=code)
        entry = tk.Entry(dlg, textvariable=code_var, state="readonly", justify="center",
                         font=("TkDefaultFont", 30, "bold"), bg=CARD, fg="#fbbf24",
                         readonlybackground=CARD, width=14)
        entry.pack(pady=14, ipady=10)
        row = tk.Frame(dlg, bg=BG); row.pack(pady=4)
        ttk.Button(row, text="📋 Code Copy Karo",
                   command=lambda c=code: self._copy_code(c)).pack(side="left", padx=5, ipadx=12)
        ttk.Button(row, text="🌐 Browser Kholo", style="Accent.TButton",
                   command=lambda u=uri: webbrowser.open(u)).pack(side="left", padx=5, ipadx=12)
        status = tk.Label(dlg, text="⏳ Waiting for Microsoft… code daal kar sign in karo",
                          bg=BG, fg="#fbbf24", wraplength=470, justify="center",
                          font=("TkDefaultFont", 12, "bold"))
        status.pack(pady=(16, 4), padx=20)
        cancel = ttk.Button(dlg, text="Cancel Sign-In", command=self._cancel_signin)
        cancel.pack(pady=10, ipadx=20)
        dlg.protocol("WM_DELETE_WINDOW", self._cancel_signin)
        self._signin_dlg = {"win": dlg, "status": status, "cancel": cancel}
        self._copy_code(code)
        webbrowser.open(uri)
    def _copy_code(self, code):
        try:
            self.clipboard_clear(); self.clipboard_append(code); self.update_idletasks()
            self.log(f"Code {code} copy ho gaya — browser me paste karo, phir sign in karo")
        except Exception:
            self.log(f"Code {code} — browser me ye code daalo, phir sign in karo")
    def _signin_status(self, text, color="#fbbf24"):
        self.log(text)
        dlg = self._signin_dlg
        if dlg:
            try: dlg["status"].config(text=text, fg=color)
            except Exception: pass
    def _close_signin_dialog(self):
        dlg, self._signin_dlg = self._signin_dlg, None
        if dlg:
            try: dlg["win"].destroy()
            except Exception: pass
    def _cancel_signin(self):
        if self._signin_cancel is not None:
            self._signin_cancel.set()
            self._signin_status("Sign-in cancel ho raha hai…", MUTED)
        else:
            self._close_signin_dialog()
    def _finish_signin(self, ok, text):
        self._signin_cancel = None
        self.signin_btn.config(state="normal"); self.busy(False); self.refresh_account()
        self.lift(); self.focus_force()
        try: self.attributes("-topmost", True); self.after(1200, lambda: self.attributes("-topmost", False))
        except Exception: pass
        if ok:
            self._signin_status(text, "#4ade80")
            dlg = self._signin_dlg
            if dlg:
                dlg["cancel"].config(text="✓ Band Karo — KHELO Dabao",
                                     command=self._close_signin_dialog)
                dlg["win"].protocol("WM_DELETE_WINDOW", self._close_signin_dialog)
                dlg["win"].lift(); dlg["win"].focus_force()
        else:
            self._signin_status(text, "#f87171")
            dlg = self._signin_dlg
            if dlg:
                dlg["cancel"].config(text="Band Karo", command=self._close_signin_dialog)
                dlg["win"].protocol("WM_DELETE_WINDOW", self._close_signin_dialog)
                dlg["win"].lift(); dlg["win"].focus_force()
            else:
                messagebox.showerror("Sign-in failed", text)

    def sign_in(self):
        if self._signin_cancel is not None:
            self.log("Sign-in pehle se chal raha hai — browser me code daalo")
            if self._signin_dlg: self._signin_dlg["win"].lift()
            return
        self.save_settings(); self.busy(True)
        self.signin_btn.config(state="disabled", text="⏳ Sign-in chal raha hai…")
        cancel = threading.Event(); self._signin_cancel = cancel
        client_id = self.settings.ms_client_id
        self.log("Microsoft sign-in code ban raha hai…")
        def on_wait(remaining, note):
            mm, ss = divmod(max(0, remaining), 60)
            msg = f"⏳ Waiting for Microsoft… browser me code daal kar sign in karo ({mm}:{ss:02d} bacha)"
            if note and not note.startswith("network"):
                msg += f" [{note}]"
            elif note:
                msg = f"⏳ Network retry ho raha hai… sign-in chal raha hai ({mm}:{ss:02d} bacha)"
            self.ui(lambda m=msg: self._signin_status(m))
        def work():
            try:
                auth = core.MicrosoftAuth(client_id)
                d = auth.start_device_code()
                code, uri = d["user_code"], d["verification_uri"]
                self.ui(lambda c=code, u=uri: self._signin_dialog(c, u))
                tok = auth.poll_token(d["device_code"], int(d.get("interval", 5)),
                                      int(d.get("expires_in", 900)),
                                      on_wait=on_wait, cancel_event=cancel)
                self.ui(lambda: self._signin_status("✓ Microsoft sign-in ho gaya — Minecraft account check ho raha hai…", "#4ade80"))
                prof = auth.minecraft_profile(tok["access_token"])
                self.settings.account_name = prof["name"]
                self.settings.account_uuid = prof["uuid"]
                self.settings.mc_access_token = prof["access_token"]
                if tok.get("refresh_token"):
                    self.settings.ms_refresh_token = tok["refresh_token"]
                self.settings.mc_token_expires_at = time.time() + max(300, prof.get("expires_in", 86400) - 120)
                self.settings.save()
                msg = f"✓ Signed in: {prof['name']} — ab KHELO dabao 🎮"
                self.ui(lambda m=msg: self._finish_signin(True, m))
            except Exception as e:
                err = str(e)  # capture NOW: `e` is deleted when except block ends
                self.ui(lambda m=err: self._finish_signin(False, f"✗ Sign-in failed: {m}"))
        threading.Thread(target=work, daemon=True).start()

    def _ensure_fresh_token(self):
        """Refresh the Minecraft token from the saved Microsoft refresh
        token when expired, so sign-in persists across days."""
        s = self.settings
        if s.mc_access_token and s.mc_token_expires_at > time.time() + 60:
            return
        if not s.ms_refresh_token:
            if s.mc_access_token: return  # legacy token, unknown expiry — try it
            raise core.AuthError("Pehle Microsoft Sign In karo.")
        auth = core.MicrosoftAuth(s.ms_client_id)
        tok = auth.refresh(s.ms_refresh_token)
        prof = auth.minecraft_profile(tok["access_token"])
        s.account_name, s.account_uuid = prof["name"], prof["uuid"]
        s.mc_access_token = prof["access_token"]
        if tok.get("refresh_token"): s.ms_refresh_token = tok["refresh_token"]
        s.mc_token_expires_at = time.time() + max(300, prof.get("expires_in", 86400) - 120)
        s.save(); self.ui(self.refresh_account)

    def play(self):
        self.save_settings()
        if not self.settings.mc_access_token and not self.settings.ms_refresh_token:
            messagebox.showwarning("IndianMC Launcher",
                "Pehle Microsoft Sign In karo (left side button).\nMinecraft kharida hona chahiye — cracked mode nahi hai.")
            return
        prof = self.settings.profile(); self.busy(True)
        def work():
            try:
                self._ensure_fresh_token()
                core.launch(prof, self.settings, log=self.log)
                self.log("Minecraft khul gaya — " + (prof.server or "menu") + " join ho raha hai 🎮")
            except Exception as e:
                err = str(e)
                self.ui(lambda m=err: messagebox.showerror("Launch failed", m)); self.log(err)
            finally: self.busy(False)
        threading.Thread(target=work, daemon=True).start()

if __name__ == "__main__":
    App().mainloop()
