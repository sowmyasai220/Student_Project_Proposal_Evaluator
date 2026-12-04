# Sample Proposal: Smart Campus Energy Monitor

## Problem statement
College departments have limited visibility into room-level electricity usage. Manual meter readings make it difficult to identify unusual consumption patterns.

## Objectives
1. Build a dashboard to display sample room-level energy readings.
2. Identify unusual usage patterns using a simple anomaly detection method.
3. Evaluate the method on a labelled or synthetically generated dataset.

## Methodology
The prototype will use Python, Flask, SQLite, and scikit-learn. The initial version will use synthetic readings and a public energy dataset if a suitable licence is confirmed. No personal data is required.

## Expected outcome
A working dashboard and a report comparing detected anomalies against labelled test cases. Accuracy is a target to be measured, not a result already achieved.

## Resources and budget
- Open-source software: INR 0
- Optional cloud hosting: INR 1,200 (only if free local hosting is insufficient)
- Sensor prototype: INR 3,600
- Total estimated cost: INR 4,800

## Timeline
Weeks 1–2: requirements and dataset; weeks 3–5: backend and dashboard; weeks 6–8: anomaly detection; weeks 9–10: testing; weeks 11–12: documentation.

## Responsible data use
The prototype uses synthetic or properly licensed public readings and does not collect personal data.

## Evaluation plan
Test with labelled synthetic scenarios, report precision and recall, and document false positives and limitations.
