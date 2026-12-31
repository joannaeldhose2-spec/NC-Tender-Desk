"""Turn an uploaded file into text sections: (location, text, is_table)."""

import base64
import os
import re
from io import BytesIO

import pandas as pd
import pypdfium2 as pdfium
from docx import Document
from dotenv import load_dotenv
from openai import OpenAI
from PIL import Image, ImageOps, ImageSequence
from pypdf import PdfReader

IMAGE_TYPES = {"png", "jpg", "jpeg", "webp", "bmp", "tif", "tiff"}
SUPPORTED_TYPES = ["pdf", "docx", "xlsx", "xls", "csv", "txt"] + sorted(IMAGE_TYPES)


def read_image(image):
    """Ask a Groq vision model to transcribe one page or photo."""
    load_dotenv()

    api_key = os.getenv("GROQ_API_KEY")
    if not api_key:
        raise ValueError("Groq API key not found in .env")

    image = ImageOps.exif_transpose(image).convert("RGB")
    image.thumbnail((2000, 2000))
    buffer = BytesIO()
    image.save(buffer, format="JPEG", quality=85)
    encoded = base64.b64encode(buffer.getvalue()).decode()

    client = OpenAI(
        api_key=api_key,
        base_url="https://api.groq.com/openai/v1",
        max_retries=5
    )

    response = client.chat.completions.create(
        model=os.getenv("GROQ_VISION_MODEL", "qwen/qwen3.8-27b"),
        temperature=0,
        max_completion_tokens=900,
        reasoning_effort="none",
        messages=[{
            "role": "user",
            "content": [
                {"type": "text", "text": (
                    "Transcribe all text in this document image, including "
                    "handwriting. Keep each table row on one line. Do not "
                    "summarise or guess. Write [unclear] for anything you "
                    "cannot read. If there is no text, reply with nothing."
                )},
                {"type": "image_url", "image_url": {
                    "url": "data:image/jpeg;base64," + encoded
                }}
            ]
        }]
    )

    choice = response.choices[0]
    if choice.finish_reason == "length":
        raise ValueError("A page was too long to read completely.")

    text = choice.message.content or ""
    return re.sub(r"<think>.*?</think>", "", text, flags=re.S).strip()


def read_pdf(data):
    reader = PdfReader(BytesIO(data))
    rendered = None

    for index, page in enumerate(reader.pages):
        text = page.extract_text() or ""

        # Little or no text means a scanned or handwritten page
        if len(text.strip()) < 30:
            rendered = rendered or pdfium.PdfDocument(data)
            text = read_image(rendered[index].render(scale=2).to_pil())

        yield index + 1, text, False


def read_word(data):
    document = Document(BytesIO(data))
    lines = [p.text for p in document.paragraphs]

    for table in document.tables:
        for row in table.rows:
            lines.append(" | ".join(cell.text.strip() for cell in row.cells))

    yield "Document", "\n".join(lines), False


def table_sections(name, frame, max_words=80):
    """Group rows into small blocks, repeating the header row in each."""
    rows = []
    for number, values in enumerate(frame.fillna("").values.tolist(), start=1):
        cells = [str(value).strip() for value in values]
        if any(cells):
            rows.append((number, cells))

    if not rows:
        return

    header = next(
        (" | ".join(c) for _, c in rows if sum(map(bool, c)) >= 3),
        ""
    )

    block, first, last = [], None, None

    for number, cells in rows:
        line = " | ".join(cells)

        if block and len(" ".join(block + [line]).split()) > max_words:
            yield f"{name}, rows {first}-{last}", "\n".join(block), True
            block = []

        if not block:
            first = number
            if header and line != header:
                block.append(header)

        block.append(line)
        last = number

    yield f"{name}, rows {first}-{last}", "\n".join(block), True


def extract_sections(file_name, data):
    extension = file_name.rsplit(".", 1)[-1].lower()

    if extension == "pdf":
        yield from read_pdf(data)

    elif extension == "docx":
        yield from read_word(data)

    elif extension in ("xlsx", "xls"):
        sheets = pd.read_excel(
            BytesIO(data), sheet_name=None, header=None, dtype=object
        )
        for sheet_name, frame in sheets.items():
            yield from table_sections(f"Sheet {sheet_name}", frame)

    elif extension == "csv":
        frame = pd.read_csv(
            BytesIO(data), header=None, dtype=str,
            sep=None, engine="python", encoding="utf-8-sig"
        )
        yield from table_sections("CSV", frame)

    elif extension == "txt":
        yield "Text", data.decode("utf-8-sig", errors="replace"), False

    elif extension in IMAGE_TYPES:
        image = Image.open(BytesIO(data))
        for number, frame in enumerate(ImageSequence.Iterator(image), start=1):
            yield number, read_image(frame.copy()), False

    else:
        raise ValueError(f"Unsupported file type: .{extension}")