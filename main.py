"""
Simple YouTube transcription service
===================================

This FastAPI application exposes a single endpoint, `/transcribe`, that accepts
a JSON body with a `url` field referencing a publicly accessible YouTube video.
It will download the best available audio stream for that video using
`yt‑dlp` and then forward the audio data to OpenAI’s transcription API.  The
text transcript is returned as a JSON response.

Environment variables
---------------------

The service expects the following environment variables to be set:

* `OPENAI_API_KEY` – your OpenAI API key. Without this the service will
  refuse requests.
* `OPENAI_MODEL` (optional) – which transcription model to use. Defaults to
  `gpt-4o-mini-transcribe`.  See
  https://platform.openai.com/docs/guides/speech-to-text for available
  models and response formats.

Example usage with curl:

```
curl -X POST http://localhost:8000/transcribe \
  -H 'Content-Type: application/json' \
  -d '{"url": "https://www.youtube.com/watch?v=dQw4w9WgXcQ"}'
```

Deployment on Render
--------------------

1. Create a new repository in GitHub and push these files (`main.py` and
   `requirements.txt`).
2. On Render, create a **Web Service** from that repository.
3. Set the **Runtime** to **Python 3.10** (or compatible).
4. Use the following Build and Start commands:
   * **Build command:** `pip install -r requirements.txt`
   * **Start command:** `uvicorn yt_transcriber.main:app --host 0.0.0.0 --port $PORT`
5. Add `OPENAI_API_KEY` as an environment variable in Render’s “Environment”
   settings.  Optionally set `OPENAI_MODEL` if you wish to choose a
   different model.

The service will listen on the port assigned by Render (provided via
`$PORT`) and respond to transcription requests.
"""

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
import os
import tempfile
import yt_dlp
import openai
import logging


logger = logging.getLogger("yt_transcriber")

# Load the OpenAI API key from environment
OPENAI_API_KEY = os.environ.get("OPENAI_API_KEY")
if OPENAI_API_KEY:
    openai.api_key = OPENAI_API_KEY

# The transcription model to use (default to gpt-4o-mini-transcribe).  See
# https://platform.openai.com/docs/guides/speech-to-text for options.
OPENAI_MODEL = os.environ.get("OPENAI_MODEL", "gpt-4o-mini-transcribe")


class TranscribeRequest(BaseModel):
    """Request body for /transcribe endpoint."""
    url: str


app = FastAPI(title="YouTube Transcription Service",
              description="Download audio from YouTube and transcribe it using OpenAI.",
              version="0.1.0")


def download_audio(url: str, tmpdir: str) -> str:
    """
    Download the best audio stream from the given YouTube URL into the
    temporary directory `tmpdir`.  Returns the path to the downloaded file.

    yt‑dlp automatically selects an appropriate format and handles
    signature/cipher extraction.  We don't perform any post‑processing; the
    downloaded file is used directly.
    """
    # Use a simple template based on video id and extension.  The extension is
    # determined by yt‑dlp at runtime.
    outtmpl = os.path.join(tmpdir, "%(id)s.%(ext)s")
    ydl_opts = {
        "format": "bestaudio/best",
        "outtmpl": outtmpl,
        "quiet": True,
        "nocheckcertificate": True,
    }
    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        info = ydl.extract_info(url, download=True)
        # After downloading, look for any file in tmpdir; return the first
        # audio file found.  The filename may vary depending on format.
    for fname in os.listdir(tmpdir):
        if os.path.isfile(os.path.join(tmpdir, fname)):
            return os.path.join(tmpdir, fname)
    raise RuntimeError("No audio file found after download")


@app.post("/transcribe")
async def transcribe(req: TranscribeRequest):
    """
    Accepts a JSON payload containing a `url` field with a YouTube video URL.
    Downloads the audio and transcribes it using OpenAI's transcription API.
    Returns the transcription text on success.
    """
    if not req.url:
        raise HTTPException(status_code=400, detail="The 'url' field must be provided.")

    if not OPENAI_API_KEY:
        raise HTTPException(status_code=500, detail="OpenAI API key not configured.")

    # Create a temporary directory for the download and subsequent audio file
    with tempfile.TemporaryDirectory() as tmpdir:
        try:
            audio_path = download_audio(req.url, tmpdir)
        except Exception as e:
            logger.exception("Failed to download audio: %s", e)
            raise HTTPException(status_code=500, detail=f"Failed to download audio: {e}")

        try:
            with open(audio_path, "rb") as audio_file:
                # Note: The OpenAI API supports several models; we use
                # OPENAI_MODEL by default.  The response_format is set to 'text' so
                # that we directly get the transcript as plain text.
                transcript = openai.audio.transcriptions.create(
                    model=OPENAI_MODEL,
                    file=audio_file,
                    response_format="text",
                )
            # The returned object may be a simple string or have a 'text' attribute.
            text = transcript.text if hasattr(transcript, "text") else str(transcript)
            return {"text": text}
        except Exception as e:
            logger.exception("Failed to transcribe audio: %s", e)
            raise HTTPException(status_code=500, detail=f"Failed to transcribe audio: {e}")