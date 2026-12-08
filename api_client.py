import json, time, urllib.request, urllib.error
from config import BASE_URL, MIN_GAP

class Api:
    def __init__(self, key, live=False, record="api_log.jsonl", opener=urllib.request.urlopen, sleep=time.sleep):
        self.key, self.live, self.record = key, live, record
        self.opener, self.sleep = opener, sleep
        self.last = 0.0
        self.failed = 0

    def get(self, path):
        status, body = self._send("GET", path)
        return body if status == 200 else None

    def post(self, path, payload):
        """Returns (status, body). In dry run nothing is sent."""
        if not self.live:
            return 0, {"dry_run": True}
        return self._send("POST", path, payload)

    def _send(self, method, path, payload=None):
        status, body = None, None
        for attempt in range(4):
            self.sleep(max(0, MIN_GAP - (time.monotonic() - self.last)))
            self.last = time.monotonic()
            request = urllib.request.Request(
                BASE_URL + path, method=method,
                data=json.dumps(payload).encode() if payload else None,
                headers={"Authorization": f"Bearer {self.key}", "Content-Type": "application/json"})
            try:
                with self.opener(request, timeout=8) as r:
                    status, raw = r.status, r.read()
            except urllib.error.HTTPError as e:
                status, raw = e.code, e.read()
            except (OSError, urllib.error.URLError) as e:
                status, raw = None, str(e).encode()
            try:
                body = json.loads(raw)
            except ValueError:
                body = {"error": raw.decode(errors="replace")[:300]}
            self._log(method, path, payload, status, body)
            if status is not None and 200 <= status < 300:
                return 200, body
            self.failed += 1
            # 429/503: safe to retry. 500/network: retry reads only; writes are re-checked next tick.
            if status in (429, 503) or (method == "GET" and status in (500, None)):
                self.sleep(0.5 * 2 ** attempt)
                continue
            break
        return status, body

    def _log(self, *entry):
        if self.record:
            with open(self.record, "a", encoding="utf-8") as f:
                f.write(json.dumps(entry).replace(self.key or "\0", "[KEY]") + "\n")
