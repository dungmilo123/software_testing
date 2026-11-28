"""NFR-04 Load / Concurrency for F004 "Create course" (member: Luong Tan Tai).

Non-functional requirement
    The "Add a new course" form and the Course management page must remain responsive
    under concurrent load:
      - 1 and 5 concurrent users:  average page-load time < 2 s
      - 10 concurrent users:       average page-load time < 3 s

Type:   Non-functional – load / concurrency testing
Tool:   Python standard library (threading + urllib.request + http.cookiejar); concurrent
        HTTP GET requests measured with time.perf_counter().  No external load-testing tool.
Approach:
    1. Before the scenarios, ten virtual users log in over HTTP (login form with its
       logintoken), each in its own Moodle session. Separate sessions matter: Moodle locks
       the session per request, so requests sharing one session cookie are served one after
       the other and would not be concurrent.
    2. For each scenario row, N threads (one per virtual user) are released together by a
       barrier and fetch the target URL via urllib.request (no browser overhead). A response
       that ends on the login page counts as an error, not as a fast page.
    3. Per-request response times are recorded; average and 95th percentile (nearest rank)
       are computed.
    4. The test fails if the average exceeds the threshold (avg_lt_2s or avg_lt_3s).
Data:   data/load_scenarios.csv – one row per scenario.

Evidence per scenario: results/NFR-04_load_<tc_id>.json (users, samples, avg, p95, max, limit).
"""
import http.cookiejar
import json
import math
import os
import re
import statistics
import threading
import time
import unittest
import urllib.parse
import urllib.request

from common import config
from common.base import MoodleTestCase
from common.ddt import data_driven

THRESHOLDS = {
    "avg_lt_2s": 2.0,
    "avg_lt_3s": 3.0,
}


# Browsers identify themselves; Moodle may reject plain urllib requests without User-Agent.
_HEADERS = {
    "Cookie": "",           # filled per-call
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                  "AppleWebKit/537.36 (KHTML, like Gecko) "
                  "Chrome/158.0.0.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.5",
}

# Generous per-request timeout: we want to *measure* slowness, not mask it.
_REQUEST_TIMEOUT = 120   # seconds
_MAX_USERS = 10          # largest concurrent_users value in the data file


def _login_session() -> str:
    """Log in as the administrator in a new Moodle session; return its Cookie header."""
    jar = http.cookiejar.CookieJar()
    opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(jar))
    opener.addheaders = [("User-Agent", _HEADERS["User-Agent"])]
    login = config.BASE_URL + "/login/index.php"
    page = opener.open(login, timeout=_REQUEST_TIMEOUT).read().decode("utf-8", "replace")
    token = re.search(r'name="logintoken" value="([^"]*)"', page).group(1)
    form = urllib.parse.urlencode({"username": config.ADMIN_USER, "password": config.ADMIN_PASS,
                                   "logintoken": token}).encode()
    with opener.open(login, form, timeout=_REQUEST_TIMEOUT) as resp:
        resp.read()
        if "/login/" in resp.geturl():
            raise RuntimeError("HTTP login as %s failed" % config.ADMIN_USER)
    return "; ".join("%s=%s" % (c.name, c.value) for c in jar)


def _fetch_time(url: str, cookie: str, results: list, idx: int) -> None:
    """Fetch *url* with the given session *cookie* and store elapsed seconds."""
    headers = dict(_HEADERS)
    headers["Cookie"] = cookie
    req = urllib.request.Request(url, headers=headers)
    t0 = time.perf_counter()
    try:
        with urllib.request.urlopen(req, timeout=_REQUEST_TIMEOUT) as resp:
            resp.read()          # consume body so the connection is properly closed
            if "/login/" in resp.geturl():
                raise RuntimeError("redirected to the login page")
    except Exception as exc:
        results[idx] = exc      # propagate the error so the caller can inspect it
        return
    results[idx] = time.perf_counter() - t0


@data_driven("data/load_scenarios.csv")
class NFR04Load(MoodleTestCase):
    """Load / concurrency tests for the Create-course feature (F004)."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        # One Moodle session per virtual user (see the module docstring).
        cls.sessions = [_login_session() for _ in range(_MAX_USERS)]

    def run_case(self, row: dict) -> None:
        n_users = int(row["concurrent_users"])
        url = config.BASE_URL + row["url_path"]
        threshold_key = row["expected_result"]
        limit = THRESHOLDS[threshold_key]

        # --- run N threads simultaneously, one session each ---
        times: list = [None] * n_users
        barrier = threading.Barrier(n_users)   # synchronise start

        def _run(idx):
            barrier.wait()
            _fetch_time(url, self.sessions[idx], times, idx)

        threads = [threading.Thread(target=_run, args=(i,)) for i in range(n_users)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()

        # --- evaluate ---
        errors = [t for t in times if isinstance(t, Exception)]
        ok_times = [t for t in times if isinstance(t, float)]
        avg = statistics.mean(ok_times) if ok_times else None
        p95 = sorted(ok_times)[math.ceil(0.95 * len(ok_times)) - 1] if ok_times else None
        self._write_evidence(row, n_users, limit, ok_times, errors, avg, p95)

        self.assertEqual(
            0, len(errors),
            "HTTP errors during load: %s" % "; ".join(str(e) for e in errors)
        )
        self.assertGreater(len(ok_times), 0, "No successful responses recorded")

        print("\n  %s [%d users] avg=%.3fs  p95=%.3fs  limit=%.1fs"
              % (row["tc_id"], n_users, avg, p95, limit))

        self.assertLessEqual(
            avg, limit,
            "%s: average response time %.3f s exceeds limit %.1f s "
            "(url=%s, users=%d)" % (row["tc_id"], avg, limit, row["url_path"], n_users)
        )

    @staticmethod
    def _write_evidence(row, n_users, limit, ok_times, errors, avg, p95):
        os.makedirs(config.RESULTS_DIR, exist_ok=True)
        evidence = {
            "tc_id": row["tc_id"],
            "title": row["title"],
            "url_path": row["url_path"],
            "concurrent_users": n_users,
            "limit_avg_s": limit,
            "samples_s": [round(t, 4) for t in ok_times],
            "errors": [str(e) for e in errors],
            "avg_s": avg,
            "p95_s": p95,
            "max_s": max(ok_times) if ok_times else None,
        }
        with open(os.path.join(config.RESULTS_DIR, "NFR-04_load_%s.json" % row["tc_id"]), "w",
                  encoding="utf-8") as f:
            json.dump(evidence, f, indent=2)


if __name__ == "__main__":
    unittest.main()
