"""RAG: chunk policy docs, embed them, store in pgvector, retrieve with sources."""
import pathlib
import psycopg2
from google import genai
from google.genai import types

from app.config import GEMINI_API_KEY, EMBED_MODEL, EMBED_DIM, DATABASE_URL

DOCS_DIR = pathlib.Path(__file__).resolve().parent.parent / "docs"


def chunk_markdown(text: str):
    """Split a markdown file into (heading, body) chunks on '## ' headings."""
    chunks, heading, lines = [], "Overview", []
    for line in text.splitlines():
        if line.startswith("## "):
            if lines:
                chunks.append((heading, "\n".join(lines).strip()))
            heading, lines = line[3:].strip(), []
        elif not line.startswith("# "):
            lines.append(line)
    if lines:
        chunks.append((heading, "\n".join(lines).strip()))
    return [(h, b) for h, b in chunks if b]


def _embed(client, texts, task_type):
    resp = client.models.embed_content(
        model=EMBED_MODEL,
        contents=texts,
        config=types.EmbedContentConfig(
            task_type=task_type, output_dimensionality=EMBED_DIM
        ),
    )
    return [e.values for e in resp.embeddings]


def _vec(values):
    return "[" + ",".join(str(v) for v in values) + "]"


def ingest():
    client = genai.Client(api_key=GEMINI_API_KEY)
    rows = []
    for path in sorted(DOCS_DIR.glob("*.md")):
        for heading, body in chunk_markdown(path.read_text()):
            rows.append((path.name, heading, body))
    vectors = _embed(client, [f"{h}\n{b}" for _, h, b in rows], "RETRIEVAL_DOCUMENT")
    with psycopg2.connect(DATABASE_URL) as conn, conn.cursor() as cur:
        cur.execute("TRUNCATE doc_chunks")
        for (src, h, b), v in zip(rows, vectors):
            cur.execute(
                "INSERT INTO doc_chunks (source, heading, content, embedding) "
                "VALUES (%s, %s, %s, %s::vector)",
                (src, h, b, _vec(v)),
            )
    print(f"Ingested {len(rows)} chunks from {DOCS_DIR}")


def search_policies(query: str) -> str:
    """Search HR and IT policy documents. Returns the top matching passages,
    each labelled with its source file. Use this for any policy question."""
    client = genai.Client(api_key=GEMINI_API_KEY)
    qv = _embed(client, [query], "RETRIEVAL_QUERY")[0]
    with psycopg2.connect(DATABASE_URL) as conn, conn.cursor() as cur:
        cur.execute(
            "SELECT source, heading, content FROM doc_chunks "
            "ORDER BY embedding <=> %s::vector LIMIT 3",
            (_vec(qv),),
        )
        hits = cur.fetchall()
    return "\n\n".join(f"[source: {s} | {h}]\n{c}" for s, h, c in hits)


if __name__ == "__main__":
    ingest()
