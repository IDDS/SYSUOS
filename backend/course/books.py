"""Index named public textbook chapters for private course retrieval."""
import json
import re
import sys
from pathlib import Path

from bs4 import BeautifulSoup
from index import pages
from chunking import build_text_chunks


def textbook_records(folder):
    for path in sorted(folder.iterdir()):
        if path.is_symlink():
            raise ValueError("教材不可使用符号链接")
        if path.name == "xv6-riscv-2025.pdf":
            name = "MIT xv6 · RISC-V 第 5 版"
            url = "https://pdos.csail.mit.edu/6.1810/2025/xv6/book-riscv-rev5.pdf"
        elif re.fullmatch(r"ostep-[a-z0-9-]+\.pdf", path.name):
            name = "OSTEP · 操作系统导论"
            url = "https://pages.cs.wisc.edu/~remzi/OSTEP/" + path.name[6:]
        elif re.fullmatch(r"rcore-chapter[0-9]+_[a-zA-Z0-9_-]+\.html",path.name):
            if re.search("answer|exercise", path.name):
                continue
            name = "rCore · Rust 操作系统教程 v3"
            url = "https://rcore-os.cn/rCore-Tutorial-Book-v3/" + path.name[6:].replace("_","/",1)
            main = BeautifulSoup(path.read_bytes(), "html.parser", from_encoding="utf-8").select_one('article[role=main]')
            if main is None or not main.h1:
                raise ValueError(path.name)
            for node in main.select("script,style,nav,.headerlink,.copybtn"):
                node.decompose()
            title = path.name.split("_")[0][6:] + " · " + main.h1.get_text(strip=True)
            for i, text in enumerate(build_text_chunks(main.get_text(" ", strip=True), 620, 60), 1):
                yield dict(file=title, category="教材", chapter=name, page=i,
                           unit="片段", url=url, text=text)
            continue
        else:
            continue
        for number, text in enumerate(pages(path),1):
            for part in build_text_chunks(text,620,60):
                yield dict(file=path.name, category="教材", chapter=name, page=number, unit="页",
                           url=f"{url}#page={number}", text=part)


def from_archive(archive):
    import tarfile
    import tempfile
    with tempfile.TemporaryDirectory() as temp:
        with tarfile.open(archive) as bundle:
            bundle.extractall(temp, filter="data")
        yield from textbook_records(Path(temp) / "books")


if __name__ == "__main__":
    extra = list(textbook_records(Path(sys.argv[1])))
    print("Extra book chunks",len(extra),file=sys.stderr)
    if len({x["chapter"] for x in extra}) != 3:
        raise ValueError("缺少教材")
    json.dump(extra,sys.stdout,ensure_ascii=False)
