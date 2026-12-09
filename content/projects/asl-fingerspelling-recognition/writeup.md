## Overview

A deep learning system that recognises **American Sign Language (ASL) fingerspelling** and converts it into text and speech. A convolutional neural network classifies hand photos into the letters A to Z and a space character, and the resulting text is spoken with text-to-speech. I built it on my own at Tartous University, Faculty of Information and Communication Engineering (2023 to 2024).

## Pipeline

| Step | What happens |
|---|---|
| Preprocessing (OpenCV) | Background removal, grayscale, Gaussian blur and Otsu thresholding to isolate the hand |
| Classification (Keras CNN) | 128x128 input, two convolution and pooling blocks, three dense layers with dropout, 27-way softmax |
| Text | Recognised letters are joined into words |
| Speech | The text is saved as an `.mp3` with gTTS and played |

## Results

| Result | Value |
|---|---|
| Classification accuracy | **96.73%** |
| Classes | 27 (A to Z and space) |

## Design decisions and trade-offs

| Decision | Why | Cost |
|---|---|---|
| Strong preprocessing before the CNN | A clean hand silhouette lets a small network learn quickly | Depends on lighting and a plain background |
| Small CNN trained in Google Colab | Fast to train and light enough to run locally | Static letters only, no motion-based signs |
| gTTS for speech | Natural voice with one line of code | Needs an internet connection for the speech step |

## Full write-up and code

Training and inference notebooks, the trained model and test images: [github.com/j3farsale7/ASL-Fingerspelling-Recognition-and-Text-to-Speech-System](https://github.com/j3farsale7/ASL-Fingerspelling-Recognition-and-Text-to-Speech-System)
