"""Build a student-only index from an explicit manifest on the remote host."""
from chunking import build_text_chunks
import gzip
import json
import re
import sys
from pathlib import Path
from xml.etree import ElementTree as ET
from zipfile import ZipFile


def slides(path):
    with ZipFile(path) as archive:
        root = ET.fromstring(archive.read("ppt/presentation.xml"))
        rels = ET.fromstring(archive.read("ppt/_rels/presentation.xml.rels"))
        targets = {r.get("Id"): r.get("Target") for r in rels}
        for entry in root.findall("./{*}sldIdLst/{*}sldId"):
            rel = entry.get("{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id")
            name = targets[rel]
            xml = ET.fromstring(archive.read(name[1:] if name.startswith("/") else "ppt/" + name))
            yield "\n".join(
                "".join(t.text or "" for t in p.findall(".//{*}t")) for p in xml.findall(".//{*}p")
            )


def pages(path):
    if path.suffix == ".pptx":
        yield from slides(path)
    else:
        import pypdfium2 as pdfium
        with pdfium.PdfDocument(path) as pdf:
            for page in pdf:
                try:
                    yield page.get_textpage().get_text_bounded()
                finally:
                    page.close()


def paragraphs(path):
    with ZipFile(path) as archive:
        root = ET.fromstring(archive.read("word/document.xml"))
        for p in root.findall(".//{*}p"):
            text = "".join(e.text or "" for e in p.findall(".//{*}t")).strip()
            if text:
                yield text


ROOT = Path(__file__).parent
FORBIDDEN = re.compile(r"考试|试卷|期末|期中|成绩|记分|名单|答案|解答|学生提交|exam|grades?|answer", re.I)


def approved():
    for item in (ROOT / "sources.txt").read_text(encoding="utf8").splitlines():
        parts = item.split("/")
        if (len(parts) != 2 or parts[0] not in ("课件", "教材", "题库", "辅助材料")
                or parts[1].startswith((".", "~")) or FORBIDDEN.search(item)
                or Path(item).suffix not in (".docx", ".pdf", ".pptx", ".txt", ".md")):
            raise ValueError("清单中有不允许导入的资料")
        yield parts


def build(folder, materials):
    records = []
    for category, name in approved():
        path = folder / name if category == "课件" else materials / category / name
        if path.is_symlink() or path.parent.is_symlink():
            raise ValueError("资料目录和文件不可使用符号链接")
        label = path.stem
        match = re.match(r"2026-OS-CH-(\d+)-(.+)", label)
        if match:
            label = f"第 {match[1]} 章 · {match[2]}"
        unit = "页"
        if path.suffix == ".docx":
            raw_units = paragraphs(path)
            unit = "段"
        elif path.suffix in (".txt", ".md"):
            raw_units = path.read_text(encoding="utf8").split("\n\n")
            unit = "段"
        else:
            raw_units = pages(path)
        before = len(records)
        for number, raw in enumerate(raw_units, 1):
            if category == "题库" and re.search(r"参考答案|标准答案|答案[：:]|^\s*解答[：:]|评分标准", raw):
                raise ValueError(f"{name} 第 {number} {unit}需检查，请先移出清单")
            value = "\n".join(re.sub(r"[ \t]+", " ", s).strip() for s in raw.splitlines()).strip()
            if len(value) < 4:
                continue
            marker = f"【第{number}页】\n" if unit == "页" else ""
            for chunk in build_text_chunks(marker + value, 720, 90):
                records.append(dict(category=category, chapter=label, page=number, unit=unit,
                                    text=chunk.removeprefix(marker), file=name))
        print(name, len(records) - before, "chunks", file=sys.stderr)
        if before == len(records):
            raise ValueError(f"未提取到正文，请检查是否需要 OCR: {name}")
    return add_guides(records)


def public_pages():
    """Keep page numbers aligned with the distributed slides, including image-only pages."""
    records = []
    with gzip.open(ROOT / "lecture_text.json.gz", "rt", encoding="utf8") as source:
        chapters = json.load(source)
    for title, slides in chapters.items():
        for number, text in enumerate(slides, 1):
            if len(text.strip()) < 4:
                continue
            for chunk in build_text_chunks(text, 720, 90):
                records.append(dict(category="课件", chapter=title, page=number,
                                    unit="页", text=chunk, file=title + ".pptx"))
    return add_guides(records)


def add_guides(records):
    for row in (ROOT / "reading.tsv").read_text(encoding="utf8").splitlines():
        school, lang, url, keywords, guide = row.split("\t")
        if not url.startswith("https://"):
            raise ValueError("无效的导读链接")
        records.append(dict(category="高校导读", chapter=school, page=None, unit="", file=lang,
                            url=url, text=keywords + "。\n" + guide))
    return records


if __name__ == "__main__":
    records = build(Path(sys.argv[1]), Path(sys.argv[2]))
    archive = Path(sys.argv[2]) / "教材" / "补充教材.tar.gz"
    if archive.is_file():
        from books import from_archive
        records.extend(from_archive(archive))
    from textbooks import extend_textbooks
    extend_textbooks(records, archive.with_name("扩展教材.json.gz"))
    json.dump(records, sys.stdout, ensure_ascii=False)
