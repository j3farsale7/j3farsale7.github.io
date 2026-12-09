## Overview

A local chat app built around Microsoft's [Phi-3-mini-4k-instruct-onnx](https://huggingface.co/microsoft/Phi-3-mini-4k-instruct-onnx) model. There are no APIs and no middlemen: the model runs directly on a modest laptop (Core i3-1215U, 8 GB RAM) through ONNX Runtime, and the app is packaged as a Windows `.exe`.

## Why I built it

I did not want to rely on ready-made LLM tools such as Ollama. I wanted to feel the model running, fail at packaging it, and fix it piece by piece.

| Version | Approach | Result |
|---|---|---|
| V1 | llama GGUF | Could not package the app |
| V2 | Hugging Face Transformers | Worked, but too slow on a laptop CPU |
| V3 | ONNX Runtime GenAI, int4 model | Faster on CPU, easy to run locally and even on mobile |

## Features

* Offline chat with Phi-3 on the CPU.
* Simple desktop GUI.
* Web search with Playwright, then smart chunking and summarisation so long pages fit the 4K token context.
* Every search and summary is saved in folders, so the sources and what the model learned can be checked.
* Configurable system prompt and generation parameters, with full logging.

## Design decisions and trade-offs

| Decision | Why | Cost |
|---|---|---|
| int4 ONNX model on the CPU | Runs on an ordinary laptop with no GPU | Lower quality than larger models |
| Chunk and summarise web results | The model only has a 4K token context | Several model passes per search, so deep search is slow |
| Save every step to disk | Makes the search and summarisation easy to debug and audit | More files to manage |

## Full write-up and code

Setup, the folder layout of the search pipeline and the demo: [github.com/j3farsale7/Offline-Mini-LLM-Chat-App-Phi-3-ONNX](https://github.com/j3farsale7/Offline-Mini-LLM-Chat-App-Phi-3-ONNX)
