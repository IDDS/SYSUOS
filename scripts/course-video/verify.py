"""Check the finished course media on a remote build host, from the project root."""
from collections import Counter
import json
from pathlib import Path
import re
import subprocess
import zipfile

from PIL import Image
from lesson import CHAPTERS, LINES, display_line
from series import stories

DATA = Path("frontend/src/features/course")
MEDIA = Path("frontend/course-public/lessons")


def seconds(value):
    h, m, s = value.split(":")
    # WebVTT timestamps and chapter markers both use millisecond precision.
    return round(int(h) * 3600 + int(m) * 60 + float(s), 3)


def check_lesson(video, scripts):
    key = video["id"]
    movie = MEDIA / (key + ".mp4")
    with Image.open(movie.with_suffix(".webp")) as image:
        image.verify()
    streams = json.loads(subprocess.check_output([
        "ffprobe", "-v", "error", "-show_streams", "-of", "json", movie]))["streams"]
    assert {s["codec_name"] for s in streams} == {"h264", "aac"}, key
    assert all(abs(float(s["duration"]) - video["duration"]) < .2 for s in streams), key
    vtt = movie.with_suffix(".vtt").read_text().strip().split("\n\n")
    assert vtt[0] == "WEBVTT", key
    cues = [row.splitlines() for row in vtt[1:]]
    times = [tuple(map(seconds, row[0].split(" --> "))) for row in cues]
    assert times[0][0] == 0 and abs(times[-1][1] - video["duration"]) < .01, key
    assert all(a < b for a, b in times), key
    assert all(a[1] == b[0] for a, b in zip(times, times[1:])), key
    if key == "fault":
        lines = [display_line(line) for line in LINES]
        sections = CHAPTERS
    else:
        story = scripts[key]
        assert all(video[k] == story[k] for k in ("title", "number", "topic", "question")), key
        lines = [step[2] for step in story["steps"]]
        sections = [(story.get('stride',2)*i, title) for i, title in enumerate(story["sections"])]
    assert [row[1:] for row in cues] == [[line] for line in lines], key
    assert video["chapters"] == [dict(time=times[i][0], title=t) for i, t in sections], key
    decoded = subprocess.run(["ffmpeg", "-nostdin", "-threads", "2", "-xerror", "-i", movie,
                              "-af", "volumedetect", "-f", "null", "-"], capture_output=True, check=True)
    mean = re.search(rb"mean_volume: ([-\d.]+)", decoded.stderr)
    assert mean and float(mean[1]) > -45, key
    return len(cues)


def main():
    rows = json.loads((DATA / "lessons.json").read_text())
    scripts = stories()
    assert Counter(v["number"] for v in rows) == {n: 10 + {1:5, 4:1, 5:1, 7:11, 8:2, 9:2, 10:2, 11:2, 12:2, 13:2, 14:2, 15:3, 16:2}.get(n,0) for n in range(1,17)}
    assert {v["id"] for v in rows} == set(scripts) | {"fault"} == set(json.loads((DATA / "cases.json").read_text()))
    units = {}
    for v in rows:
        assert v["slide"].startswith(f"第 {v['number']} 章 · "), v["id"]
        units.setdefault(v["slide"], v["id"])
    assert len(units) == 18
    assert list(units.values()) == [e["key"] for e in json.loads((DATA / "extensions.json").read_text())]
    for name in ["course","deep","memory","storage","files","systems"] + ["unit-" + key for key in units.values()]:
        with zipfile.ZipFile(MEDIA / (name + ".pptx")) as deck:
            assert deck.testzip() is None, name
            assert "ppt/presentation.xml" in deck.namelist(), name
    cues = sum(check_lesson(row, scripts) for row in rows)
    print(f"PASS {len(rows)} videos, {cues} captions, {len(units)} units and combined presentation")


if __name__ == "__main__":
    main()
