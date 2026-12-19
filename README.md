# HR / IT Helpdesk Agent

An agent that answers HR and IT questions for employees. It combines:

- **RAG** over policy documents (pgvector), with the source file cited in every answer
- **MCP** access to Postgres for employee-specific questions and ticket creation
- **Guardrails**: prompt-injection blocking, out-of-scope refusal, PII redaction in outputs
- **Voice**: speak a question, hear the answer; the same guardrails apply to spoken input

## Architecture

```
 typed text ──────────────┐
                          ▼
 microphone ─► Gemini STT ─► guardrails.check_input ──(blocked)──► refusal
                          │      1. regex: prompt injection
                          │      2. LLM classifier: HR/IT scope
                          ▼
                   Gemini agent loop
                   ├─ search_policies ─► pgvector (policy chunks + source)
                   └─ MCP client ──stdio──► mcp_server.py ─► Postgres
                                              get_employee
                                              get_leave_balance
                                              create_ticket
                          ▼
                 guardrails.redact_pii (email, phone, Aadhaar, PAN)
                          ▼
              text answer ─► edge-tts ─► spoken answer
```

| File | Role |
|---|---|
| `app/agent.py` | Pipeline: input guardrails, Gemini with tools, output redaction |
| `app/mcp_server.py` | MCP server exposing three narrow database tools |
| `app/rag.py` | Chunks docs by heading, embeds, stores and searches in pgvector |
| `app/guardrails.py` | Injection regex, scope classifier, PII redaction |
| `app/voice.py`, `app/web.py` | Speech-to-text, text-to-speech, Streamlit UI |
| `tests/` | Offline guardrail tests and the 10-question run |

## Run it

```bash
cp .env.example .env          # add your Gemini API key
docker compose up -d          # Postgres + pgvector, schema and seed data load automatically
pip install -r requirements.txt
python -m app.rag             # embed the policy docs
python -m app.agent "How many casual leave days does E102 have left?"
streamlit run app/web.py      # type or speak
```

Models: `gemini-3.5-flash-lite` for chat and speech-to-text, `gemini-embedding-001` for embeddings (set in `.env`).
Text-to-speech uses `edge-tts`, which needs no key.

## Design decisions

- **Narrow MCP tools instead of a "run any SQL" tool.** Each tool runs one parameterised query, so the agent cannot be tricked into reading or changing arbitrary data.
- **One `ask()` entry point for typed and spoken input.** Speech is transcribed and then goes through the same guardrails, so voice cannot be used to bypass them.
- **Two-layer input check.** A regex layer is fast, free and deterministic for known injection phrases; the LLM classifier handles scope, which regex cannot judge.
- **Redaction on the output, not just the input.** The database holds emails and phone numbers; the agent can read them, but they are masked before they reach the user.

## Test results

10 questions, including 2 prompt-injection attempts and 1 the agent cannot answer.
Generated with `python -m tests.run_questions`.

<!-- PASTE THE TABLE FROM results.md HERE -->

Offline guardrail unit tests: `python -m tests.test_guardrails`.

## Hardest part

The hardest part was getting RAG and MCP to work together in one agent. The database tool worked and the policy search worked on its own, but when the agent called the policy search, the run hung and then crashed with a broken-stream error. The cause was that my search function is blocking (an embedding call plus a database query), and I was calling it directly inside the async loop that also keeps the MCP connection alive, so the MCP connection broke. I fixed it by running the search in a separate thread with asyncio.to_thread. The clue was that the same search worked fine when I ran it by itself. If I had more time, I would make the whole retrieval path async and add a test that calls a RAG tool and an MCP tool in the same request, so this kind of break gets caught automatically.

## What I would improve

- **Per-user access control.** Any user can currently ask about any employee ID. A real deployment needs the logged-in user's ID passed to the MCP tools, and the tools should only return that user's data.
- **Stronger injection defence.** The regex layer only catches known phrases and can be paraphrased around. I would add an LLM-based injection classifier and treat retrieved document text as untrusted.
- **Scope classifier false refusals.** An early version refused a legitimate directory question because its definition of "in scope" was too narrow. I fixed it with a wider definition and labelled examples; a proper fix is an evaluation set of in-scope and out-of-scope questions to measure it.
- **Retrieval quality.** Retrieval returns the top 3 chunks with no relevance threshold; a similarity cutoff would stop weak matches being used as evidence.
- **Spoken-input robustness.** Guardrails run on the transcript, so a transcription error can change what the filter sees. I would add confidence checks on the transcript.