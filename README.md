# Multi-Agent Invoice Reconciliation System

[![Tests](https://github.com/ishaanchowdhury1/invoice-agent-system/actions/workflows/tests.yml/badge.svg)](https://github.com/ishaanchowdhury1/invoice-agent-system/actions/workflows/tests.yml)

A LangGraph pipeline that reads a supplier invoice (PDF or scan), finds the matching purchase order, compares the two, and recommends what to do: **auto-approve**, **manual review** or **escalate**. It is rule-based: no AI model or API key is needed.

## How it works

```
Invoice PDF
     │
     ▼
Document agent ── reads the text layer, or OCR (Tesseract) for scans
     │                └─ nothing readable? ─────────────────┐
     ▼                                                       │
Matching agent ── finds the purchase order                   │
     │                └─ no PO found? ──────────────────────┤
     ▼                                                       │
Discrepancy agent ── compares invoice and PO                 │
     │                                                       │
     ▼                                                       ▼
Resolution agent ◄───────────────────────────────────────────┘
     │
     ▼
auto_approve / manual_review / escalate  (+ reasons + audit trail)
```

| Agent | What it does |
|-------|--------------|
| Document | Reads the invoice with `pdfplumber`. If there is no text layer (a scan), it renders the page and reads it with Tesseract OCR. Confidence is 0.95 for a text PDF, or Tesseract's own score for a scan. |
| Matching | Uses the PO number printed on the invoice. If it is missing or unknown, it guesses from the supplier name and item codes (a guess never scores above 0.85). |
| Discrepancy | Flags wrong prices, quantities and units, items not on the PO, and wrong line totals, subtotals and totals. Each problem has a severity. |
| Resolution | Turns the findings into a decision and lists the reasons. |

The graph is not a straight line: an unreadable invoice and an unknown PO skip ahead to the decision.

## Decision rules

| Decision | When |
|----------|------|
| `escalate` | No matching PO, a price more than 5% above the PO, an item that is not on the PO, or more quantity than ordered |
| `manual_review` | Smaller differences, a PO found only by guessing, confidence below 0.80, or an invoice that could not be read |
| `auto_approve` | Everything matches and confidence is high |

Every result includes `reasons` and an `audit_trail` showing what each agent decided and how confident it was.

## Sample results

| Invoice | Test case | Decision |
|---------|-----------|----------|
| `Invoice_1_Baseline.pdf` | Clean, standard format | auto_approve |
| `Invoice_2_Scanned.pdf` | Scanned, needs OCR | auto_approve |
| `Invoice_3_Different_Format.pdf` | Different layout and supplier name style | auto_approve |
| `Invoice_4_Price_Trap.pdf` | One price is £88 against £80 on the PO (+10%) | escalate |
| `Invoice_5_Missing_PO.pdf` | No PO reference | manual_review (PO found by supplier and items) |
| `Invoice_6_Quantity_Over.pdf` | CS-801 billed at 250 kg against 200 kg on the PO | escalate |
| `Invoice_7_Arithmetic_Error.pdf` | Wrong line total on NC-450 and wrong grand total | manual_review |
| `Invoice_8_Unit_Mismatch.pdf` | BPS-121 billed in `g` against `kg` on the PO | manual_review |
| `Invoice_9_Unordered_Item.pdf` | Extra item CE-999 not on the PO | escalate |

## Setup

You need Python 3.10 or newer and the Tesseract OCR program (needed for scanned invoices).

```bash
# macOS
brew install tesseract
# Ubuntu / Debian
sudo apt-get install tesseract-ocr

git clone https://github.com/ishaanchowdhury1/invoice-agent-system.git
cd invoice-agent-system
pip install -r requirements.txt
```

## Try it

Run the interactive Streamlit demo locally (no AI model or API key required):

```bash
streamlit run app.py
```

Choose any of the 9 sample invoices or upload your own PDF to inspect the decision badge, reasons, discrepancies table, matched PO, extraction confidence, audit trail, and raw extracted text.

**Live demo:** [https://invoice-reconciliation-agent.streamlit.app/](https://invoice-reconciliation-agent.streamlit.app/)

## Run it

```bash
python main.py                                          # all sample invoices, as a table
python main.py data/invoices/Invoice_4_Price_Trap.pdf   # one invoice, in detail
python main.py data/invoices/Invoice_4_Price_Trap.pdf --json  # one invoice, full result as JSON
```

## Run the tests

```bash
pytest
```

## Project structure

```
├── agents/
│   ├── document_agent.py       # PDF text or OCR
│   ├── matching_agent.py       # finds the purchase order
│   ├── discrepancy_agent.py    # compares invoice and PO
│   └── resolution_agent.py     # final recommendation
├── data/
│   ├── invoices/               # 9 sample invoice PDFs
│   └── purchase_orders.json    # purchase order database
├── scripts/
│   └── make_sample_invoices.py # generates invoices 6–9
├── utils/
│   ├── ocr.py                  # Tesseract OCR
│   ├── pdf_utils.py            # text extraction and page rendering
│   ├── basic_field_parser.py   # invoice number, date, PO, totals
│   └── line_item_parser.py     # item rows
├── workflows/
│   └── workflow.py             # LangGraph graph with conditional routing
├── tests/
│   ├── test_agents.py          # unit tests for matching, discrepancy, resolution
│   ├── test_app.py             # Streamlit AppTest checks
│   ├── test_parsers.py         # unit tests for field and line-item parsers
│   ├── test_pipeline.py        # end-to-end tests for all 9 sample invoices
│   └── test_robustness.py      # bad-input and missing-Tesseract tests
├── app.py                      # Streamlit demo app
├── main.py
├── packages.txt                # system package (tesseract-ocr) for Streamlit Cloud
├── requirements.txt
└── requirements-dev.txt
```

## Limitations

- The parsers are tuned to the invoice layouts in `data/invoices`. The 9 sample results show the rules work on those layouts, not general accuracy on real-world invoices. A different layout (other currency, other unit names, other column format) needs new patterns.
- Only PDF files are supported.
- The purchase orders come from one JSON file, not a real ERP or database.
- There is no AI model. A language model could help with unusual layouts, but it is not used here.

## Tech stack

| Library | Purpose |
|---------|---------|
| langgraph | Agent graph with conditional routing |
| pdfplumber | PDF text extraction |
| pypdfium2 | Rendering PDF pages to images |
| pytesseract | OCR for scanned invoices |
| streamlit | Interactive demo UI |
| pytest | Tests |

## Author

Ishaan Chowdhury · [@ishaanchowdhury1](https://github.com/ishaanchowdhury1)
