# IndianMC Launcher v1.0.3 — READY version

**Players: sirf download karo, double-click karo, Sign In, KHELO.**
Java nahi hai? Launcher khud Java download karega. Python nahi chahiye (.exe/.app me built-in).
Game files official Mojang servers se auto download hoti hain (one time).

## Get the ready app (Windows / Mac)
GitHub Actions auto-builds both: repo → **Actions → Build IndianMC Launcher → Run workflow**
→ download artifact `IndianMC-Launcher-Windows` (.exe) or `IndianMC-Launcher-Mac-*` (.app zip).
Tag `v1.0.3` push karne par Release me dono files attach ho jati hain.
Unsigned hai: Windows SmartScreen → More info → Run anyway. Mac: right-click → Open (ya Privacy & Security → Open Anyway). Intel Mac = `Mac-Intel.zip`, M1/M2/M3/M4 = `Mac-AppleSilicon.zip`.

**India ka apna legal Minecraft launcher** — Indian SMP focus, Hindi-friendly UI,
low-RAM default (2GB, for typical Indian PCs/laptops), one-click Indiapur.

Legal Minecraft: Java Edition launcher by Akash IDP (IndianMC). **Microsoft account that
owns Minecraft required — there is no offline/cracked/any-username mode.**
Not affiliated with Mojang/Microsoft. Minecraft is a trademark of Mojang AB.

## Features
- Microsoft sign-in via OAuth **device code** (password never typed in the app):
  Microsoft → Xbox Live → XSTS → Minecraft profile, ownership verified.
- Version list live from Mojang `piston-meta` (releases + optional snapshots).
- Downloads official client jar, libraries, natives and assets from Mojang
  servers, SHA-1 verified, cached under the app data folder.
- Profiles (version, RAM slider, Java path, JVM args, server), settings saved locally.
- **One-click Indiapur**: Play joins `indiapur.xyz` (`--server` argument).
- News tab: indiapur.xyz, Discord, MCplugins, 5 daily vote links.
- Python 3 + Tkinter, **standard library only** — no pip installs.

## Run
```bash
python3 indianmc_launcher.py      # Windows: py indianmc_launcher.py  (or run.bat)
```
Needs Python 3.10+ with Tkinter and Java 21+ for modern Minecraft versions.

## Microsoft sign-in
Built in — no Azure setup needed for users. The IndianMC Launcher Azure
public-client Application (client) ID is embedded in `indianmc_core.py`
(`DEFAULT_MS_CLIENT_ID = "666febe3-0a19-4f1e-8eda-940bc954ff1b"`; a public client ID is not a secret)
and pre-filled in Settings, where it can be overridden if ever needed.
Click **Microsoft Sign In**. A dialog shows a code (auto-copied to clipboard)
and the browser opens Microsoft's device-login page. **Paste/type the code
first, then sign in** with the Microsoft account that owns Minecraft: Java
Edition — signing into Microsoft without entering the code does nothing
(Microsoft does not prefill it). The dialog shows live waiting status with a
countdown, then your Minecraft username on success, or the exact error.
Sign-in is saved locally (refresh token) so it survives token expiry.
For wide public distribution, Minecraft API access approval may still be
required by Mojang (third-party launcher approval via https://help.minecraft.net);
until approved, Minecraft profile access may be limited by Mojang's gate.

## How launching works
Play → install selected version (first time downloads ~hundreds of MB) →
`java -Xmx<RAM> -cp <libraries:client> <mainClass> --username … --uuid …
--accessToken … --server indiapur.xyz`. The access token is stored only in
the local settings file (chmod 600) and never logged.

## Tests
```bash
python3 -m unittest discover -s tests -v
```

## Roadmap
Modrinth mod/modpack profiles, Microsoft token refresh, skin preview,
auto-update, packaged installers (PyInstaller) for Windows/macOS/Linux.

## Windows .exe
On Windows: install Python 3.10+ (python.org, tick Add to PATH), unzip, double-click
`build-windows.bat` -> `dist\IndianMC-Launcher.exe`. Players need no Python.
Optional: `install-windows.bat` installs to %LOCALAPPDATA%\IndianMCLauncher + shortcuts.
Unsigned exe: SmartScreen may warn -> More info -> Run anyway. Code-sign before wide release.

## macOS .app
On Mac: install Python 3.10+ (python.org), unzip, in Terminal:
`cd indianmc-launcher && ./build-mac.sh` -> `dist/IndianMC Launcher.app`
Drag to Applications. First open: right-click > Open (unsigned). Notarization needed for wide release.
Note: PyInstaller cannot cross-build — .exe must be built on Windows, .app on Mac.
