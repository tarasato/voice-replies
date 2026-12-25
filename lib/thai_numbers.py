"""Write numbers, times and dates as Thai words: the model often skips or misreads digits inside Thai text."""
import re

DIGITS = "ศูนย์ หนึ่ง สอง สาม สี่ ห้า หก เจ็ด แปด เก้า".split()
PLACES = ["", "สิบ", "ร้อย", "พัน", "หมื่น", "แสน"]
MONTHS = "มกราคม กุมภาพันธ์ มีนาคม เมษายน พฤษภาคม มิถุนายน กรกฎาคม สิงหาคม กันยายน ตุลาคม พฤศจิกายน ธันวาคม".split()
SHORT = dict(zip("ม.ค. ก.พ. มี.ค. เม.ย. พ.ค. มิ.ย. ก.ค. ส.ค. ก.ย. ต.ค. พ.ย. ธ.ค.".split(), MONTHS))
TIME = r"(?<![\d:.])([01]?\d|2[0-3]):([0-5]\d)(?![\d:])"


def each(digits):
    return "".join(DIGITS[int(d)] for d in digits)


def whole(digits):
    """'21900' -> สองหมื่นหนึ่งพันเก้าร้อย. Codes (leading zero, very long) are read digit by digit."""
    if digits == "0" or len(digits) > 9 or digits[0] == "0":
        return each(digits)
    head, tail = digits[:-6], digits[-6:]
    out = whole(head) + "ล้าน" if head else ""
    for i, c in enumerate(tail):
        d, place = int(c), len(tail) - 1 - i
        if not d:
            continue
        if place == 1 and d <= 2:
            out += ("ยี่" if d == 2 else "") + "สิบ"
        elif place == 0 and d == 1 and len(digits) > 1:
            out += "เอ็ด"
        else:
            out += DIGITS[d] + PLACES[place]
    return out


def number(m):
    a, *rest = m.group().replace(",", "").split(".")
    if len(rest) == 1:
        return whole(a) + "จุด" + each(rest[0])
    return "จุด".join(whole(x) for x in [a, *rest])  # a version, such as 0.3.1


def clock(h, mi):
    return whole(str(int(h))) + "นาฬิกา" + (whole(str(int(mi))) + "นาที" if int(mi) else "")


def date(m):
    y, mo, d = int(m[1]), int(m[2]), int(m[3])
    return f"{d} {MONTHS[mo - 1]} {y}" if 1 <= mo <= 12 and 1 <= d <= 31 else m.group()


def thai_numbers(s):
    for short, full in SHORT.items():
        s = s.replace(short, full)
    s = re.sub(r"\b(\d{4})-(\d{1,2})-(\d{1,2})\b", date, s)
    s = re.sub(TIME + r"\s?[-–—]\s?" + TIME, lambda m: f" {clock(m[1], m[2])} ถึง {clock(m[3], m[4])} ", s)
    s = re.sub(TIME + r"(?:\s?น\.)?", lambda m: f" {clock(m[1], m[2])} ", s)
    s = re.sub(r"\$\s?(\d[\d,.]*\d|\d)", r"\1 ดอลลาร์", s)
    s = re.sub(r"฿\s?(\d[\d,.]*\d|\d)", r"\1 บาท", s)
    s = re.sub(r"(?<=\d)\s?[-–—]\s?(?=\d)", " ถึง ", s)
    s = re.sub(r"(?<=\d)\s?[x×]\s?(?=\d)", " คูณ ", s)
    s = re.sub(r"(?<=\d)x(?![A-Za-z0-9])", " เท่า", s)
    s = re.sub(r"(?<=\d)/(?=\d)", " ใน ", s)
    return re.sub(r"\d{1,3}(?:,\d{3})+(?:\.\d+)?|\d+(?:\.\d+)*", number, s)
