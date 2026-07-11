#!/usr/bin/env python3
"""
X/Twitter → gofile.io — One-Command Combo
Usage: python combo.py "https://x.com/user/status/123456789"
"""

import argparse, json, os, re, subprocess, sys

def run(cmd, timeout=60):
    return subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=timeout)

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("url", help="X/Twitter tweet URL")
    args = parser.parse_args()

    # Extract tweet ID
    m = re.search(r'/status/(\d+)', args.url)
    if not m:
        print(json.dumps({"status": "error", "message": "Invalid X/Twitter URL"}))
        sys.exit(1)
    tweet_id = m.group(1)

    # Step 1: Get video URL via fxtwitter
    r = run(f'curl -sL "https://api.fxtwitter.com/i/status/{tweet_id}"')
    try:
        data = json.loads(r.stdout)
        tweet = data.get("tweet", {})
        author = tweet.get("author", {}).get("screen_name", "unknown")
        text = (tweet.get("text") or "")[:100]
        videos = tweet.get("media", {}).get("videos", [])
        if not videos:
            print(json.dumps({"status": "error", "message": "No video found in tweet"}))
            sys.exit(1)
        video_url = videos[0].get("url", "")
        if not video_url:
            print(json.dumps({"status": "error", "message": "No video URL"}))
            sys.exit(1)
    except:
        print(json.dumps({"status": "error", "message": f"fxtwitter API failed: {r.stderr or r.stdout[:200]}"}))
        sys.exit(1)

    # Step 2: Download
    filename = f"x_{author}.mp4"
    filepath = f"/tmp/{filename}"
    r = run(f'curl -sL -o "{filepath}" "{video_url}"')
    if not os.path.exists(filepath) or os.path.getsize(filepath) < 1024:
        print(json.dumps({"status": "error", "message": "Download failed or file too small"}))
        sys.exit(1)
    size_mb = round(os.path.getsize(filepath) / 1048576, 1)

    # Step 3: Upload to gofile
    UPLOADER = os.path.expanduser("~/.hermes/skills/gdrive-uploader/scripts/upload.py")
    r = run(f'python "{UPLOADER}" "{filepath}"')
    try:
        gofile_data = json.loads(r.stdout)
        gofile_url = gofile_data.get("url", "upload failed")
    except:
        gofile_url = "upload failed"

    # Result
    result = {
        "status": "ok",
        "author": author,
        "text": text,
        "gofile_url": gofile_url,
        "filename": filename,
        "filepath": filepath,
        "size_mb": size_mb,
    }
    print(json.dumps(result, indent=2, ensure_ascii=False))

if __name__ == "__main__":
    main()
