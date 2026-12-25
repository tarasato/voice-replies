# voice-replies

A Claude Code plugin that reads Claude's answers aloud on your computer, in **Thai, English and Russian**, with one voice. The model ([VoxCPM2](https://huggingface.co/openbmb/VoxCPM2), Apache-2.0) runs locally: the text never leaves your machine.

ปลั๊กอิน Claude Code ที่อ่านคำตอบของ Claude ออกลำโพงเครื่องเป็นภาษาไทย อังกฤษ และรัสเซีย ด้วย model ที่รันในเครื่อง

## Install

```bash
claude plugin marketplace add tarasato/voice-replies
claude plugin install voice-replies@voice-replies
```

Then, in Claude Code, run `/reload-plugins` and `/voice-replies:voice setup`. Setup downloads about 5 GB of model files plus PyTorch (about 21 GB with an AMD card on disk).

You need `python3`, [uv](https://docs.astral.sh/uv/), a sound player (`pw-play`, `paplay`, `afplay` or `ffplay`) and a GPU with about 7 GB of free memory.

Tested only on Arch Linux with a Radeon RX 9060 XT (ROCm). Setup also has paths for NVIDIA, macOS and CPU, but nobody has tried them yet. Windows is not supported.

## What it reads

- The answer at the end of a turn. If Claude replied through the [Telegram plugin](https://github.com/anthropics/claude-plugins-official) in that turn, it reads the Telegram message instead, so nothing is heard twice.
- The whole message (up to 4,000 characters). It skips code, tables, links, paths, commit ids, and lines that start with 🤖 or 📝. In Thai text, numbers are read as Thai words.
- Not sub-agents, and not turns started by a background notification.
- A new message stops the one being read, but only from the same session. Messages from other sessions wait their turn, and the project's name is said first when the speaker changes.

## Commands

| Command | |
|---|---|
| `/voice-replies:voice off` / `on` | mute / unmute |
| `/voice-replies:voice stop` | stop the current speech |
| `/voice-replies:voice voice deep` | change the voice: `baritone` (default), `deep`, or the path of a clip (put what it says in a `.txt` file beside it, and the same voice speaking English in `.en.wav` and `.en.txt` if you have it) |
| `/voice-replies:voice volume 60` | how loud, 0 to 100 (default 80); from the next sentence on |
| `/voice-replies:voice status` | muted or not, loaded or not, the last lines |

Only use a clip of someone's voice with their permission.

## Good to know

- The model takes about 6 GB of GPU memory while loaded and unloads after 10 quiet minutes. The first message after that waits for it to load, which took up to about a minute here.
- On the test machine a sentence takes about as long to make as to hear.
- Both included voices were made by the model from a written description. They are not recordings of a person.
- Files: model and Python environment in `~/.local/share/voice-replies` (or `$VOICE_REPLIES_HOME`), settings in `~/.config/voice-replies`. Uninstalling the plugin leaves both; delete them by hand.

Tests: `python3 tests/test_say_text.py`

## License

MIT, see [LICENSE](LICENSE). The model is downloaded separately and has its own license (Apache-2.0).
