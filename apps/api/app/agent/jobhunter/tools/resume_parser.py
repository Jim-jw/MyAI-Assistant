
from pathlib import Path

import fitz
from docx import Document


SUPPORTED_EXTENSIONS = {
    ".pdf",
    ".docx",
    ".txt"
}


def extract_resume_text(file_path: str) -> str:
    path = Path(file_path)

    extension = path.suffix.lower()

    if extension not in SUPPORTED_EXTENSIONS:
        raise ValueError("不支持的简历格式")

    if extension == ".pdf":
        return extract_pdf(path)

    if extension == ".docx":
        return extract_docx(path)

    if extension == ".txt":
        return extract_txt(path)

    raise ValueError("无法解析简历")


def extract_pdf(path: Path) -> str:
    text_parts = []

    with fitz.open(str(path)) as pdf:
        if pdf.is_encrypted:
            raise ValueError("暂不支持加密 PDF")

        for page in pdf:
            text_parts.append(page.get_text("text"))

    return "\n".join(text_parts)


def extract_docx(path: Path) -> str:
    document = Document(str(path))

    paragraphs = [
        paragraph.text
        for paragraph in document.paragraphs
        if paragraph.text.strip()
    ]

    for table in document.tables:
        for row in table.rows:
            paragraphs.append(
                " | ".join(
                    cell.text.strip()
                    for cell in row.cells
                )
            )

    return "\n".join(paragraphs)


def extract_txt(path: Path) -> str:
    for encoding in ("utf-8", "gb18030"):
        try:
            return path.read_text(encoding=encoding)
        except UnicodeDecodeError:
            continue

    raise ValueError("TXT 文件编码无法识别")
