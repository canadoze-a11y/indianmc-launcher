"""IndianMC Launcher core — India ka apna legal Minecraft launcher — legal Minecraft launcher logic (stdlib only).

Requires a genuine Microsoft account that owns Minecraft: Java Edition.
There is deliberately NO offline / cracked / any-username mode.
"""
from __future__ import annotations
import hashlib, json, os, platform, re, shutil, ssl, subprocess, sys, tarfile, time, urllib.error, urllib.request, urllib.parse, zipfile
from dataclasses import dataclass, field, asdict
from pathlib import Path

MANIFEST_URL = "https://piston-meta.mojang.com/mc/game/version_manifest_v2.json"
ASSETS_BASE = "https://resources.download.minecraft.net"
INDIAPUR_HOST = "indiapur.xyz"
VOTE_LINKS = [
    "https://minecraft-server-list.com/server/526086/vote/",
    "https://minecraftservers.org/vote/697717",
    "https://minecraft-mp.com/server/368465/vote/",
    "https://minecraftservers-list.com/server/indiapur-season-4",
    "https://minelist.net/vote/5517",
]
DISCORD_URL = "https://discord.gg/hNt383h8tf"
# IndianMC Launcher Azure public-client app ID (not a secret; embedded so users need no Azure setup)
DEFAULT_MS_CLIENT_ID = "666febe3-0a19-4f1e-8eda-940bc954ff1b"

def app_dir() -> Path:
    if sys.platform == "win32":
        base = Path(os.environ.get("APPDATA", Path.home()))
    elif sys.platform == "darwin":
        base = Path.home() / "Library" / "Application Support"
    else:
        base = Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local" / "share"))
    d = base / "IndianMCLauncher"; d.mkdir(parents=True, exist_ok=True); return d

_SSL_CTX = None
def ssl_context() -> ssl.SSLContext:
    """Verified TLS context using certifi's CA bundle.

    PyInstaller builds on macOS ship without a usable system CA store for
    the bundled Python, so plain urlopen() fails with
    CERTIFICATE_VERIFY_FAILED. certifi (bundled via the .spec) fixes that
    on Mac/Windows/Linux alike. Verification stays ON — never unverified.
    """
    global _SSL_CTX
    if _SSL_CTX is None:
        cafile = None
        try:
            import certifi
            cafile = certifi.where()
        except Exception:
            cafile = None
        if cafile and os.path.exists(cafile):
            os.environ.setdefault("SSL_CERT_FILE", cafile)
            _SSL_CTX = ssl.create_default_context(cafile=cafile)
        else:
            _SSL_CTX = ssl.create_default_context()
    return _SSL_CTX

class HttpJsonError(RuntimeError):
    """HTTP error with the server's JSON payload kept (never silent)."""
    def __init__(self, status, payload, url=""):
        self.status, self.payload = status, payload if isinstance(payload, dict) else {}
        detail = (self.payload.get("error_description") or self.payload.get("error")
                  or self.payload.get("Message") or self.payload.get("message") or "")
        super().__init__(f"HTTP {status}" + (f": {detail}" if detail else "") + (f" ({url})" if url else ""))

class AuthError(RuntimeError):
    pass

def http_json(url, data=None, headers=None, method=None):
    body = None
    h = {"User-Agent": "IndianMCLauncher/1.0.3", "Accept": "application/json"}
    if headers: h.update(headers)
    if data is not None:
        if isinstance(data, dict) and h.get("Content-Type", "").startswith("application/x-www-form-urlencoded"):
            body = urllib.parse.urlencode(data).encode()
        elif isinstance(data, (dict, list)):
            body = json.dumps(data).encode(); h.setdefault("Content-Type", "application/json")
        else:
            body = data
    req = urllib.request.Request(url, data=body, headers=h, method=method or ("POST" if body else "GET"))
    try:
        with urllib.request.urlopen(req, timeout=60, context=ssl_context()) as r:
            raw = r.read()
            return json.loads(raw) if raw else {}
    except urllib.error.HTTPError as e:
        # Body may be empty / non-JSON — parsing must never mask the real error.
        try:
            payload = json.loads(e.read() or b"{}")
        except Exception:
            payload = {}
        raise HttpJsonError(e.code, payload, url) from None

def download(url, dest: Path, sha1: str | None = None, progress=None):
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.exists() and sha1 and hashlib.sha1(dest.read_bytes()).hexdigest() == sha1:
        return dest
    tmp = dest.with_suffix(dest.suffix + ".part")
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "IndianMCLauncher/1.0.3"}), timeout=120, context=ssl_context()) as r, open(tmp, "wb") as f:
        total = int(r.headers.get("Content-Length") or 0); done = 0
        while chunk := r.read(1 << 16):
            f.write(chunk); done += len(chunk)
            if progress and total: progress(done / total)
    if sha1 and hashlib.sha1(tmp.read_bytes()).hexdigest() != sha1:
        tmp.unlink(missing_ok=True); raise ValueError(f"SHA1 mismatch for {url}")
    tmp.replace(dest); return dest

# ---------- Profiles / settings ----------
@dataclass
class Profile:
    name: str = "Indiapur"
    version: str = "latest-release"
    ram_mb: int = 2048  # low-RAM default for typical Indian PCs/laptops
    java_path: str = ""
    jvm_args: str = ""
    server: str = INDIAPUR_HOST
    width: int = 1280
    height: int = 720

@dataclass
class Settings:
    profiles: list = field(default_factory=lambda: [asdict(Profile())])
    active_profile: int = 0
    ms_client_id: str = DEFAULT_MS_CLIENT_ID  # embedded IndianMC Azure public-client id; overridable in Settings
    account_name: str = ""
    account_uuid: str = ""
    # tokens kept only in local settings file (chmod 600); never logged/shared
    mc_access_token: str = ""
    ms_refresh_token: str = ""   # lets sign-in survive Minecraft token expiry
    mc_token_expires_at: float = 0.0

    @classmethod
    def load(cls, path: Path | None = None):
        p = path or app_dir() / "settings.json"
        if p.exists():
            try:
                d = json.loads(p.read_text()); obj = cls(**{k: v for k, v in d.items() if k in cls.__dataclass_fields__}); obj.ms_client_id = obj.ms_client_id.strip() or DEFAULT_MS_CLIENT_ID; return obj
            except Exception:
                pass
        return cls()
    def save(self, path: Path | None = None):
        p = path or app_dir() / "settings.json"; p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(asdict(self), indent=2))
        try: os.chmod(p, 0o600)
        except OSError: pass
    def profile(self) -> Profile:
        i = min(self.active_profile, len(self.profiles) - 1)
        return Profile(**self.profiles[i])
    def set_profile(self, prof: Profile):
        self.profiles[min(self.active_profile, len(self.profiles)-1)] = asdict(prof)

# ---------- Microsoft -> Xbox -> Minecraft auth (device code) ----------
_XSTS_ERRORS = {
    2148916233: "Is Microsoft account par Xbox profile nahi hai — pehle xbox.com par sign in karke Xbox profile banao, phir dobara try karo.",
    2148916234: "Xbox terms accept nahi hue — xbox.com par sign in karke terms accept karo, phir dobara try karo.",
    2148916235: "Xbox Live is country/region me available nahi hai.",
    2148916236: "Xbox account ko adult verification chahiye — xbox.com par verify karo.",
    2148916237: "Xbox account ko adult verification chahiye — xbox.com par verify karo.",
    2148916238: "Ye child account hai — parent/guardian ko family me add karke permission deni hogi, ya adult account use karo.",
}

class MicrosoftAuth:
    """OAuth 2.0 device-code flow using the embedded IndianMC public-client
    Azure app id by default. No password is ever typed into this launcher.

    IMPORTANT (v1.0.3 fix): Microsoft does NOT prefill the user code in the
    browser (verification_uri_complete is unsupported). The user MUST type /
    paste the user_code on the Microsoft page first, then sign in. Signing
    into Microsoft alone does nothing — polling stays authorization_pending.
    The UI therefore keeps the code visible + copied to clipboard and shows
    live waiting status until success / error / cancel / expiry.
    """
    TOKEN_URL = "https://login.microsoftonline.com/consumers/oauth2/v2.0/token"
    SCOPE = "XboxLive.signin offline_access"
    def __init__(self, client_id: str = DEFAULT_MS_CLIENT_ID):
        if not client_id.strip():
            raise ValueError("Microsoft sign-in client ID is missing.")
        self.client_id = client_id.strip()
    def start_device_code(self) -> dict:
        d = http_json("https://login.microsoftonline.com/consumers/oauth2/v2.0/devicecode",
            data={"client_id": self.client_id, "scope": self.SCOPE},
            headers={"Content-Type": "application/x-www-form-urlencoded"})
        if not d.get("device_code") or not d.get("user_code"):
            raise AuthError("Microsoft ne sign-in code nahi diya — internet check karke dobara try karo.")
        d.setdefault("verification_uri", "https://microsoft.com/devicelogin")
        d.setdefault("interval", 5); d.setdefault("expires_in", 900)
        return d
    def poll_token(self, device_code: str, interval: int = 5, timeout: int = 900,
                   on_wait=None, cancel_event=None, _sleep=time.sleep, _now=time.time) -> dict:
        """Poll until the user enters the code + signs in in the browser.

        on_wait(remaining_seconds, note) is called on every pending poll so
        the UI can prove it is alive instead of looking dead. Transient
        network errors are retried until expiry, never silently fatal.
        """
        interval = max(1, int(interval or 5)); end = _now() + max(1, int(timeout or 900))
        while True:
            if cancel_event is not None and cancel_event.is_set():
                raise AuthError("Sign-in cancel kar diya.")
            remaining = end - _now()
            if remaining <= 0:
                raise AuthError("Sign-in code expire ho gaya (15 minute). Dobara Microsoft Sign In dabao aur naya code browser me daalo.")
            _sleep(min(interval, remaining))
            if cancel_event is not None and cancel_event.is_set():
                raise AuthError("Sign-in cancel kar diya.")
            try:
                tok = http_json(self.TOKEN_URL,
                    data={"grant_type": "urn:ietf:params:oauth:grant-type:device_code",
                          "client_id": self.client_id, "device_code": device_code},
                    headers={"Content-Type": "application/x-www-form-urlencoded"})
            except HttpJsonError as e:
                err = str(e.payload.get("error", ""))
                if err == "authorization_pending":
                    if on_wait: on_wait(max(0, int(end - _now())), "")
                    continue
                if err == "slow_down":
                    interval += 5
                    if on_wait: on_wait(max(0, int(end - _now())), "slow_down")
                    continue
                if err == "expired_token":
                    raise AuthError("Sign-in code expire ho gaya. Dobara Microsoft Sign In dabao aur naya code browser me daalo.") from None
                if err in ("access_denied", "authorization_declined"):
                    raise AuthError("Microsoft sign-in decline/cancel ho gaya browser me. Dobara try karo aur code daal kar Allow/Continue dabao.") from None
                desc = e.payload.get("error_description") or err or e.status
                raise AuthError(f"Microsoft sign-in failed: {desc}") from None
            except (urllib.error.URLError, OSError, TimeoutError) as e:
                # Flaky Wi-Fi must not kill a sign-in the user is completing.
                if on_wait: on_wait(max(0, int(end - _now())), f"network retry: {e}")
                continue
            if not tok.get("access_token"):
                raise AuthError("Microsoft ne token nahi diya — dobara sign in try karo.")
            return tok
    def refresh(self, refresh_token: str) -> dict:
        if not refresh_token:
            raise AuthError("Saved sign-in nahi hai — Microsoft Sign In dabao.")
        try:
            tok = http_json(self.TOKEN_URL,
                data={"grant_type": "refresh_token", "client_id": self.client_id,
                      "refresh_token": refresh_token, "scope": self.SCOPE},
                headers={"Content-Type": "application/x-www-form-urlencoded"})
        except HttpJsonError as e:
            raise AuthError("Saved sign-in expire ho gaya — dobara Microsoft Sign In karo.") from None
        if not tok.get("access_token"):
            raise AuthError("Saved sign-in expire ho gaya — dobara Microsoft Sign In karo.")
        return tok
    def minecraft_profile(self, ms_access_token: str) -> dict:
        try:
            xbl = http_json("https://user.auth.xboxlive.com/user/authenticate", data={
                "Properties": {"AuthMethod": "RPS", "SiteName": "user.auth.xboxlive.com",
                               "RpsTicket": f"d={ms_access_token}"},
                "RelyingParty": "http://auth.xboxlive.com", "TokenType": "JWT"})
            xsts = http_json("https://xsts.auth.xboxlive.com/xsts/authorize", data={
                "Properties": {"SandboxId": "RETAIL", "UserTokens": [xbl["Token"]]},
                "RelyingParty": "rp://api.minecraftservices.com/", "TokenType": "JWT"})
        except HttpJsonError as e:
            xerr = e.payload.get("XErr")
            if xerr in _XSTS_ERRORS:
                raise AuthError(_XSTS_ERRORS[xerr]) from None
            raise AuthError(f"Xbox sign-in failed: {e}") from None
        except KeyError:
            raise AuthError("Xbox sign-in response adhoora aaya — dobara try karo.") from None
        try:
            uhs = xsts["DisplayClaims"]["xui"][0]["uhs"]
            mc = http_json("https://api.minecraftservices.com/authentication/login_with_xbox",
                           data={"identityToken": f"XBL3.0 x={uhs};{xsts['Token']}"})
            token = mc["access_token"]
            prof = http_json("https://api.minecraftservices.com/minecraft/profile",
                             headers={"Authorization": f"Bearer {token}"})
        except HttpJsonError as e:
            if e.status in (401, 403, 404):
                raise AuthError("Is Microsoft account me Minecraft: Java Edition nahi mila. "
                                "Wahi account use karo jisse Minecraft kharida hai, aur minecraft.net par Java profile bana hona chahiye.") from None
            raise AuthError(f"Minecraft sign-in failed: {e}") from None
        except KeyError:
            raise AuthError("Minecraft sign-in response adhoora aaya — dobara try karo.") from None
        if "id" not in prof or "name" not in prof:
            raise AuthError("Is Microsoft account me Minecraft: Java Edition nahi mila. "
                            "Wahi account use karo jisse Minecraft kharida hai.")
        return {"name": prof["name"], "uuid": prof["id"], "access_token": token,
                "expires_in": int(mc.get("expires_in", 86400))}

# ---------- Versions / install ----------
def fetch_manifest() -> dict:
    return http_json(MANIFEST_URL)

def list_versions(manifest: dict, kinds=("release",)) -> list[dict]:
    return [v for v in manifest.get("versions", []) if v.get("type") in kinds]

def resolve_version(manifest: dict, wanted: str) -> dict:
    if wanted == "latest-release": wanted = manifest["latest"]["release"]
    if wanted == "latest-snapshot": wanted = manifest["latest"]["snapshot"]
    for v in manifest["versions"]:
        if v["id"] == wanted: return v
    raise ValueError(f"Version not found: {wanted}")

def _os_name():
    return {"win32": "windows", "darwin": "osx"}.get(sys.platform, "linux")

def rules_allow(rules) -> bool:
    if not rules: return True
    allowed = False
    for r in rules:
        os_rule = r.get("os", {})
        if os_rule.get("name") and os_rule["name"] != _os_name(): continue
        if os_rule.get("arch") and os_rule["arch"] not in platform.machine(): continue
        allowed = r.get("action") == "allow"
    return allowed

def install_version(version_id: str, root: Path | None = None, log=lambda *_: None) -> dict:
    """Download official client, libraries, natives and assets from Mojang."""
    root = root or app_dir() / "minecraft"
    manifest = fetch_manifest(); entry = resolve_version(manifest, version_id)
    vid = entry["id"]; vdir = root / "versions" / vid; vdir.mkdir(parents=True, exist_ok=True)
    meta = http_json(entry["url"]); (vdir / f"{vid}.json").write_text(json.dumps(meta))
    log(f"Downloading Minecraft {vid} client…")
    client = meta["downloads"]["client"]
    download(client["url"], vdir / f"{vid}.jar", client.get("sha1"))
    classpath = []
    natives = vdir / "natives"; natives.mkdir(exist_ok=True)
    for lib in meta.get("libraries", []):
        if not rules_allow(lib.get("rules")): continue
        dl = lib.get("downloads", {})
        art = dl.get("artifact")
        if art:
            dest = root / "libraries" / art["path"]
            download(art["url"], dest, art.get("sha1")); classpath.append(str(dest))
        # natives classifier for this OS
        nat_key = lib.get("natives", {}).get(_os_name())
        if nat_key:
            nat_key = nat_key.replace("${arch}", "64" if "64" in platform.machine() else "32")
            cls = dl.get("classifiers", {}).get(nat_key)
            if cls:
                jar = download(cls["url"], root / "libraries" / cls["path"], cls.get("sha1"))
                with zipfile.ZipFile(jar) as z:
                    for n in z.namelist():
                        if not n.startswith("META-INF/"): z.extract(n, natives)
    log("Downloading assets…")
    ai = meta["assetIndex"]
    index_path = root / "assets" / "indexes" / f"{ai['id']}.json"
    download(ai["url"], index_path, ai.get("sha1"))
    objects = json.loads(index_path.read_text()).get("objects", {})
    for i, obj in enumerate(objects.values()):
        h = obj["hash"]
        download(f"{ASSETS_BASE}/{h[:2]}/{h}", root / "assets" / "objects" / h[:2] / h, h)
        if i % 200 == 0: log(f"Assets {i}/{len(objects)}")
    classpath.append(str(vdir / f"{vid}.jar"))
    java_major = int(meta.get("javaVersion", {}).get("majorVersion", 21))
    return {"id": vid, "meta": meta, "root": root, "classpath": classpath, "natives": natives,
            "java_major": java_major}

def java_major_of(path: str) -> int:
    try:
        out = subprocess.run([path, "-version"], capture_output=True, text=True, timeout=20)
        m = re.search(r'version "(\d+)', out.stderr + out.stdout)
        return int(m.group(1)) if m else 0
    except Exception:
        return 0

def _managed_java(major: int) -> Path:
    exe = "java.exe" if sys.platform == "win32" else "java"
    base = app_dir() / "runtime" / f"temurin-{major}"
    hits = list(base.rglob(exe)) if base.exists() else []
    # prefer bin/java over any other copy
    hits.sort(key=lambda p: 0 if p.parent.name == "bin" else 1)
    return hits[0] if hits else base / "bin" / exe

def adoptium_url(major: int) -> str:
    os_name = {"win32": "windows", "darwin": "mac"}.get(sys.platform, "linux")
    arch = "aarch64" if platform.machine().lower() in ("arm64", "aarch64") else "x64"
    return (f"https://api.adoptium.net/v3/binary/latest/{major}/ga/"
            f"{os_name}/{arch}/jre/hotspot/normal/eclipse")

def ensure_java(required: int = 21, explicit: str = "", log=lambda *_: None) -> str:
    """Return a Java >= required, downloading a Temurin JRE automatically
    into the app folder if the PC has none / too old. User installs nothing."""
    for cand in [explicit, str(_managed_java(required)), shutil.which("java") or ""]:
        if cand and Path(cand).exists() and java_major_of(cand) >= required:
            return cand
    log(f"Java {required} nahi mila — auto download ho raha hai (one time, ~50MB)…")
    dest_dir = app_dir() / "runtime" / f"temurin-{required}"
    dest_dir.mkdir(parents=True, exist_ok=True)
    archive = dest_dir / ("jre.zip" if sys.platform == "win32" else "jre.tar.gz")
    download(adoptium_url(required), archive)
    log("Java extract ho raha hai…")
    if archive.suffix == ".zip":
        with zipfile.ZipFile(archive) as z: z.extractall(dest_dir)
    else:
        with tarfile.open(archive) as t: t.extractall(dest_dir, filter="data")
    archive.unlink(missing_ok=True)
    java = _managed_java(required)
    if not java.exists():
        raise FileNotFoundError("Java download hua par java binary nahi mila — dobara try karo.")
    try: os.chmod(java, 0o755)
    except OSError: pass
    if java_major_of(str(java)) < required:
        raise RuntimeError(f"Downloaded Java version galat hai (chahiye {required}+).")
    log(f"Java {required} ready ✓")
    return str(java)

def find_java(explicit: str = "") -> str:
    return ensure_java(21, explicit)

def build_launch_command(installed: dict, profile: Profile, settings: Settings, java_path: str = "") -> list[str]:
    if not settings.mc_access_token or not settings.account_uuid:
        raise PermissionError("Sign in with a Microsoft account that owns Minecraft first. "
                              "IndianMC Launcher has no offline/cracked mode.")
    meta, root = installed["meta"], installed["root"]
    sep = ";" if sys.platform == "win32" else ":"
    cmd = [java_path or find_java(profile.java_path), f"-Xmx{profile.ram_mb}M", f"-Xms{min(1024, profile.ram_mb)}M",
           "-Dminecraft.launcher.brand=IndianMCLauncher", "-Dminecraft.launcher.version=1.0.3",
           f"-Djava.library.path={installed['natives']}"]
    if profile.jvm_args.strip(): cmd += profile.jvm_args.split()
    cmd += ["-cp", sep.join(installed["classpath"]), meta["mainClass"],
            "--username", settings.account_name, "--version", installed["id"],
            "--gameDir", str(root), "--assetsDir", str(root / "assets"),
            "--assetIndex", meta["assetIndex"]["id"], "--uuid", settings.account_uuid,
            "--accessToken", settings.mc_access_token, "--userType", "msa", "--versionType", "release",
            "--width", str(profile.width), "--height", str(profile.height)]
    if profile.server.strip():
        cmd += ["--server", profile.server.strip(), "--port", "25565"]
    return cmd

def launch(profile: Profile, settings: Settings, log=lambda *_: None) -> subprocess.Popen:
    installed = install_version(profile.version, log=log)
    java = ensure_java(installed.get("java_major", 21), profile.java_path, log=log)
    cmd = build_launch_command(installed, profile, settings, java_path=java)
    log("Launching… (access token hidden)")
    return subprocess.Popen(cmd, cwd=str(installed["root"]))
