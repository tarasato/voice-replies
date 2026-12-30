---
name: voice
description: Turn the spoken answers on or off, stop the current speech, change the voice or its volume, check the status, run the first setup, or update the plugin. Use when the user asks to mute, unmute, stop, change, make louder or quieter, set up or update the voice.
argument-hint: on | off | stop | status | voice [name] | volume [0-100] | say <text> | setup | check | update
allowed-tools: Bash(cvoice:*)
---
Run `cvoice` with the words the user gave ($ARGUMENTS) and tell the user the result in one line. The script is `${CLAUDE_PLUGIN_ROOT}/bin/cvoice`, that is `../../bin/cvoice` from the folder of this file. For "louder" or "quieter" read `cvoice volume` first and move it by 15. With no argument run `cvoice status`.

Run it outside the sandbox if there is one: inside it can neither save a setting nor reach the speaker.

`cvoice setup` downloads about 5 GB of model files plus PyTorch (about 21 GB on disk with an AMD card), so say that and get a yes first. Run it in the background: it takes several minutes.

`cvoice check` says whether there is a newer version, `cvoice update` installs it. Update only when the user asks for it, and pass on what it says has to be done after it.
