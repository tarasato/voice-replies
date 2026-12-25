---
name: voice
description: Turn Claude's spoken answers on or off, stop the current speech, change the voice, check the status, or run the first setup. Use when the user asks to mute, unmute, stop, change or set up the voice.
argument-hint: on | off | stop | status | voice [name] | say <text> | setup
allowed-tools: Bash(cvoice:*)
---
Run `cvoice $ARGUMENTS` (the script is `${CLAUDE_PLUGIN_ROOT}/bin/cvoice`) and tell the user the result in one line. With no argument run `cvoice status`.

`cvoice setup` downloads about 5 GB of model files plus PyTorch (about 21 GB on disk with an AMD card), so say that and get a yes first. Run it in the background: it takes several minutes.
