# Smart Phototheque

An intelligent photo library with automated ingestion, deduplication, metadata extraction, semantic tagging, OCR, visual embeddings, and a Streamlit search UI.

## Features

- Automatic image ingestion
- Duplicate detection (SHA-256)
- EXIF and file system metadata extraction
- Semantic tags with CLIP
- OCR with Tesseract (pytesseract)
- Visual embeddings with EfficientNetB7
- SQLite storage
- Streamlit UI for text and visual search

## Image folder

Place all images here:

`data/images/`

Only small sample images are tracked in the repo under:

`data/images/samples/`

The rest of `data/images/` is ignored to keep the repository lightweight.

Subfolders are supported and scanned automatically, for example:

- `data/images/events/`
- `data/images/field/`
- `data/images/campaigns/`

## Add your own dataset

1) Put your images under `data/images/` (any subfolders are fine).
2) Run the indexer:

```powershell
python scripts/index_images.py
```

Optional: point to a different folder:

```powershell
$env:PHOTOTHEQUE_IMAGES_DIR="D:\\path\\to\\images"
python scripts/index_images.py
```

## Installation

```powershell
python -m venv .venv
\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

## OCR prerequisite (Tesseract)

- Install Tesseract OCR on Windows
- Add the path to tesseract.exe to your system PATH

Optional: disable OCR if not needed:

```powershell
$env:PHOTOTHEQUE_OCR_ENABLED="false"
```

## Run

### Streamlit app

```powershell
streamlit run app.py
```

### Command line indexing

```powershell
python scripts/index_images.py
```

## Environment variables

- `PHOTOTHEQUE_IMAGES_DIR`: image folder path (default: `data/images`)
- `PHOTOTHEQUE_DB_PATH`: SQLite path (default: `data/db/phototheque.db`)
- `PHOTOTHEQUE_CLIP_ENABLED`: `true/false`
- `PHOTOTHEQUE_OCR_ENABLED`: `true/false`
- `PHOTOTHEQUE_EMBEDDING_ENABLED`: `true/false`
- `PHOTOTHEQUE_CLIP_MODEL`: CLIP model name (default: `openai/clip-vit-base-patch32`)

## Search capabilities

- Text search: filename, CLIP tags, OCR, EXIF
- Visual search: upload a query image and get cosine similarity scores

## Project structure

```text
smart-phototheque/
  app.py
  requirements.txt
  README.md
  data/
    images/
    db/
  scripts/
    init_db.py
    index_images.py
  phototheque/
    config.py
    db.py
    models.py
    pipeline/
      ai.py
      dedup.py
      metadata.py
      indexer.py
    search/
      engine.py
```
