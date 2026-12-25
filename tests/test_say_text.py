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
                         ["ผ่าน สี่สิบเปอร์เซ็นต์ แล้ว", "All done 3 times.", "Спокойной ночи"])

    def test_the_whole_message_is_read(self):
        words = [f"w{i}" for i in range(300)]
        out = spoken(" ".join(words) + "\n❓ May I go on?")
        self.assertEqual(" ".join(out).replace(",", "").split(), words + ["May", "I", "go", "on?"])
        self.assertLessEqual(max(map(len, out)), 140)

    def test_bullets_and_numbers_in_a_list(self):
        self.assertEqual(spoken("แก้แล้ว\n• ข้อแรก\n2. พิมพ์ /reload-plugins"), ["แก้แล้ว ข้อแรก สอง, พิมพ์ reload plugins"])

    def test_paragraphs_are_pieces_and_short_ones_join(self):
        self.assertEqual(spoken("หัวข้อของเรื่องนี้ยาวพอสมควร\n• ข้อแรก\n\nย่อหน้าที่สองนี้ยาวพอที่จะพูดเองได้แล้ว\n\nจบ"),
                         ["หัวข้อของเรื่องนี้ยาวพอสมควร ข้อแรก", "ย่อหน้าที่สองนี้ยาวพอที่จะพูดเองได้แล้ว, จบ"])

    def test_thousands(self):
        self.assertEqual(spoken("ราคา 21,900 บาท หรือ $1,499 จาก 1,250,000"),
                         ["ราคา สองหมื่นหนึ่งพันเก้าร้อยบาท หรือ หนึ่งพันสี่ร้อยเก้าสิบเก้าดอลลาร์ จาก หนึ่งล้านสองแสนห้าหมื่น"])
        self.assertEqual(spoken("เลข 7, 11 และ 100, 200"), ["เลขเจ็ด, สิบเอ็ด และ หนึ่งร้อย, สองร้อย"])

    def test_brackets_never_start_a_piece(self):
        self.assertEqual(spoken("(ขึ้นต้นด้วยวงเล็บ) แล้วมี (ตรงกลาง) ด้วย"), ["ขึ้นต้นด้วยวงเล็บ, แล้วมี, ตรงกลาง, ด้วย"])
        for piece in spoken("คำ " * 30 + "(ในวงเล็บ " + "ยาว " * 30 + ")"):
            self.assertNotIn("(", piece)

    def test_numbers_stay_with_their_words(self):
        self.assertEqual(spoken("เคส 5 คำถาม พูด 3 รอบ รอบละ 5 ประโยค เกินราว 0.3 วินาที และ 2026 ราคาเดิม"),
                         ["เคสห้า คำถาม พูด สามรอบ รอบละ ห้าประโยค เกินราว ศูนย์จุดสามวินาที และ สองพันยี่สิบหก ราคาเดิม"])

    def test_signs_between_words(self):
        self.assertEqual(spoken("ลำโพง / Telegram และ 2 + 3 = 5"), ["ลำโพง หรือ Telegram และ สอง บวก สาม คือ ห้า"])
        self.assertEqual(spoken("speaker / Telegram & both"), ["speaker or Telegram and both"])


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
        for given, want in {"16:41 น.": "สิบหกนาฬิกาสี่สิบเอ็ดนาที", "20:00": "ยี่สิบนาฬิกา", "13:29–13:38": "สิบสามนาฬิกายี่สิบเก้านาที ถึง สิบสามนาฬิกาสามสิบแปดนาที",
                            "25 ธ.ค. 2026": "ยี่สิบห้า ธันวาคม สองพันยี่สิบหก", "2026-12-25": "ยี่สิบห้า ธันวาคม สองพันยี่สิบหก", "$1,499": "หนึ่งพันสี่ร้อยเก้าสิบเก้า ดอลลาร์",
                            "8x": "แปด เท่า", "3/3": "สาม ใน สาม", "2×48": "สอง คูณ สี่สิบแปด"}.items():
            self.assertEqual(" ".join(thai_numbers(given).split()), want)
        self.assertEqual(spoken("ประชุม 25/12/2026 ครับ"), ["ประชุม ยี่สิบห้าธันวาคมสองพันยี่สิบหก ครับ"])


unittest.main()
