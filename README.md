# voice-replies

A plugin for Claude Code, Codex and Hermes that reads your agent's answers aloud on your computer, in **Thai, English and Russian**, with one voice. The model ([VoxCPM2](https://huggingface.co/openbmb/VoxCPM2), Apache-2.0) runs locally: the text never leaves your machine.

ปลั๊กอินสำหรับ Claude Code, Codex และ Hermes ที่อ่านคำตอบของ agent ออกลำโพงเครื่องเป็นภาษาไทย อังกฤษ และรัสเซีย ด้วย model ที่รันในเครื่อง

## Install

| Agent | In a shell | Then |
|---|---|---|
| Claude Code | `claude plugin marketplace add tarasato/voice-replies`<br>`claude plugin install voice-replies@voice-replies` | type `/reload-plugins`, then `/voice-replies:voice setup` |
| Codex | `codex plugin marketplace add tarasato/voice-replies`<br>`codex plugin add voice-replies@voice-replies` | start Codex, choose "Trust all and continue" when it asks about the hook, then type `$voice-replies:voice setup` |
| Hermes | `hermes plugins install tarasato/voice-replies --enable`<br>`bash ~/.hermes/plugins/voice-replies/bin/cvoice setup` | nothing more, it reads the next answer |

Setup downloads about 5 GB of model files plus PyTorch (about 21 GB with an AMD card on disk). Once is enough for all three: they share the model, the settings and the speaker.

You need `python3`, [uv](https://docs.astral.sh/uv/), a sound player (`pw-play`, `paplay`, `afplay` or `ffplay`) and a GPU with about 7 GB of free memory.

Tested only on Arch Linux with a Radeon RX 9060 XT (ROCm), in Claude Code, Codex 0.180.0 and Hermes 0.23.1. Setup also has paths for NVIDIA, macOS and CPU, but nobody has tried them yet. Windows is not supported.

## What it reads

- The answer at the end of a turn, the whole of it (up to 4,000 characters). It skips code, tables, links, paths, commit ids, and lines that start with 🤖 or 📝. In Thai text, numbers are read as Thai words.
- Not sub-agents, and not turns started by a background notification.
- A new message stops the one being read, but only from the same session. Messages from other sessions wait their turn, and the project's name is said first when the speaker changes.
- Claude Code: if Claude replied through the [Telegram plugin](https://github.com/anthropics/claude-plugins-official) in that turn, it reads the Telegram message instead, so nothing is heard twice.
- Codex: not the answers of `codex exec`, which ends before the hook has run.
- Hermes: what you ask at the computer (terminal or desktop app) and in a private chat, on the computer where Hermes runs. Not groups, and not scheduled jobs.

## Commands

The command is `/voice-replies:voice` in Claude Code, `$voice-replies:voice` in Codex and `/cvoice` in Hermes. Behind it stands one of these:

| | |
|---|---|
| `off` / `on` | mute / unmute |
| `stop` | stop the current speech |
| `voice deep` | change the voice: `baritone` (default), `deep`, or the path of a clip (put what it says in a `.txt` file beside it, and the same voice speaking English in `.en.wav` and `.en.txt` if you have it) |
| `volume 60` | how loud, 0 to 100 (default 80); from the next sentence on |
| `status` | muted or not, loaded or not, the last lines |
| `check` / `update` | is there a newer version; install it (not from a chat in Hermes) |

Only use a clip of someone's voice with their permission.

- **Codex** asks about the hook again after each update; `/hooks` shows it. Until you trust it, nothing is read. The command has to run outside of Codex's sandbox, so Codex may ask you about that too.
- **Hermes** can also be told from a chat. There `/cvoice` takes no path: choose a clip of your own in a shell, with the script from the installation. Hermes has a voice of its own, `/voice tts`; turn one of the two off, or you hear both.

## Update and uninstall

| | Update | Remove |
|---|---|---|
| Claude Code | `/voice-replies:voice update`, or in a shell `claude plugin marketplace update voice-replies && claude plugin update voice-replies@voice-replies` | `claude plugin uninstall voice-replies@voice-replies` |
| Codex | `$voice-replies:voice update`, or in a shell `codex plugin marketplace upgrade voice-replies` | `codex plugin remove voice-replies@voice-replies` |
| Hermes | type `/plugins update` in Hermes; it updates all your plugins | `hermes plugins remove voice-replies` |

Claude Code says once a day, when a session starts, that a newer version is out. For that the plugin reads one public file of this repository on GitHub, once a day, and sends nothing about you. `NO_PLUGIN_UPDATE_CHECK=1` turns it off, for all my plugins. Nothing is installed by itself. Hermes looks for updates itself: `hermes plugins check-updates`.

The model and its Python environment stay in `~/.local/share/voice-replies` (or `$VOICE_REPLIES_HOME`), the settings in `~/.config/voice-replies`. Delete them by hand.

## Good to know

- The model takes about 6 GB of GPU memory while loaded and unloads after 10 quiet minutes. The first message after that waits for it to load, which took up to about a minute here.
- On the test machine a sentence takes about as long to make as to hear.
- Both included voices were made by the model from a written description. They are not recordings of a person.

Tests: `python3 tests/test_say_text.py` and `python3 tests/test_agents.py`

## License

MIT, see [LICENSE](LICENSE). The model is downloaded separately and has its own license (Apache-2.0).
