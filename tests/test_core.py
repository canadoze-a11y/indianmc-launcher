import sys, tempfile, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))
import indianmc_core as core

MANIFEST = {"latest": {"release": "1.21.4", "snapshot": "25w01a"}, "versions": [
    {"id": "25w01a", "type": "snapshot", "url": "x"}, {"id": "1.21.4", "type": "release", "url": "y"}]}

class T(unittest.TestCase):
    def test_versions(self):
        self.assertEqual([v["id"] for v in core.list_versions(MANIFEST)], ["1.21.4"])
        self.assertEqual(core.resolve_version(MANIFEST, "latest-release")["id"], "1.21.4")
    def test_no_offline_launch(self):
        installed = {"id": "1.21.4", "root": Path("/tmp"), "classpath": [], "natives": Path("/tmp"),
                     "meta": {"mainClass": "x", "assetIndex": {"id": "1"}}}
        with self.assertRaises(PermissionError):
            core.build_launch_command(installed, core.Profile(), core.Settings())
    def test_auth_requires_client_id(self):
        with self.assertRaises(ValueError): core.MicrosoftAuth("")
    def test_embedded_client_id(self):
        self.assertEqual(core.DEFAULT_MS_CLIENT_ID, "666febe3-0a19-4f1e-8eda-940bc954ff1b")
        self.assertEqual(core.Settings().ms_client_id, "666febe3-0a19-4f1e-8eda-940bc954ff1b")
        self.assertEqual(core.MicrosoftAuth().client_id, "666febe3-0a19-4f1e-8eda-940bc954ff1b")
    def test_profile_roundtrip(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "s.json"; s = core.Settings(); s.profiles[0]["ram_mb"] = 8192; s.save(p)
            self.assertEqual(core.Settings.load(p).profile().ram_mb, 8192)
    def test_rules(self):
        self.assertTrue(core.rules_allow([]))
        self.assertFalse(core.rules_allow([{"action": "allow", "os": {"name": "windows"}}]) if core._os_name() != "windows" else False)

    def test_auto_java_url_and_version_parse(self):
        url = core.adoptium_url(21)
        self.assertIn("/21/ga/", url); self.assertIn("/jre/", url)
        self.assertEqual(core.java_major_of("/nonexistent/java"), 0)
    def test_ensure_java_uses_explicit_good_java(self):
        import shutil
        j = shutil.which("java")
        if j and core.java_major_of(j) >= 21:
            self.assertEqual(core.ensure_java(21, j), j)

    def test_ssl_context_verified_and_used(self):
        # Regression: frozen Mac app failed CERTIFICATE_VERIFY_FAILED.
        import ssl
        from unittest.mock import patch, MagicMock
        ctx = core.ssl_context()
        self.assertEqual(ctx.verify_mode, ssl.CERT_REQUIRED)
        self.assertTrue(ctx.check_hostname)
        resp = MagicMock(); resp.read.return_value = b'{"ok": true}'
        resp.__enter__ = lambda s_: resp; resp.__exit__ = lambda *a: False
        with patch.object(core.urllib.request, "urlopen", return_value=resp) as u:
            self.assertEqual(core.http_json("https://example.com"), {"ok": True})
            self.assertIs(u.call_args.kwargs.get("context"), ctx)

if __name__ == "__main__": unittest.main()
