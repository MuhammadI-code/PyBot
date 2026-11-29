# PyBot — Coding Companion

PyBot is a conversational web application for answering programming, math, and general questions. It features a modern dark interface, suggested prompts, chat history saved locally, and responses powered by a Python backend.

## Features

- Python, HTML, CSS, JavaScript, Java, C++, and SCSS assistance
- Mathematical expression solving
- Responsive desktop and mobile interface
- Locally saved chat history
- Greeting and general conversation responses
- SQLite-backed question and answer database
- REST API for the web frontend

## Tech Stack

- Frontend: HTML, CSS, JavaScript
- Backend: Python `http.server`
- Database: SQLite

## Run locally

From this directory, run:

```powershell
python sys/server.py
```

Then open `http://127.0.0.1:8000/`.

## Deploy the API

Create a Render Web Service from this repository with `python sys/server.py` as the start command. After Render provides the service URL, set that URL in the `pybot-api-origin` meta tag in `index.html`, then redeploy the Netlify site.
