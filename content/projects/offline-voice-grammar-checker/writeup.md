## Overview

A fully offline desktop app that converts voice to text and checks the grammar. It is a hands-on implementation of the **Vosk** speech-to-text model with grammar checking from **LanguageTool**, both running locally.

## Why I built it

I wondered what it would be like to practice with a conversation partner that could catch my mistakes as I spoke. A full conversation tool was beyond the resources I had, so I started with one part I could build: record a sentence, turn it into text, and check the grammar. With unreliable internet, I wanted that whole sequence to work offline.

I used the existing Vosk speech recognition model and LanguageTool for grammar checking. The project gave me practice wiring those tools together in Python and building a desktop interface with Tkinter.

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
