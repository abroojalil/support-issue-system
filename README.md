# Customer Support and Issue Management System

Python processes 24 made-up customer complaints, compares its own classification with an
AI's, and writes a management report. All customer data is invented.

## Run it

Needs Python 3.10 or newer. No packages, API key or internet connection, except for `--live`.

```
python main.py              # records, summary and management report
python main.py --lookup     # the same, then look up a customer by ID
python -m unittest -v       # tests
```

Optional live mode calls the Claude API again with the same masked prompts:

```
pip install anthropic
$env:ANTHROPIC_API_KEY = "<your key>"     # PowerShell; never put the key in a file here
python main.py --live
```

It makes three paid calls to `claude-opus-5-6`. Answers are checked, saved in `output/live/`
and shown on screen. They are not reviewed and never change the management report.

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
