# AI Recruitment Platform — Starter

First vertical slice: upload PDF/DOCX/XLSX/image → extract candidate information → return an application autofill payload.

## Run locally

Windows PowerShell:

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Open:
- http://127.0.0.1:8000/demo
- http://127.0.0.1:8000/docs
- http://127.0.0.1:8000/health

## Next production layers

S3 presigned uploads → Redis worker → MongoDB Atlas → structured LLM gateway → Qwen3 embeddings → Atlas hybrid retrieval → reranker → deterministic requirements → evidence → ranking.
