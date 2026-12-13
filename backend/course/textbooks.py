"""Build the textbook part of the course index from reviewed local sources."""
import gzip
import json
from collections import Counter
from pathlib import Path

from chunking import build_text_chunks


def extend_textbooks(records, archive):
    catalog = json.loads(Path(__file__).with_name("textbooks.json").read_text(encoding="utf8"))
    if archive.is_symlink() or archive.parent.is_symlink():
        raise ValueError("教材归档不可使用符号链接")
    if archive.is_file():
        with gzip.open(archive, "rt", encoding="utf8") as data:
            sections = json.load(data)
        for section in sections:
            entry = catalog[section["key"]]
            if not section["url"].startswith(("https://github.com/", "https://greenteapress.com/")):
                raise ValueError("请核对教材来源")
            page = section["page"]
            for number, part in enumerate(build_text_chunks(section["text"], 620, 60), 1):
                records.append(dict(category="教材", chapter=entry["title"], file=section["file"],
                                    url=section["url"], text=part, page=page or number,
                                    unit="页" if page else "片段"))

    counts = Counter(row["chapter"] for row in records if row["category"] == "教材")
    for entry in catalog.values():
        chapter = entry.get("chapter", entry["title"])
        if not counts[chapter]:
            continue
        text = (f"《{entry['title']}》\n作者或编写团队　{entry['authors']}\n"
                f"{entry['overview']}\n收录范围　{entry['coverage']}\n{entry['rights']}")
        records.append(dict(category="教材", chapter=chapter, file="书目信息", page=None, unit="",
                            url=entry["url"], text=text, book={**entry, "chunks": counts[chapter]}))
