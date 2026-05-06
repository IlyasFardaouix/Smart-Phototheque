from __future__ import annotations

import importlib
from pathlib import Path
from typing import Any
import shutil

import numpy as np
from PIL import Image

from phototheque.config import Settings


CANDIDATE_TAGS = [
    "agriculture",
    "champ",
    "irrigation",
    "eau",
    "foret",
    "peche",
    "bateau",
    "serre",
    "tracteur",
    "recolte",
    "animal",
    "paysage",
    "personne",
    "reunion",
    "bureau",
    "document",
    "texte",
    "logo",
    "batiment",
    "route",
    "ville",
    "campagne",
]


class AIEngines:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self._clip_processor: Any | None = None
        self._clip_model: Any | None = None
        self._clip_error: str | None = None

        self._ocr_error: str | None = None
        self._pytesseract: Any | None = None

        self._tf_model: Any | None = None
        self._tf_preprocess_input: Any | None = None
        self._embedding_error: str | None = None

    def _load_clip(self) -> None:
        if self._clip_model is not None or self._clip_error is not None:
            return
        try:
            from transformers import CLIPModel, CLIPProcessor

            self._clip_processor = CLIPProcessor.from_pretrained(self.settings.clip_model_name)
            self._clip_model = CLIPModel.from_pretrained(self.settings.clip_model_name)
        except Exception as exc:
            self._clip_error = str(exc)

    def _load_ocr(self) -> None:
        if self._pytesseract is not None or self._ocr_error is not None:
            return
        try:
            import pytesseract

            # On Windows, Tesseract is often installed outside PATH.
            if shutil.which("tesseract") is None:
                candidates = [
                    Path("C:/Program Files/Tesseract-OCR/tesseract.exe"),
                    Path("C:/Program Files (x86)/Tesseract-OCR/tesseract.exe"),
                    Path.home() / "AppData/Local/Programs/Tesseract-OCR/tesseract.exe",
                ]
                for exe in candidates:
                    if exe.exists():
                        pytesseract.pytesseract.tesseract_cmd = str(exe)
                        break

            self._pytesseract = pytesseract
        except Exception as exc:
            self._ocr_error = str(exc)

    def _load_embedding_model(self) -> None:
        if self._tf_model is not None or self._embedding_error is not None:
            return
        try:
            efficientnet = importlib.import_module("tensorflow.keras.applications.efficientnet")
            efficientnet_b7 = getattr(efficientnet, "EfficientNetB7")
            preprocess_input = getattr(efficientnet, "preprocess_input")

            self._tf_model = efficientnet_b7(include_top=False, weights="imagenet", pooling="avg")
            self._tf_preprocess_input = preprocess_input
        except Exception as exc:
            self._embedding_error = str(exc)

    def generate_tags_clip(self, image_path: Path, top_k: int = 6) -> list[str]:
        if not self.settings.clip_enabled:
            return []
        self._load_clip()
        if self._clip_model is None or self._clip_processor is None:
            return []

        try:
            image = Image.open(image_path).convert("RGB")
            inputs = self._clip_processor(
                text=[f"photo de {tag}" for tag in CANDIDATE_TAGS],
                images=image,
                return_tensors="pt",
                padding=True,
            )
            outputs = self._clip_model(**inputs)
            logits_per_image = outputs.logits_per_image
            probs = logits_per_image.softmax(dim=1).detach().cpu().numpy().ravel()
            top_indices = np.argsort(probs)[::-1][:top_k]
            return [CANDIDATE_TAGS[idx] for idx in top_indices]
        except Exception:
            return []

    def extract_ocr_text(self, image_path: Path) -> str:
        if not self.settings.ocr_enabled:
            return ""
        self._load_ocr()
        if self._pytesseract is None:
            return ""

        try:
            image = Image.open(image_path).convert("RGB")
            text = self._pytesseract.image_to_string(image, lang="fra+eng")
            return " ".join(text.split())
        except Exception:
            return ""

    def image_embedding(self, image_path: Path) -> list[float]:
        if not self.settings.embedding_enabled:
            return []
        self._load_embedding_model()
        if self._tf_model is None or self._tf_preprocess_input is None:
            return []

        try:
            image = Image.open(image_path).convert("RGB").resize((600, 600))
            arr = np.array(image, dtype=np.float32)
            arr = np.expand_dims(arr, axis=0)
            arr = self._tf_preprocess_input(arr)
            vector = self._tf_model.predict(arr, verbose=0)[0]
            vector = vector / (np.linalg.norm(vector) + 1e-10)
            return vector.astype(np.float32).tolist()
        except Exception:
            return []
