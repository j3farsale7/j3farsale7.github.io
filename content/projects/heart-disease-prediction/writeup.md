## Why I chose it

When it was time to pick a graduation project, I wanted to get hands-on with machine learning and try it on a problem that could matter in a hospital. We had access to ECG recordings through the MIT-BIH database, so I proposed a project we could actually train and test. I wanted to work through the whole process myself, from finding the features in a heartbeat to training the models and checking the results. Our project focused on comparing four classifiers on three heartbeat patterns.

## Overview

My graduation project (academic year 2023 to 2024) at Tartous University, Faculty of Information and Communication Technology Engineering, made with Mohammad Hassan Asaad and Batoul Mohammad Ibrahim and supervised by Prof. Dr. Suzy Saleh.

It classifies heart conditions from ECG (electrocardiogram) signals with machine learning, into three cases: **Normal**, **PVC** (premature ventricular contraction) and **LBBB** (left bundle branch block).

## Method

1. Prepare and augment ECG signal data from the MIT-BIH database.
2. Find the P, Q, R, S and T waves in each beat.
3. Extract features: the positions of the waves and the distances between them.
4. Train and compare four classifiers: SVM, k-nearest neighbours, Decision Tree and Random Forest.

## Results

| Result | Value |
|---|---|
| Best classifier | Random Forest |
| Test accuracy | about 86% |
| Classes | Normal, PVC, LBBB |

## Notes

The repository is a record of the work, not a ready-to-run release. The main project files are held by the university. The project is owned jointly by the three students and Tartous University, and all rights are reserved.

## Full write-up and code

The full report (Arabic original with an English translation), the presentation and the working files: [github.com/j3farsale7/Predicting-Heart-Disease-Using-Machine-Learning-Techniques](https://github.com/j3farsale7/Predicting-Heart-Disease-Using-Machine-Learning-Techniques)
