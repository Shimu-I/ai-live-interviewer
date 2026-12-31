"""Limits on guessing passwords and on work for the AI, and the security headers."""
import unittest
import uuid
from unittest import mock

from tests.api.support import PASSWORD, V1, new_client, sign_up  # sets the test database first

from app import limits


class Limits(unittest.TestCase):
    def test_guessing_a_password_is_stopped_and_only_for_that_account(self):
        client = new_client()
        mine, other = (f"{n}-{uuid.uuid4().hex[:8]}@test.io" for n in ("mine", "other"))
        sign_up(client, mine, "A")
        sign_up(client, other, "B")
        log_in = lambda email, password: client.post(f"{V1}/auth/login", json={"email": email, "password": password})
        for _ in range(limits.FAILED_LOGINS.times):
            self.assertEqual(log_in(mine, "wrong").status_code, 400)
        blocked = log_in(mine, PASSWORD)
        self.assertEqual(blocked.status_code, 429)
        self.assertGreater(int(blocked.headers["retry-after"]), 0)
        self.assertEqual(log_in(other, PASSWORD).status_code, 200)

    def test_logging_in_clears_earlier_mistakes(self):
        client = new_client()
        email = f"m-{uuid.uuid4().hex[:8]}@test.io"
        sign_up(client, email, "M")
        for _ in range(3):
            for _ in range(limits.FAILED_LOGINS.times - 1):
                client.post(f"{V1}/auth/login", json={"email": email, "password": "wrong"})
            self.assertEqual(client.post(f"{V1}/auth/login", json={"email": email, "password": PASSWORD}).status_code, 200)

    def test_work_for_the_ai_is_limited(self):
        client = new_client()
        sign_up(client, f"w-{uuid.uuid4().hex[:8]}@test.io", "W")
        with mock.patch("app.services.stt.transcribe_samples", return_value="hi"):
            codes = [client.post(f"{V1}/practice/transcribe", content=bytes(64), headers={"content-type": "application/octet-stream"}).status_code
                     for _ in range(limits.AI_CALLS.times + 1)]
        self.assertEqual((set(codes[:-1]), codes[-1]), ({200}, 429))

    def test_a_limit_runs_out(self):
        limit = limits.Limit(1, 60, "wait")
        with mock.patch("app.limits.time.monotonic", return_value=100.0):
            limit.hit("a")
        with mock.patch("app.limits.time.monotonic", return_value=161.0):
            limit.hit("a")

    def test_security_headers(self):
        headers = new_client().get(f"{V1}/auth/me").headers
        self.assertIn("frame-ancestors 'none'", headers["content-security-policy"])
        self.assertNotIn("script-src", headers["content-security-policy"])      # so 'self' only, nothing inline
        self.assertEqual(headers["x-content-type-options"], "nosniff")


if __name__ == "__main__":
    unittest.main()
