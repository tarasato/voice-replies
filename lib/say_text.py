"""Turn a chat message (Thai / English / Russian, markdown) into short lines worth hearing."""
import re

from thai_numbers import thai_numbers

PIECE, LONGEST = 110, 4000  # characters made in one go / read from one message
SKIP = re.compile(r"^\s*(🤖|📝|\||```|https?://|Sources?:|แหล่งข้อมูล)")
EMOJI = re.compile("[\U0001F000-\U0001FAFF\u2600-\u27BF\u2B00-\u2BFF\u2190-\u21FF\uFE0F\u200D\u2300-\u23FF\u2139]")


def clean(line):
    line = re.sub(r"\[([^\]]+)\]\((?:https?:|/|#)[^)]*\)", r"\1", line)  # markdown link: its text
    line = re.sub(r"\[[A-Za-z' -]*-[A-Za-z' -]*\]", " ", line)  # how to pronounce the Russian
    line = re.sub(r"https?://\S+", " ", line)
    line = re.sub(r"(?<!\w)[~.]?/[\w.@~-]+(?:/[\w.@~-]*)+|\b[\w.-]+(?:/[\w.-]+){2,}", " ", line)  # paths
    line = re.sub(r"(?<!\S)/(?=[a-z])", "", line)  # a slash command: its name
    line = re.sub(r"\b(?=[0-9a-f]*\d)(?=[0-9a-f]*[a-f])[0-9a-f]{7,40}\b", " ", line)  # commit ids
    line = line.replace("→", ", ").replace("·", ", ").replace("%", " เปอร์เซ็นต์" if re.search("[ก-๙]", line) else " percent")
    line = EMOJI.sub(" ", line)
    line = re.sub(r"[`*_#>|~]+", " ", line)
    line = re.sub(r"^\s*[-•+]\s+", "", line)
    line = re.sub(r"^\s*(\d+)[.)]\s+", r"\1, ", line)  # a numbered list: say the number
    line = re.sub(r"(?<=[A-Za-z])-(?=[A-Za-z0-9])", " ", line)
    line = re.sub(r"\(\s*\)", " ", line)
    line = re.sub(r"(?:\s*,\s*)+", ", ", re.sub(r"\s+", " ", line)).strip(" ,:-")
    return line if re.search(r"[A-Za-zก-๙А-Яа-яЁё0-9]", line) else ""


def kind(line):
    return "th" if re.search("[ก-๙]", line) else "ru" if re.search("[А-Яа-яЁё]", line) else "en"


def spoken(text):
    text = re.sub(r"```.*?(```|$)", "\n", text, flags=re.S)
    thai = kind(text) == "th"
    out, total = [], 0
    for raw in text.splitlines():
        line = "" if SKIP.match(raw) else clean(raw)
        if not line:
            continue
        if not re.search(r"[A-Za-zก-๙А-Яа-яЁё]", line):
            lang = "th" if thai else "en"  # only a number: the language of the message
        else:
            lang = kind(line)
        if lang == "th":
            line = re.sub(r"\s+", " ", thai_numbers(line)).strip()
        total += len(line)
        if total > LONGEST:
            break
        # Lines are joined into pieces, so that a new line or a bullet is no longer a stop than a space.
        if out and out[-1][0] == lang and len(out[-1][1]) + len(line) < PIECE:
            out[-1][1] += (" " if lang == "th" else ", " if out[-1][1][-1] not in ".,!?:" else " ") + line
        else:
            while len(line) > PIECE + 20:
                head = line[:PIECE].rsplit(" ", 1)[0] or line[:PIECE]
                out.append([lang, head])
                line = line[len(head):].strip()
            out.append([lang, line])
    return [line for _, line in out]
