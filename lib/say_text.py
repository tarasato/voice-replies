"""Turn a chat message (Thai / English / Russian, markdown) into short lines worth hearing."""
import re

from thai_numbers import thai_numbers

PIECE, ALONE, LONGEST = 110, 30, 4000  # characters made in one go / too few to say alone / read from one message
SKIP = re.compile(r"^\s*(🤖|📝|\||```|https?://|Sources?:|แหล่งข้อมูล)")
EMOJI = re.compile("[\U0001F000-\U0001FAFF\u2600-\u27BF\u2B00-\u2BFF\u2190-\u21FF\uFE0F\u200D\u2300-\u23FF\u2139]")
SIGNS = {  # a sign between two words, said as a word
    "th": {"+": "บวก", "=": "คือ", "/": "หรือ", "&": "และ", "≈": "ราว", "≥": "อย่างน้อย", "≤": "ไม่เกิน"},
    "en": {"+": "plus", "=": "is", "/": "or", "&": "and", "≈": "about", "≥": "at least", "≤": "at most"},
    "ru": {"+": "плюс", "=": "это", "/": "или", "&": "и", "≈": "около", "≥": "не меньше", "≤": "не больше"},
}


# Thai number words, the words a number belongs to when it follows them, and those it belongs to when it comes first.
# A space between them makes the voice stop where a Thai speaker would not.
NUMBER = "(?:ศูนย์|หนึ่ง|สอง|สาม|สี่|ห้า|หก|เจ็ด|แปด|เก้า|สิบ|ยี่|เอ็ด|ร้อย|พัน|หมื่น|แสน|ล้าน|จุด)+"
MONTH = "มกราคม|กุมภาพันธ์|มีนาคม|เมษายน|พฤษภาคม|มิถุนายน|กรกฎาคม|สิงหาคม|กันยายน|ตุลาคม|พฤศจิกายน|ธันวาคม"
LABEL = f"(?:เคส|รุ่น|ข้อ|ที่|เลข|เบอร์|หน้า|บรรทัด|ขั้น|ตอน|ชั้น|ห้อง|เวอร์ชัน|ภาค|บท|ปี|{MONTH})"
UNIT = ("(?:วินาที|นาที|ชั่วโมง|วัน|สัปดาห์|เดือน|ปี|ครั้ง|รอบ|ตัว|อัน|ข้อ|คน|บาท|ดอลลาร์|เปอร์เซ็นต์|ไฟล์|บรรทัด|ประโยค|เคส|รุ่น|เท่า|จุด|ชุด|แบบ|อย่าง"
        f"|เรื่อง|งาน|เครื่อง|ภาษา|คำ|หน้า|ชิ้น|ฉบับ|หลัก|เมตร|กิโล|องศา|ภาพ|คลิป|รูป|ช่อง|แถว|ระดับ|ชั้น|คะแนน|ขั้น|ส่วน|รายการ|ตาราง|กิกะไบต์|เมกะไบต์|เฮิรตซ์|{MONTH})")


def clean(line):
    line = re.sub(r"(?<=\d),(?=\d{3}(?!\d))", "", line)  # 21,900: one number
    line = re.sub(r"\[([^\]]+)\]\((?:https?:|/|#)[^)]*\)", r"\1", line)  # markdown link: its text
    line = re.sub(r"\[[A-Za-z' -]*-[A-Za-z' -]*\]", " ", line)  # how to pronounce the Russian
    line = re.sub(r"https?://\S+", " ", line)
    line = re.sub(r"\b(\d{1,2})/(\d{1,2})/(\d{4})\b", r"\3-\2-\1", line)  # a date, before it looks like a path
    line = re.sub(r"(?<!\w)[~.]?/[\w.@~-]+(?:/[\w.@~-]*)+|\b[\w.-]+(?:/[\w.-]+){2,}", " ", line)  # paths
    line = re.sub(r"(?<!\S)/(?=[a-z])", "", line)  # a slash command: its name
    line = re.sub(r"\b(?=[0-9a-f]*\d)(?=[0-9a-f]*[a-f])[0-9a-f]{7,40}\b", " ", line)  # commit ids
    line = line.replace("→", ", ").replace("·", ", ").replace("%", " เปอร์เซ็นต์" if re.search("[ก-๙]", line) else " percent")
    line = re.sub("[①-⑳]", lambda m: f" {ord(m.group()) - 0x245F} ", line)
    line = EMOJI.sub(" ", line)
    line = re.sub(r"[`*_#>|~\"“”«»]+", " ", line)
    line = re.sub(r"^\s*[-•+]\s+", "", line)
    line = re.sub(r"^\s*(\d+)[.)]\s+", r"\1, ", line)  # a numbered list: say the number
    line = re.sub(r"(?<=[A-Za-z])-(?=[A-Za-z0-9])", " ", line)
    # Brackets become commas. The model takes "(...)" at the start of its text as a note on how to speak, and does not say it.
    line = re.sub(r"[()\[\]{}<]", ", ", line)
    line = re.sub(r"(?:\s*,\s*)+", ", ", re.sub(r"\s+", " ", line)).strip(" ,:-")
    return line if re.search(r"[A-Za-zก-๙А-Яа-яЁё0-9]", line) else ""


def kind(line):
    return "th" if re.search("[ก-๙]", line) else "ru" if re.search("[А-Яа-яЁё]", line) else "en"


def words(line, lang):
    """Signs and numbers as words of the line's language."""
    line = re.sub(r"(?<=\s)[+=/&](?=\s)|[≈≥≤]", lambda m: f" {SIGNS[lang][m.group()]} ", line)
    if lang == "th":
        line = re.sub(r"\s+", " ", thai_numbers(line.replace("ฯลฯ", "เป็นต้น")))
        line = re.sub(f"({LABEL}) (?={NUMBER}(?![ก-๙]))", r"\1", line)  # เคส หนึ่ง: one word group
        line = re.sub(f"(?<![ก-๙])({NUMBER}) (?={UNIT})", r"\1", line)  # สาม รอบ: one word group, unless the number has its label
    line = re.sub(r"\s[-–—]\s", ", ", line)
    return re.sub(r"(?:\s*,\s*)+", ", ", re.sub(r"\s+", " ", line)).strip(" ,")


def pack(lines, lang):
    """One paragraph's lines as pieces of about PIECE characters, cut between lines where it can be."""
    def join(a, b):  # a new line or a bullet inside a paragraph is no more of a stop than a space
        return a + (" " if lang == "th" or a[-1] in ".,!?:" else ", ") + b

    parts = []
    for line in lines:
        while len(line) > PIECE + 20:  # a very long line: cut it at a space
            cut = line.rfind(" ", 0, len(line) // -(-len(line) // PIECE) + 15)
            cut = cut if cut > 20 else PIECE
            parts.append(line[:cut].strip(" ,"))
            line = line[cut:].strip(" ,")
        parts.append(line)
    total = sum(map(len, parts)) + len(parts)
    limit = min(PIECE + 20, -(-total // -(-total // PIECE)) + 25)  # even pieces, not full ones and a short rest
    out = []
    for part in parts:
        if out and len(out[-1]) + len(part) < limit:
            out[-1] = join(out[-1], part)
        else:
            out.append(part)
    if len(out) > 1 and len(out[-1]) < 30 and len(out[-2]) + len(out[-1]) < PIECE + 30:
        out[-2:] = [join(out[-2], out[-1])]
    return out


def spoken(text):
    text = re.sub(r"```.*?(```|$)", "\n\n", text, flags=re.S)
    thai = kind(text) == "th"
    runs, total, new = [], 0, True  # runs: [language, lines] for each paragraph, and for each change of language in it
    for raw in text.splitlines():
        if not raw.strip():
            new = True  # a blank line: a new paragraph
            continue
        line = "" if SKIP.match(raw) else clean(raw)
        if not line:
            continue
        if not re.search(r"[A-Za-zก-๙А-Яа-яЁё]", line):
            lang = "th" if thai else "en"  # only a number: the language of the message
        else:
            lang = kind(line)
        line = words(line, lang)
        total += len(line)
        if total > LONGEST:
            break
        if runs and not new and runs[-1][0] == lang:
            runs[-1][1].append(line)
        else:
            runs.append([lang, [line]])
        new = False
    out = []  # a paragraph is a piece of its own, which gives the stop of a sentence
    for lang, lines in runs:
        for piece in pack(lines, lang):
            last = out[-1] if out else None
            # a word or two alone often comes out whispered: say it with its neighbour
            if last and last[0] == lang and min(len(piece), len(last[1])) < ALONE and len(last[1]) + len(piece) < PIECE + 30:
                last[1] += (" " if last[1][-1] in ".,!?:" else ", ") + piece
            else:
                out.append([lang, piece])
    return [piece for _, piece in out]
