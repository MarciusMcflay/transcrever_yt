# YouTube Transcriber Service

This repository provides a simple web service built with **FastAPI** that
downloads the audio track of a YouTube video and transcribes it using
OpenAI’s speech‑to‑text API.  It is intended for deployment on platforms such
as **Render** but can be run locally for development and testing.

## Features

* Download the best available audio stream from a YouTube video via
  [yt‑dlp](https://github.com/yt-dlp/yt-dlp).
* Forward the audio to OpenAI’s transcription endpoint and return the
  transcript as plain text.
* Minimal FastAPI application exposing a single POST endpoint at `/transcribe`.

## Usage

### Local development

1. Install Python 3.9+ and create a virtual environment:

   ```bash
   python3 -m venv venv
   source venv/bin/activate
   pip install -r requirements.txt
   ```

2. Set your OpenAI API key in the environment:

   ```bash
   export OPENAI_API_KEY=sk-...your-key...
   # Optionally choose a model:
   export OPENAI_MODEL=gpt-4o-mini-transcribe
   ```

3. Start the server:

   ```bash
   uvicorn yt_transcriber.main:app --reload --host 0.0.0.0 --port 8000
   ```

4. Send a request via `curl` or your preferred HTTP client:

   ```bash
   curl -X POST http://localhost:8000/transcribe \
     -H 'Content-Type: application/json' \
     -d '{"url": "https://www.youtube.com/watch?v=dQw4w9WgXcQ"}'
   ```

### Deploying to Render

1. Create a new GitHub repository and commit the contents of this directory.

2. On Render, create a new **Web Service** and connect it to your GitHub
   repository.

3. In the *Environment* tab, add the following environment variables:

   * `OPENAI_API_KEY` – your secret key from the OpenAI dashboard.
   * `OPENAI_MODEL` – (optional) the model you want to use for transcription,
     e.g. `gpt-4o-transcribe` or `gpt-4o-mini-transcribe`.  Defaults to
     `gpt-4o-mini-transcribe` if omitted.

4. Configure the build and start commands:

   * **Build command:** `pip install -r requirements.txt`
   * **Start command:** `uvicorn yt_transcriber.main:app --host 0.0.0.0 --port $PORT`

5. Deploy the service.  Render will assign a public URL; you can send POST
   requests to `<your-service-url>/transcribe` with a JSON body containing
   the YouTube video `url` to receive a transcript.

## Caveats

* The OpenAI Audio API currently imposes a 25 MB limit on the uploaded
  audio file【68468899176956†L195-L199】.  Long videos or high‑bitrate audio may exceed
  this limit; consider clipping or downsampling before transcription.
* Downloading videos from YouTube must comply with the platform’s terms of
  service.  Use this service only with content you have the right to process.

## License

This project is provided under the MIT License.  See the `LICENSE` file for
details.