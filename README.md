# PDF Font Highlighter

Desktop app for inspecting which fonts are used in PDF text spans.

The app renders PDF pages as one continuous scrollable strip and draws colored
overlays above each text span. Every font gets a stable color, and the legend on
the right lets you hide or show individual fonts.

![PDF Font Highlighter screenshot](screenshot.png)

## Run on macOS

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m pdf_font_highlighter
```

You can open a PDF with `Cmd+O` or drag a PDF file into the app window.

## Run on Windows

Install Python 3.11+ from [python.org](https://www.python.org/downloads/windows/).
During installation, enable `Add python.exe to PATH`.

Open PowerShell in the project folder and run:

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pdf_font_highlighter
```

You can open a PDF from the app window. On Windows the open shortcut is `Ctrl+O`.

## Controls

- `Open PDF`: choose a PDF file.
- Mouse wheel / two-finger trackpad scroll: move through the continuous page strip.
- `Previous` / `Next`: jump to the previous or next page.
- `Down` / `PageDown`: jump to the next page.
- `Up` / `PageUp`: jump to the previous page.
- Page number field: jump to a page.
- `Zoom In` / `Zoom Out` / `Reset Zoom`: change page scale.
- Right legend: toggle highlights for fonts on the focused page.
- `Fonts in document`: shows every font and the pages where it appears.
- Hover over a highlighted block to see the font name, size, and text preview.

## Build a macOS `.app` Bundle

For a local macOS app bundle, install PyInstaller and build from the project
root:

```bash
.venv/bin/python -m pip install pyinstaller
.venv/bin/pyinstaller --windowed --name "PDF Font Highlighter" \
  --icon assets/app_icon.icns \
  pdf_font_highlighter/app.py
```

The app bundle will be created under `dist/PDF Font Highlighter.app`.

## Build a Windows `.exe`

PyInstaller builds for the current operating system. To create a Windows
executable, run this on Windows from the project folder:

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pip install pyinstaller
.\.venv\Scripts\pyinstaller.exe --onefile --windowed --name "PDF Font Highlighter" `
  --icon assets\app_icon.ico `
  pdf_font_highlighter\app.py
```

The executable will be created at `dist\PDF Font Highlighter.exe`.
