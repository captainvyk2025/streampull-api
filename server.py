from flask import Flask, request, jsonify
import yt_dlp
import os

app = Flask(__name__)

# Quality format map
FORMAT_MAP = {
    "best":  "bestvideo+bestaudio/best",
    "1080":  "bestvideo[height<=1080]+bestaudio/best",
    "720":   "bestvideo[height<=720]+bestaudio/best",
    "480":   "bestvideo[height<=480]+bestaudio/best",
    "360":   "bestvideo[height<=360]+bestaudio/best",
    "audio": "bestaudio/best",
}

@app.route("/info", methods=["GET"])
def get_info():
    """
    Returns direct download URL for a given video URL + quality.
    Query params:
      url     = video URL (required)
      quality = best | 1080 | 720 | 480 | 360 | audio  (default: best)
    """
    url     = request.args.get("url", "").strip()
    quality = request.args.get("quality", "best").strip().lower()

    if not url:
        return jsonify({"error": "Missing url parameter"}), 400

    fmt = FORMAT_MAP.get(quality, FORMAT_MAP["best"])

    ydl_opts = {
        "format":          fmt,
        "quiet":           True,
        "no_warnings":     True,
        "noplaylist":      True,
        "skip_download":   True,
        # Rotate cookies / user-agent to reduce rate limiting
        "http_headers": {
            "User-Agent": (
                "Mozilla/5.0 (Linux; Android 10; Pixel 4) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/120.0.0.0 Mobile Safari/537.36"
            )
        },
    }

    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=False)

        # For merged formats yt-dlp returns a single url
        direct_url = info.get("url") or info.get("webpage_url")

        # If it's a merged format, grab the best individual stream URL
        if not direct_url and "requested_formats" in info:
            # Return the video stream URL (will contain audio if muxed)
            direct_url = info["requested_formats"][0].get("url")

        if not direct_url:
            return jsonify({"error": "Could not extract direct URL"}), 404

        return jsonify({
            "url":      direct_url,
            "title":    info.get("title", ""),
            "ext":      info.get("ext", "mp4"),
            "filesize": info.get("filesize") or info.get("filesize_approx"),
        })

    except yt_dlp.utils.DownloadError as e:
        return jsonify({"error": str(e)}), 422
    except Exception as e:
        return jsonify({"error": f"Internal error: {str(e)}"}), 500


@app.route("/health", methods=["GET"])
def health():
    return jsonify({"status": "ok"})


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)
