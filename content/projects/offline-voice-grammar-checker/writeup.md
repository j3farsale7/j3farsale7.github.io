## Overview

A fully offline desktop app that converts voice to text and checks the grammar. It is a hands-on implementation of the **Vosk** speech-to-text model with grammar checking from **LanguageTool**, both running locally.

## Why I built it

I live in an area with unstable internet, so I wanted to learn how to work with an audio model and build something useful that does not depend on online services. The long-term goal is to build my own models and share them freely, for example through Telegram bots.

## Features

* Record your voice with a walkie-talkie style button (hold to record).
* Load audio files: wav, mp3, ogg, flac, m4a and aac (converted with ffmpeg).
* Write or paste text by hand.
* Check the grammar and get the corrected text.
* Runs entirely offline and is built only from open-source tools.

## Tech stack

| Part | Tool |
|---|---|
| GUI | Tkinter |
| Speech recognition | Vosk (offline) |
| Audio capture | PyAudio |
| Audio conversion | ffmpeg |
| Grammar checking | language_tool_python |

## Full write-up and code

Setup, a ready-to-run Windows build and test files: [github.com/j3farsale7/Offline-Voice-to-Text-Grammar-Checker](https://github.com/j3farsale7/Offline-Voice-to-Text-Grammar-Checker)
