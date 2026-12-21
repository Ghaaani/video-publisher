"""
publishers/tiktok_api.py - posts videos to TikTok through the official Content Posting API.

Two pieces:
  1. login()            - run once with `python main.py tiktok-login`. You allow the app in your
                          browser, TikTok gives a one-time code, and we swap it for an access token
                          that is saved in tiktok_token.json.
  2. TikTokApiPublisher - used by `process`. For each video:
                          init (tell TikTok the size) -> upload the bytes -> wait for the result.

API docs: https://developers.tiktok.com/doc/content-posting-api-get-started
"""
import json
import secrets
import time
import webbrowser
from urllib.parse import parse_qs, urlencode, urlparse

import requests

from config import (TIKTOK_API_MODE, TIKTOK_APP_FILE, TIKTOK_MAX_CAPTION, TIKTOK_PRIVACY,
                    TIKTOK_TOKEN_FILE)
from publishers.base import Publisher, clean_caption

API = "https://open.tiktokapis.com/v2"
AUTHORIZE_URL = "https://www.tiktok.com/v2/auth/authorize/"
SCOPES = "user.info.basic,video.upload,video.publish"
MB = 1024 * 1024


# ---------- the app's keys and the saved token ----------
def load_app():
    """Read client_key, client_secret and redirect_uri from tiktok_app.json."""
    if not TIKTOK_APP_FILE.exists():
        raise SystemExit("tiktok_app.json not found. Copy tiktok_app.example.json to tiktok_app.json "
                         "and fill in your app's Client key and Client secret.")
    app = json.loads(TIKTOK_APP_FILE.read_text(encoding="utf-8"))
    if "PASTE_" in app.get("client_key", "") + app.get("client_secret", ""):
        raise SystemExit("Fill in client_key and client_secret in tiktok_app.json first.")
    return app


def save_token(data):
    """Save the token TikTok sent, plus the exact time each part expires."""
    now = time.time()
    data["expires_at"] = now + int(data.get("expires_in", 0))
    data["refresh_expires_at"] = now + int(data.get("refresh_expires_in", 0))
    TIKTOK_TOKEN_FILE.write_text(json.dumps(data, indent=2), encoding="utf-8")


def request_token(fields):
    """Ask TikTok's token endpoint for a token (first login or refresh)."""
    app = load_app()
    body = {"client_key": app["client_key"], "client_secret": app["client_secret"], **fields}
    response = requests.post(f"{API}/oauth/token/", data=body, timeout=30,
                             headers={"Content-Type": "application/x-www-form-urlencoded"})
    data = response.json()
    if "access_token" not in data:
        raise RuntimeError(f"TikTok refused the token request: {data.get('error')}: "
                           f"{data.get('error_description')}")
    save_token(data)
    return data


def get_access_token():
    """Return a valid access token, refreshing it automatically when it has expired."""
    if not TIKTOK_TOKEN_FILE.exists():
        raise SystemExit("Not signed in to TikTok. Run: python main.py tiktok-login")
    token = json.loads(TIKTOK_TOKEN_FILE.read_text(encoding="utf-8"))
    if time.time() < token["expires_at"] - 60:          # still valid (with a minute to spare)
        return token["access_token"]
    if time.time() > token["refresh_expires_at"]:
        raise SystemExit("TikTok sign-in expired. Run: python main.py tiktok-login")
    return request_token({"grant_type": "refresh_token",
                          "refresh_token": token["refresh_token"]})["access_token"]


def login():
    """One-time sign-in: open TikTok's consent page, read back the code, save the token."""
    app = load_app()
    state = secrets.token_urlsafe(16)    # a random value to check the answer really comes from this login
    url = AUTHORIZE_URL + "?" + urlencode({
        "client_key": app["client_key"],
        "scope": SCOPES,
        "response_type": "code",
        "redirect_uri": app["redirect_uri"],
        "state": state,
    })
    print("Opening TikTok in your browser. If it doesn't open, copy this link:\n" + url + "\n")
    webbrowser.open(url)

    answer = input("After you allow it, paste the code from the page (or the whole address): ").strip()
    if answer.startswith("http"):                      # the whole callback address was pasted
        query = parse_qs(urlparse(answer).query)
        if query.get("state", [state])[0] != state:
            raise SystemExit("That address is from a different sign-in. Run tiktok-login again.")
        answer = query.get("code", [""])[0]
    if not answer:
        raise SystemExit("No code given.")

    request_token({"grant_type": "authorization_code", "code": answer,
                   "redirect_uri": app["redirect_uri"]})
    user = api_post("/user/info/?fields=display_name", get_access_token(), None, method="GET")
    name = (user.get("data", {}).get("user") or {}).get("display_name", "?")
    print(f"Signed in to TikTok as {name}. Saved in {TIKTOK_TOKEN_FILE.name}.")


def is_logged_in():
    return TIKTOK_TOKEN_FILE.exists()


# ---------- talking to the API ----------
def api_post(path, token, body, method="POST"):
    """Call the TikTok API and raise a readable error if it answers with one."""
    response = requests.request(method, API + path, json=body, timeout=60, headers={
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json; charset=UTF-8",
    })
    try:
        data = response.json()
    except ValueError:
        raise RuntimeError(f"TikTok answered HTTP {response.status_code} without JSON")
    error = data.get("error") or {}
    if error.get("code") not in (None, "", "ok"):
        raise RuntimeError(f"TikTok: {error.get('code')}: {error.get('message')}")
    return data


def chunk_plan(size):
    """
    TikTok wants big files in pieces: each piece 5-64 MB, the last one may be bigger (up to 128 MB).
    Files up to 64 MB go in one piece. Returns (chunk_size, number_of_chunks).
    """
    if size <= 64 * MB:
        return size, 1
    chunk = 10 * MB
    return chunk, size // chunk          # the last piece takes the remainder


def upload_file(upload_url, path, size, chunk_size, count):
    """Send the video bytes to the upload address TikTok gave us, piece by piece."""
    with open(path, "rb") as f:
        for i in range(count):
            start = i * chunk_size
            end = size - 1 if i == count - 1 else start + chunk_size - 1
            f.seek(start)
            piece = f.read(end - start + 1)
            response = requests.put(upload_url, data=piece, timeout=300, headers={
                "Content-Type": "video/mp4",
                "Content-Length": str(len(piece)),
                "Content-Range": f"bytes {start}-{end}/{size}",
            })
            if response.status_code not in (200, 201, 206):
                raise RuntimeError(f"upload failed on piece {i + 1}/{count}: HTTP {response.status_code}")


def wait_for_result(token, publish_id, seconds=180):
    """Ask TikTok every few seconds how the post is going, until it's done or fails."""
    deadline = time.time() + seconds
    while time.time() < deadline:
        data = api_post("/post/publish/status/fetch/", token, {"publish_id": publish_id})["data"]
        status = data.get("status")
        if status == "PUBLISH_COMPLETE":
            return "posted_private" if TIKTOK_PRIVACY == "SELF_ONLY" else "posted"
        if status == "SEND_TO_USER_INBOX":
            return "in_drafts"
        if status == "FAILED":
            raise RuntimeError(f"TikTok could not publish it: {data.get('fail_reason')}")
        time.sleep(5)
    return "processing"      # still going; check the TikTok app


# ---------- the Publisher ----------
class TikTokApiPublisher(Publisher):
    name = "tiktok"
    DONE = {"posted", "posted_private", "in_drafts", "processing"}

    def is_done(self, row):
        return row.get(self.status_column) in self.DONE

    def publish(self, video_path, row, checkpoint=None):
        token = get_access_token()
        size = video_path.stat().st_size
        chunk_size, count = chunk_plan(size)
        source = {"source": "FILE_UPLOAD", "video_size": size,
                  "chunk_size": chunk_size, "total_chunk_count": count}

        if TIKTOK_API_MODE == "inbox":
            init = api_post("/post/publish/inbox/video/init/", token, {"source_info": source})
        else:
            # TikTok requires asking which privacy options this account may use before a direct post
            creator = api_post("/post/publish/creator_info/query/", token, {})["data"]
            options = creator.get("privacy_level_options", [])
            if TIKTOK_PRIVACY not in options:
                raise RuntimeError(f"privacy {TIKTOK_PRIVACY} not allowed; TikTok offers {options}")
            caption = clean_caption(str(row.get("description", "")), TIKTOK_MAX_CAPTION)
            init = api_post("/post/publish/video/init/", token, {
                "post_info": {"title": caption, "privacy_level": TIKTOK_PRIVACY},
                "source_info": source,
            })

        publish_id = init["data"]["publish_id"]
        row["tiktok_publish_id"] = publish_id
        # Persist the provider ID before transferring bytes. If the connection
        # drops, a new run must not blindly submit the same video again.
        row[self.status_column] = "processing"
        if checkpoint is not None:
            checkpoint()
        upload_file(init["data"]["upload_url"], video_path, size, chunk_size, count)
        return wait_for_result(token, publish_id)
