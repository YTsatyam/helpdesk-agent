# HR / IT Helpdesk Agent

Agent with RAG over policy docs, MCP access to Postgres, guardrails, and a voice interface.

## Run it
1. `cp .env.example .env` and paste your Gemini API key
2. `docker compose up -d`
3. `pip install -r requirements.txt`
4. `python -m app.rag` (embeds the policy docs into pgvector)
5. `streamlit run app/web.py`

## Architecture
(fill in: diagram + 5 lines on each part)

## Test questions and real answers
(paste output of `python -m tests.run_questions` here)

## Hardest part / what I'd improve
(fill in at the end, be specific)
