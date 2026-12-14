"""Read-only GitHub REST access shared by the catalog scripts.

Uses the `gh` CLI when it is installed (its own login, never read here), otherwise anonymous HTTPS
(60 requests per hour). Responses are cached on disk by URL so a re-run makes no new requests.
"""
import datetime
import hashlib
import json
import os
import shutil
import subprocess
import urllib.error
import urllib.request

API = "https://api.github.com/"
CACHE = os.environ.get("CATALOG_CACHE", os.path.join(os.path.dirname(__file__), "..", ".cache"))


class RateLimited(RuntimeError):
    """GitHub refused a request because a rate limit is spent."""


def _rate_limited(what, code, headers):
    """A RateLimited error for a 403 or 429 caused by a rate limit, otherwise None."""
    remaining, reset, retry = (headers.get(h) for h in ("X-RateLimit-Remaining", "X-RateLimit-Reset", "Retry-After"))
    if code not in (403, 429) or (code == 403 and remaining != "0" and retry is None):
        return None
    when = ""
    if reset and reset.isdigit():
        when = ", resets at " + datetime.datetime.fromtimestamp(int(reset), datetime.timezone.utc).strftime(
            "%Y-%m-%d %H:%M UTC")
    elif retry:
        when = f", retry after {retry} s"
    return RateLimited(
        f"GitHub rate limit reached on {what} (HTTP {code}, {remaining or '?'} of "
        f"{headers.get('X-RateLimit-Limit') or '?'} requests left{when}). Anonymous access allows 60 API requests "
        f"per hour per IP; install the gh CLI and log in, or wait for the reset. Responses already fetched are "
        f"cached in {os.path.normpath(CACHE)}, so a re-run resumes where this one stopped.")


def _cache_path(key):
    os.makedirs(CACHE, exist_ok=True)
    return os.path.join(CACHE, hashlib.sha256(key.encode()).hexdigest()[:32])


def api(path, use_cache=True):
    """GET api.github.com/<path>; returns parsed JSON or None on 404."""
    key = "api:" + path
    cp = _cache_path(key)
    if use_cache and os.path.exists(cp):
        with open(cp) as f:
            return json.load(f)
    if shutil.which("gh"):
        r = subprocess.run(["gh", "api", path], capture_output=True, text=True)
        if r.returncode != 0:
            if "404" in r.stderr or "Not Found" in r.stdout:
                body = None
            elif "rate limit" in (r.stderr + r.stdout).lower():
                raise RateLimited(f"GitHub rate limit reached on gh api {path}: {r.stderr.strip()[:200]}. Wait for "
                                  f"the reset shown by `gh api rate_limit`; cached responses let a re-run resume.")
            else:
                raise RuntimeError(f"gh api {path} failed: {r.stderr.strip()[:200]}")
        else:
            body = json.loads(r.stdout)
    else:
        req = urllib.request.Request(API + path, headers={"Accept": "application/vnd.github+json",
                                                         "User-Agent": "zk-stack-catalog"})
        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                body = json.load(resp)
        except urllib.error.HTTPError as e:
            if e.code == 404:
                body = None
            else:
                limited = _rate_limited(f"GET {path}", e.code, e.headers)
                if limited:
                    raise limited from None
                raise RuntimeError(f"GET {path}: HTTP {e.code}") from e
    with open(cp, "w") as f:
        json.dump(body, f)
    return body


def raw(repo, commit, path, use_cache=True):
    """Bytes of <path> in <repo> at <commit>, or None when absent."""
    url = f"https://raw.githubusercontent.com/{repo}/{commit}/{path}"
    cp = _cache_path("raw:" + url)
    if use_cache and os.path.exists(cp):
        with open(cp, "rb") as f:
            data = f.read()
        return None if data == b"\x00MISSING" else data
    req = urllib.request.Request(url, headers={"User-Agent": "zk-stack-catalog"})
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            data = resp.read()
    except urllib.error.HTTPError as e:
        if e.code != 404:
            limited = _rate_limited(f"GET {url}", e.code, e.headers)
            if limited:
                raise limited from None
            raise RuntimeError(f"GET {url}: HTTP {e.code}") from e
        data = None
    with open(cp, "wb") as f:
        f.write(b"\x00MISSING" if data is None else data)
    return data


def tag_commit(repo, tag):
    """Commit a tag points to, following annotated tag objects."""
    ref = api(f"repos/{repo}/git/ref/tags/{tag}")
    if ref is None:
        return None
    obj = ref["object"]
    while obj["type"] == "tag":
        obj = api(f"repos/{repo}/git/tags/{obj['sha']}")["object"]
    return obj["sha"]
