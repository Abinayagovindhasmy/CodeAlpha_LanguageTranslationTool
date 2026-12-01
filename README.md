# Language Translation Tool

A small Flask web application that translates text through a LibreTranslate server. The browser talks to Flask, and Flask talks to LibreTranslate, so an optional API key stays on the server instead of being sent to the page.

## Project files

```text
translation-tool/
|-- app.py
|-- requirements.txt
|-- .env.example
|-- README.md
|-- test_app.py
|-- templates/
|   `-- index.html
`-- static/
    |-- app.js
    `-- styles.css
```

## Requirements

- Python 3.9 or newer
- Internet access to reach the configured LibreTranslate server
- An API key for the default hosted server, or access to a compatible server that does not require one

## Install and run on Windows

Open PowerShell in this project folder and run:

```powershell
py -m venv .venv
.venv\Scripts\Activate.ps1
py -m pip install -r requirements.txt
Copy-Item .env.example .env
```

Open `.env` and set `LIBRETRANSLATE_URL` to the base URL of your LibreTranslate server. The default hosted server, `libretranslate.com`, requires an API key; obtain one at <https://portal.libretranslate.com> and add it to `LIBRETRANSLATE_API_KEY`. The app adds `/translate` to the base URL automatically. If you have a compatible server that does not require a key, you can leave the key blank.

The app loads the supported languages and translation directions from the configured server. At the time this project was checked, `libretranslate.com/languages` did not list Tamil (`ta`), so English-to-Tamil and Tamil-to-English require a different LibreTranslate server with Tamil models enabled. The app will not show or simulate a language pair that the configured server does not support.

For example:

```dotenv
LIBRETRANSLATE_URL=https://libretranslate.com
LIBRETRANSLATE_API_KEY=your_api_key_here
```

Start the app:

```powershell
py app.py
```

Open <http://127.0.0.1:5000> in your browser. Stop the local server with `Ctrl+C`.

If PowerShell blocks virtual-environment activation, run the activation script from Command Prompt instead (`.venv\Scripts\activate.bat`), then install and start the app using the same `py` commands.

## Configure a different API server

Set `LIBRETRANSLATE_URL` in `.env` to the base address of another compatible LibreTranslate instance, for example `https://translation.example.com`. Do not include `/translate` at the end; the app adds that API path. Hosted instances can have their own usage limits, language availability, and API-key requirements. The default `libretranslate.com` endpoint returns an API-key error until you configure a key. Keep API keys in `.env`, never in `static/app.js` or `templates/index.html`.

The `.env` file is for local configuration and should not be committed or shared. The app reads it on startup. You can also set these environment variables directly instead of using `.env`.

## Run the tests

With the virtual environment active, run:

```powershell
py -m unittest discover -v
```

The tests mock the translation service, so they check request handling and error responses without requiring a live API key or internet connection.

## Supported languages

English (`en`), Tamil (`ta`), Hindi (`hi`), French (`fr`), German (`de`), Spanish (`es`), and Japanese (`ja`). The configured LibreTranslate server must support the selected language pair.
