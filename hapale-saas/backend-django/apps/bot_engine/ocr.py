"""OCR and text extraction utilities for the RAG knowledge base.

Supports:
- Images: JPG, PNG, BMP, TIFF, WEBP → Tesseract OCR
- PDFs: text-based PDFs via pdfplumber, scanned PDFs via OCR
- Plain text: TXT, MD, CSV
"""
import io
import logging
import tempfile
import os

logger = logging.getLogger(__name__)

SUPPORTED_IMAGE_TYPES = {"image/jpeg", "image/png", "image/bmp", "image/tiff", "image/webp"}
SUPPORTED_PDF_TYPES = {"application/pdf"}
SUPPORTED_TEXT_TYPES = {"text/plain", "text/markdown", "text/csv"}


def extract_text_from_image(file_content: bytes, filename: str = "") -> str:
    """Extract text from an image using Tesseract OCR."""
    try:
        import pytesseract
        from PIL import Image

        image = Image.open(io.BytesIO(file_content))

        # Auto-orient based on EXIF
        try:
            from PIL import ImageOps
            image = ImageOps.exif_transpose(image)
        except Exception:
            pass

        # Convert to RGB if needed
        if image.mode not in ("L", "RGB"):
            image = image.convert("RGB")

        # Try Persian + English, fallback to English only
        try:
            text = pytesseract.image_to_string(image, lang="fas+eng")
        except Exception:
            try:
                text = pytesseract.image_to_string(image, lang="eng")
            except Exception:
                text = pytesseract.image_to_string(image)

        return text.strip()
    except ImportError:
        logger.error("pytesseract or Pillow not installed")
        return ""
    except Exception as e:
        logger.error(f"OCR failed for image {filename}: {e}")
        return ""


def extract_text_from_pdf(file_content: bytes, filename: str = "") -> str:
    """Extract text from a PDF. Tries text extraction first, then OCR for scanned pages."""
    try:
        import pdfplumber

        text_parts = []
        with pdfplumber.open(io.BytesIO(file_content)) as pdf:
            for i, page in enumerate(pdf.pages):
                page_text = page.extract_text() or ""

                # If very little text, page might be scanned — try OCR
                if len(page_text.strip()) < 50:
                    try:
                        ocr_text = _ocr_pdf_page(page)
                        if ocr_text and len(ocr_text) > len(page_text.strip()):
                            page_text = ocr_text
                    except Exception as e:
                        logger.warning(f"OCR fallback failed for page {i+1} of {filename}: {e}")

                if page_text.strip():
                    text_parts.append(page_text.strip())

        return "\n\n".join(text_parts)
    except ImportError:
        logger.error("pdfplumber not installed")
        return ""
    except Exception as e:
        logger.error(f"PDF extraction failed for {filename}: {e}")
        return ""


def _ocr_pdf_page(page) -> str:
    """OCR a single pdfplumber page by rendering it to an image first."""
    try:
        import pytesseract
        from PIL import Image

        # Render page to image at 300 DPI
        img = page.to_image(resolution=300)
        pil_image = img.original

        if pil_image.mode not in ("L", "RGB"):
            pil_image = pil_image.convert("RGB")

        try:
            text = pytesseract.image_to_string(pil_image, lang="fas+eng")
        except Exception:
            try:
                text = pytesseract.image_to_string(pil_image, lang="eng")
            except Exception:
                text = pytesseract.image_to_string(pil_image)

        return text.strip()
    except Exception as e:
        logger.error(f"PDF page OCR failed: {e}")
        return ""


def extract_text_from_file(file_content: bytes, filename: str, mime_type: str = "") -> str:
    """Route to the appropriate text extractor based on file type.

    Args:
        file_content: Raw file bytes.
        filename: Original filename (used for logging).
        mime_type: MIME type string (optional, auto-detected from extension if empty).

    Returns:
        Extracted text content, or empty string on failure.
    """
    ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""

    # Detect from extension if mime_type not provided
    if not mime_type:
        mime_map = {
            "jpg": "image/jpeg", "jpeg": "image/jpeg", "png": "image/png",
            "bmp": "image/bmp", "tiff": "image/tiff", "tif": "image/tiff",
            "webp": "image/webp",
            "pdf": "application/pdf",
            "txt": "text/plain", "md": "text/markdown", "csv": "text/csv",
        }
        mime_type = mime_map.get(ext, "")

    # Image → OCR
    if mime_type in SUPPORTED_IMAGE_TYPES or ext in ("jpg", "jpeg", "png", "bmp", "tiff", "tif", "webp"):
        return extract_text_from_image(file_content, filename)

    # PDF → pdfplumber + OCR fallback
    if mime_type in SUPPORTED_PDF_TYPES or ext == "pdf":
        return extract_text_from_pdf(file_content, filename)

    # Plain text
    if mime_type in SUPPORTED_TEXT_TYPES or ext in ("txt", "md", "csv"):
        try:
            return file_content.decode("utf-8", errors="replace").strip()
        except Exception:
            return file_content.decode("latin-1", errors="replace").strip()

    logger.warning(f"Unsupported file type: {mime_type} ({filename})")
    return ""
