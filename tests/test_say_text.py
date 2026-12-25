import os, sys, unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "lib"))
from say_text import spoken
from thai_numbers import thai_numbers


class Spoken(unittest.TestCase):
    def test_skips_what_is_not_worth_hearing(self):
        text = "Done, see [the page](https://x.y/z)\n```\ncode\n```\n| a | b |\n• file /home/me/a/b.md\n🤖 agents 0\n📝 log"
        self.assertEqual(spoken(text), ["Done, see the page, file"])

    def test_languages_are_kept_apart(self):
        self.assertEqual(spoken("ผ่าน 40% แล้ว\nAll done 3 times.\nСпокойной ночи [spuh-KOY-nuy NOH-chee]"),
                         ["ผ่าน สี่สิบ เปอร์เซ็นต์ แล้ว", "All done 3 times.", "Спокойной ночи"])

    def test_the_whole_message_is_read(self):
        words = [f"w{i}" for i in range(300)]
        out = spoken(" ".join(words) + "\n❓ May I go on?")
        self.assertEqual(" ".join(out).replace(",", "").split(), words + ["May", "I", "go", "on?"])
        self.assertLessEqual(max(map(len, out)), 130)

    def test_bullets_and_numbers_in_a_list(self):
        self.assertEqual(spoken("แก้แล้ว\n• ข้อแรก\n2. พิมพ์ /reload-plugins"), ["แก้แล้ว ข้อแรก สอง, พิมพ์ reload plugins"])


class Compiles(unittest.TestCase):
    def test_every_file(self):
        import glob, py_compile
        for f in glob.glob(os.path.join(os.path.dirname(__file__), "..", "lib", "*.py")):
            py_compile.compile(f, doraise=True)


class Numbers(unittest.TestCase):
    def test_words(self):
        for given, want in {"0": "ศูนย์", "10": "สิบ", "11": "สิบเอ็ด", "21": "ยี่สิบเอ็ด", "101": "หนึ่งร้อยเอ็ด", "300": "สามร้อย", "2026": "สองพันยี่สิบหก",
                            "21,900": "สองหมื่นหนึ่งพันเก้าร้อย", "1000000": "หนึ่งล้าน", "0.0": "ศูนย์จุดศูนย์", "7.15": "เจ็ดจุดหนึ่งห้า", "0.3.1": "ศูนย์จุดสามจุดหนึ่ง",
                            "05": "ศูนย์ห้า", "4-5": "สี่ ถึง ห้า", "12000000": "สิบสองล้าน"}.items():
            self.assertEqual(thai_numbers(given), want)
        self.assertEqual(thai_numbers("16:41").strip(), "สิบหกนาฬิกาสี่สิบเอ็ดนาที")


unittest.main()
