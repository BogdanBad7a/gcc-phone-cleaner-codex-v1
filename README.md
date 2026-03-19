# GCC Phone Cleaner v1

This is a new Streamlit app for cleaning phone numbers across the GCC while preserving the existing UAE-only app in the original repo.

## Supported countries

- United Arab Emirates
- Saudi Arabia
- Qatar
- Kuwait
- Bahrain
- Oman

## Features

- Country-hinted processing before extraction
- Reviewable valid, ambiguous, and rejected outputs
- Source sheet, row, and column tracking
- E.164-style normalized output

## Run locally

```bash
pip install -r requirements.txt
streamlit run app.py
```

## Run tests

```bash
python3 -m unittest discover -s tests
```
