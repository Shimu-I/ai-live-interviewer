"""How the React app's files are served."""
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from tests.api.support import new_client  # sets the test database first

from app.routers import web


class Web(unittest.TestCase):
    def setUp(self):
        dist = Path(tempfile.mkdtemp()) / "dist"
        dist.mkdir()
        patch = mock.patch.object(web, "DIST", dist)
        patch.start()
        self.addCleanup(patch.stop)
        self.dist, self.client = dist, new_client()

    def test_every_page_address_opens_the_app(self):
        (self.dist / "index.html").write_text("<title>the app</title>")
        for path in ("/", "/dashboard", "/interviews/abc/report"):
            r = self.client.get(path)
            self.assertEqual((r.status_code, r.headers["cache-control"]), (200, "no-cache"), path)
            self.assertIn("the app", r.text)

    def test_unknown_api_addresses_are_not_pages(self):
        (self.dist / "index.html").write_text("x")
        for path in ("/api/v1/nothing", "/api/nothing", "/static/nothing.js"):
            r = self.client.get(path)
            self.assertEqual(r.status_code, 404, path)
            self.assertIn("detail", r.json())

    def test_an_app_that_was_never_built_says_so(self):
        r = self.client.get("/")
        self.assertEqual(r.status_code, 503)
        self.assertIn("scripts/run.sh", r.text)

    def test_wildcard_host_redirects_to_localhost(self):
        r = self.client.get("/", headers={"host": "0.0.0.0:8000"})
        self.assertEqual(r.status_code, 307)
        self.assertTrue(r.headers["location"].startswith("http://localhost:8000"))


if __name__ == "__main__":
    unittest.main()
