import os, sys, unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "lib"))
from say_text import spoken


class Spoken(unittest.TestCase):
    def test_skips_what_is_not_worth_hearing(self):
        text = "Done, see [the page](https://x.y/z)\n```\ncode\n```\n| a | b |\n• file /home/me/a/b.md\n🤖 agents 0\n📝 log"
        self.assertEqual(spoken(text), ["Done, see the page", "file"])

    def test_languages(self):
        self.assertEqual(spoken("ผ่าน 40% แล้ว"), ["ผ่าน 40 เปอร์เซ็นต์ แล้ว"])
        self.assertEqual(spoken("Спокойной ночи [spuh-KOY-nuy NOH-chee]"), ["Спокойной ночи"])

    def test_long_text_is_cut_but_questions_stay(self):
        out = spoken("word " * 200 + "\n❓ Shall I go on?")
        self.assertEqual(out[-1], "Shall I go on?")
        self.assertLess(sum(map(len, out)), 450)

    def test_every_question_is_heard(self):
        out = spoken("❓ " + "one " * 50 + "\n❓ " + "two " * 28 + "\n❓ May I add a license?")
        self.assertEqual(out[-1], "May I add a license?")

    def test_short_heading_joins_the_next_line(self):
        self.assertEqual(spoken("เสียง\n• สูงขึ้นจากเดิมเล็กน้อยครับ"), ["เสียง, สูงขึ้นจากเดิมเล็กน้อยครับ"])


unittest.main()
