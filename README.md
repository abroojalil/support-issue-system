# Customer Support and Issue Management System

Python processes 24 made-up customer complaints, compares its own classification with an
AI's, and writes a management report. All customer data is invented.

## Run it

Needs Python 3.10 or newer. No packages, API key or internet connection.

```
python main.py              # records, summary and management report
python main.py --lookup     # the same, then look up a customer by ID
python -m unittest -v       # tests
```

`main.py` writes `data/customers_processed.csv` and `output/management_report.txt`.
The AI answers are saved in `ai_outputs/`, so the program gives the same result every time.

To rebuild the Word documents (needs `pip install python-docx`):

```
python -m tools.build_documents
```

## Folders

| Folder | Contents |
|---|---|
| `support/` | the Python program |
| `data/` | raw data, processed data, review decisions, action plan |
| `prompts/` | the exact text sent to the AI (`templates/` holds the versions without data) |
| `ai_outputs/` | the AI answers, unedited |
| `docs/` | implementation, workflow and validation write-up |
| `tests/` | unit tests |
| `submission/` | the five Word documents to upload |
