"""Turn a chat message (Thai / English / Russian, markdown) into short lines worth hearing."""
import re

HEAD, ASK = 230, 300  # characters read from the start / from the questions
SKIP = re.compile(r"^\s*(🤖|📝|\||```|https?://|Sources?:|แหล่งข้อมูล)")
EMOJI = re.compile("[\U0001F000-\U0001FAFF\u2600-\u27BF\u2B00-\u2BFF\u2190-\u21FF\uFE0F\u200D\u2300-\u23FF\u2139]")


def clean(line):
    line = re.sub(r"\[([^\]]+)\]\((?:https?:|/|#)[^)]*\)", r"\1", line)  # markdown link: its text
    line = re.sub(r"\[[A-Za-z' -]*-[A-Za-z' -]*\]", " ", line)  # how to pronounce the Russian
    line = re.sub(r"https?://\S+", " ", line)
    line = re.sub(r"(?<!\w)[~.]?/[\w.@~-]+(?:/[\w.@~-]*)+|\b[\w.-]+(?:/[\w.-]+){2,}", " ", line)  # paths
    line = re.sub(r"\b(?=[0-9a-f]*\d)(?=[0-9a-f]*[a-f])[0-9a-f]{7,40}\b", " ", line)  # commit ids
    line = line.replace("→", ", ").replace("·", ", ").replace("%", " เปอร์เซ็นต์" if re.search("[ก-๙]", line) else " percent")
    line = EMOJI.sub(" ", line)
    line = re.sub(r"[`*_#>|~]+", " ", line)
    line = re.sub(r"^\s*(?:[-•+]|\d+[.)])\s+", "", line)
    line = re.sub(r"\(\s*\)", " ", line)
    line = re.sub(r"(?:\s*,\s*)+", ", ", re.sub(r"\s+", " ", line)).strip(" ,:-")
    return line if re.search(r"[A-Za-zก-๙А-Яа-яЁё0-9]", line) else ""


def cut(line, n):
    """At most n characters, ending at a space."""
    return line if len(line) <= n else (line[:n].rsplit(" ", 1)[0] or line[:n])


def spoken(text):
    text = re.sub(r"```.*?(```|$)", "\n", text, flags=re.S)
    head, ask, used, used_q = [], [], 0, 0
    for raw in text.splitlines():
        if SKIP.match(raw):
            continue
        line = clean(raw)
        if not line:
            continue
        if raw.lstrip().startswith("❓"):
            if used_q < ASK:
                ask.append(cut(line, max(ASK - used_q, 60))); used_q += len(line)
        elif used < HEAD:
            head.append(cut(line, max(HEAD - used, 40))); used += len(line)
    lines = []
    for line in head + ask:  # a word or two alone comes out whispered: read it with the next line
        if lines and len(lines[-1]) < 15:
            lines[-1] += ", " + line
        else:
            lines.append(line)
    out = []
    for line in lines:  # pieces of about 110 characters: the first sound comes sooner
        while len(line) > 130:
            piece = cut(line, 110); out.append(piece); line = line[len(piece):].strip()
        if line:
            out.append(line)
    return out
