# Hybrid RAG Cafe Complaints

Standalone Chai House Cafe complaint-classification demo with:

- customer complaint chatbot page
- owner complaint dashboard
- lightweight hybrid retrieval style classification
- SQLite storage

## Run

```powershell
python -m venv .venv
. .\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python -m uvicorn app.main:app --reload
```

## URLs

- Customer page: `http://127.0.0.1:8000/chat`
- Owner dashboard: `http://127.0.0.1:8000/dashboard/complaints`
