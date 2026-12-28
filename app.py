import os
import json
from urllib.parse import quote
from flask import Flask, render_template, jsonify

app = Flask(__name__)

BASE_DIR = os.path.abspath(os.path.dirname(__file__))
SONG_DIR = os.path.join(BASE_DIR, "static", "songs")
COVER_DIR = os.path.join(BASE_DIR, "static", "covers")
SONGS_JSON = os.path.join(BASE_DIR, "songs.json")

AUDIO_EXT = (".mp3", ".wav", ".ogg", ".m4a", ".flac")
IMAGE_EXT = (".jpg", ".jpeg", ".png", ".webp")
DEFAULT_COVER = "/static/covers/default.png"

# If BUCKET_URL is set, songs/covers are served from your cloud bucket.
# Example: https://my-bucket.s3.ap-south-1.amazonaws.com   (no trailing slash)
BUCKET_URL = os.environ.get("BUCKET_URL", "").rstrip("/")
COVER_EXT = os.environ.get("COVER_EXT", ".jpg")
SONG_FOLDER = os.environ.get("SONG_FOLDER", "songs")  # bucket folder that holds the songs


def split_name(name):
    if " - " in name:
        artist, title = name.split(" - ", 1)
        return artist.strip(), title.strip()
    return "Unknown artist", name.strip()


def songs_from_bucket():
    """Read file names from songs.json, build URLs that point to the bucket.
    "Name.mp3"                  -> looked up in the bucket's songs/ folder
    "YouTube_Songs/Name.mp3"    -> looked up in that folder instead
    Covers are always read from covers/ using the same name as the song.
    """
    with open(SONGS_JSON, encoding="utf-8") as f:
        files = json.load(f)
    songs = []
    for file in files:
        path = file if "/" in file else f"{SONG_FOLDER}/{file}"
        name = os.path.splitext(os.path.basename(file))[0]
        artist, title = split_name(name)
        songs.append({
            "id": len(songs),
            "title": title,
            "artist": artist,
            "src": f"{BUCKET_URL}/{quote(path)}",
            "cover": f"{BUCKET_URL}/covers/{quote(name + COVER_EXT)}",
        })
    return songs


def find_cover(name):
    for ext in IMAGE_EXT:
        if os.path.exists(os.path.join(COVER_DIR, name + ext)):
            return f"/static/covers/{name}{ext}"
    return DEFAULT_COVER


def songs_from_folder():
    os.makedirs(SONG_DIR, exist_ok=True)
    songs = []
    for file in sorted(os.listdir(SONG_DIR)):
        name, ext = os.path.splitext(file)
        if ext.lower() not in AUDIO_EXT:
            continue
        artist, title = split_name(name)
        songs.append({
            "id": len(songs),
            "title": title,
            "artist": artist,
            "src": f"/static/songs/{quote(file)}",
            "cover": find_cover(name),
        })
    return songs


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/songs")
def api_songs():
    return jsonify(songs_from_bucket() if BUCKET_URL else songs_from_folder())


if __name__ == "__main__":
    app.run(debug=True)
