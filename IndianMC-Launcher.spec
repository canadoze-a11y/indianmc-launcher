# PyInstaller spec — Windows .exe and macOS .app (run on target OS)
import sys, os
# Bundle certifi CA certs: frozen macOS Python has no usable CA store,
# which caused SSL CERTIFICATE_VERIFY_FAILED on version load / sign-in.
try:
    import certifi
    _cert_datas = [(certifi.where(), 'certifi')]
except Exception:
    _cert_datas = []
block_cipher = None
a = Analysis(['indianmc_launcher.py'], pathex=[], binaries=[],
    datas=[('icon.png', '.')] + _cert_datas,
    hiddenimports=['indianmc_core', 'certifi'],
    hookspath=[], runtime_hooks=[], excludes=[], cipher=block_cipher, noarchive=False)
pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)
exe = EXE(pyz, a.scripts, a.binaries, a.zipfiles, a.datas, [],
    name='IndianMC-Launcher', debug=False, strip=False, upx=True,
    console=False, icon='icon.ico' if sys.platform.startswith('win') else 'icon.png',
    version='version_info.txt' if sys.platform.startswith('win') else None)
if sys.platform == 'darwin':
    app = BUNDLE(exe, name='IndianMC Launcher.app', icon='icon.icns' if os.path.exists('icon.icns') else None,
        bundle_identifier='xyz.indiapur.indianmc-launcher',
        info_plist={'CFBundleName': 'IndianMC Launcher',
                    'CFBundleDisplayName': 'IndianMC Launcher',
                    'CFBundleShortVersionString': '1.0.3',
                    'NSHighResolutionCapable': True})
