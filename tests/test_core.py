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

class AuthT(unittest.TestCase):
    """Regression: v1.0.2 sign-in looked dead after browser login."""
    def _auth(self): return core.MicrosoftAuth("cid")
    def _poll(self, side_effects, **kw):
        from unittest.mock import patch
        waits = []
        with patch.object(core, "http_json", side_effect=side_effects):
            tok = self._auth().poll_token("dc", interval=1, timeout=60,
                on_wait=lambda r, n: waits.append((r, n)),
                _sleep=lambda s: None, **kw)
        return tok, waits
    def test_poll_pending_then_success_reports_waiting(self):
        pend = core.HttpJsonError(400, {"error": "authorization_pending"})
        tok, waits = self._poll([pend, pend, {"access_token": "AT", "refresh_token": "RT"}])
        self.assertEqual(tok["access_token"], "AT")
        self.assertEqual(len(waits), 2)  # UI heartbeat on every pending poll
    def test_poll_slow_down_then_success(self):
        slow = core.HttpJsonError(400, {"error": "slow_down"})
        tok, waits = self._poll([slow, {"access_token": "AT"}])
        self.assertEqual(tok["access_token"], "AT"); self.assertEqual(waits[0][1], "slow_down")
    def test_poll_denied_and_expired_are_visible_errors(self):
        from unittest.mock import patch
        for err, frag in [("access_denied", "decline"), ("expired_token", "expire")]:
            with patch.object(core, "http_json",
                              side_effect=core.HttpJsonError(400, {"error": err})):
                with self.assertRaises(core.AuthError) as cm:
                    self._auth().poll_token("dc", 1, 60, _sleep=lambda s: None)
                self.assertIn(frag, str(cm.exception))
    def test_poll_network_error_retries_not_dies(self):
        import urllib.error
        tok, waits = self._poll([urllib.error.URLError("wifi"), {"access_token": "AT"}])
        self.assertEqual(tok["access_token"], "AT")
        self.assertTrue(waits[0][1].startswith("network"))
    def test_poll_cancel(self):
        import threading
        ev = threading.Event(); ev.set()
        with self.assertRaises(core.AuthError):
            self._auth().poll_token("dc", 1, 60, cancel_event=ev, _sleep=lambda s: None)
    def test_poll_timeout(self):
        clock = [0.0]
        pend = core.HttpJsonError(400, {"error": "authorization_pending"})
        from unittest.mock import patch
        with patch.object(core, "http_json", return_value=None, side_effect=pend):
            with self.assertRaises(core.AuthError) as cm:
                self._auth().poll_token("dc", 5, 10, _sleep=lambda s: clock.__setitem__(0, clock[0] + s),
                                        _now=lambda: clock[0])
        self.assertIn("expire", str(cm.exception))
    def test_http_json_non_json_error_body(self):
        import io, urllib.error
        from unittest.mock import patch
        err = urllib.error.HTTPError("https://x", 500, "err", {}, io.BytesIO(b"<html>oops"))
        with patch.object(core.urllib.request, "urlopen", side_effect=err):
            with self.assertRaises(core.HttpJsonError) as cm:
                core.http_json("https://x")
        self.assertEqual(cm.exception.status, 500); self.assertEqual(cm.exception.payload, {})
    def test_xsts_no_xbox_profile_message(self):
        from unittest.mock import patch
        seq = [{"Token": "xbl"}, core.HttpJsonError(401, {"XErr": 2148916233})]
        with patch.object(core, "http_json", side_effect=seq):
            with self.assertRaises(core.AuthError) as cm:
                self._auth().minecraft_profile("AT")
        self.assertIn("Xbox profile", str(cm.exception))
    def test_profile_success_returns_expiry(self):
        from unittest.mock import patch
        seq = [{"Token": "xbl"},
               {"Token": "xsts", "DisplayClaims": {"xui": [{"uhs": "u1"}]}},
               {"access_token": "MC", "expires_in": 86400},
               {"id": "uuid1", "name": "Kilwish"}]
        with patch.object(core, "http_json", side_effect=seq):
            prof = self._auth().minecraft_profile("AT")
        self.assertEqual((prof["name"], prof["uuid"], prof["expires_in"]), ("Kilwish", "uuid1", 86400))
    def test_profile_no_java_edition_message(self):
        from unittest.mock import patch
        seq = [{"Token": "xbl"},
               {"Token": "xsts", "DisplayClaims": {"xui": [{"uhs": "u1"}]}},
               {"access_token": "MC"}, core.HttpJsonError(404, {})]
        with patch.object(core, "http_json", side_effect=seq):
            with self.assertRaises(core.AuthError) as cm:
                self._auth().minecraft_profile("AT")
        self.assertIn("Java Edition", str(cm.exception))
    def test_refresh_token_persists_in_settings(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "s.json"; s = core.Settings()
            s.account_name = "Kilwish"; s.ms_refresh_token = "RT"
            s.mc_access_token = "MC"; s.mc_token_expires_at = 123.0; s.save(p)
            s2 = core.Settings.load(p)
            self.assertEqual((s2.ms_refresh_token, s2.mc_token_expires_at), ("RT", 123.0))
    def test_start_device_code_requires_code(self):
        from unittest.mock import patch
        with patch.object(core, "http_json", return_value={}):
            with self.assertRaises(core.AuthError):
                self._auth().start_device_code()

if __name__ == "__main__": unittest.main()
