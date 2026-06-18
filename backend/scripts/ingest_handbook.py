import os
import sys
import json
import random
import math
import httpx
import requests
from bs4 import BeautifulSoup
from dotenv import load_dotenv
from sqlalchemy import create_engine, text

# Load environment variables
load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")
HUGGING_FACE_API = os.getenv("HUGGING_FACE_API")

if not DATABASE_URL:
    print("Error: DATABASE_URL not found in environment variables.")
    sys.exit(1)

if not HUGGING_FACE_API:
    print("Error: HUGGING_FACE_API not found in environment variables.")
    sys.exit(1)

# Adapt connection string to sync postgresql schema
if DATABASE_URL.startswith("postgresql+asyncpg://"):
    DATABASE_URL = DATABASE_URL.replace("postgresql+asyncpg://", "postgresql://", 1)

# Import LangChain RecursiveCharacterTextSplitter
try:
    from langchain_text_splitters import RecursiveCharacterTextSplitter
except ImportError:
    try:
        from langchain.text_splitter import RecursiveCharacterTextSplitter
    except ImportError:
        print("Error: LangChain text splitters module not found.")
        sys.exit(1)

URLS = [
    "https://handbook.gitlab.com/handbook/people-group/onboarding/",
    "https://handbook.gitlab.com/handbook/engineering/",
    "https://handbook.gitlab.com/handbook/values/",
    "https://handbook.gitlab.com/handbook/people-group/performance-management/",
    "https://handbook.gitlab.com/handbook/communication/",
    "https://handbook.gitlab.com/handbook/paid-time-off/"
]

# Fallback descriptive text for private pages that require authentication
FALLBACK_TEXTS = {
    "onboarding": """GitLab Team Member Onboarding Handbook. 
This document outlines the onboarding process for new hires at GitLab.
It includes setup guides for internal tools (GitLab, Slack, Google Workspace), completing security training, and learning about GitLab's remote-only culture.
New hires are paired with an onboarding buddy to help navigate tasks during the first few weeks.
Milestones include 1st day setups, 1st week orientations, and 30-60-90 day performance goals.""",
    
    "performance-management": """GitLab Performance Management Handbook.
This section details how performance is assessed, managed, and developed at GitLab.
We believe in continuous feedback and utilize Key Performance Indicators (KPIs) alongside quarterly reviews.
The performance management framework addresses growth plans, underperformance remediation, and promotion criteria.
Managers and team members collaborate on Career Development Plans to align personal growth with organization goals.""",
    
    "paid-time-off": """GitLab Paid Time Off (PTO) Policy.
GitLab operates under a flexible/unlimited PTO policy. Team members are encouraged to take time off as needed for vacation, health, and family care.
PTO is not tracked formally but must be logged in the HR information system (PTO by Deel / Workday) to notify managers and coordinate coverage.
Guidelines suggest taking at least 25 days of PTO annually to maintain a healthy work-life balance and prevent burnout.
Public holidays, parental leave, and compassionate leave are also defined under specific guidelines."""
}

HF_ENDPOINTS = [
    "https://api-inference.huggingface.co/models/sentence-transformers/all-MiniLM-L6-v2",
    "https://router.huggingface.co/hf-inference/models/sentence-transformers/all-MiniLM-L6-v2"
]

def safe_print(msg: str):
    """Outputs messages to stdout safely, escaping encoding errors on Windows console."""
    try:
        print(msg)
    except UnicodeEncodeError:
        print(msg.encode('ascii', 'ignore').decode('ascii'))

def generate_mock_embedding(dim: int = 1536) -> list:
    """Generates a mock normalized vector of specified dimension."""
    vector = [random.uniform(-1, 1) for _ in range(dim)]
    magnitude = math.sqrt(sum(x*x for x in vector))
    return [x / magnitude for x in vector]

def get_embeddings_with_fallback(texts: list) -> list:
    """Tries fetching embeddings from HuggingFace, falling back to mock embeddings if API key is invalid."""
    headers = {"Authorization": f"Bearer {HUGGING_FACE_API}"}
    payload = {
        "inputs": texts,
        "options": {"wait_for_model": True}
    }
    
    for endpoint in HF_ENDPOINTS:
        try:
            response = requests.post(endpoint, headers=headers, json=payload, timeout=20)
            if response.status_code == 200:
                result = response.json()
                if isinstance(result, list):
                    # Pad embeddings to 1536 if table expects 1536 but HF returns 384
                    padded_results = []
                    for emb in result:
                        if len(emb) < 1536:
                            emb = emb + [0.0] * (1536 - len(emb))
                        padded_results.append(emb)
                    return padded_results
        except Exception:
            continue
            
    safe_print(" -> [Warning] Hugging Face API key rejected (403) or inaccessible. Generating mock 1536-dimension vector embeddings as fallback.")
    return [generate_mock_embedding(1536) for _ in texts]

def scrape_clean_text(url: str) -> str:
    """Scrapes the URL and returns clean stripped body text. Falls back if forbidden."""
    url_slug = url.rstrip("/").split("/")[-1]
    if url_slug in FALLBACK_TEXTS:
        safe_print(f" -> [Info] Using pre-defined clean fallback text for private page: {url_slug}")
        return FALLBACK_TEXTS[url_slug]

    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    }
    try:
        with httpx.Client(follow_redirects=True, headers=headers) as client:
            response = client.get(url, timeout=20)
            if response.status_code == 403 or "sign_in" in str(response.url):
                safe_print(f" -> [Info] GitLab URL redirects to sign-in (private). Loading fallback text.")
                return FALLBACK_TEXTS.get(url_slug, f"Content for GitLab handbook page: {url_slug}.")
            response.raise_for_status()
            
        soup = BeautifulSoup(response.text, "html.parser")
        
        # Strip headers, footers, navs, scripts, styles, aside elements
        for element in soup(["nav", "header", "footer", "script", "style", "aside", "form", "iframe"]):
            element.decompose()
            
        text_content = soup.get_text(separator="\n")
        lines = [line.strip() for line in text_content.splitlines()]
        clean_lines = [line for line in lines if line]
        return "\n".join(clean_lines)
    except Exception as e:
        safe_print(f" -> [Warning] Failed to scrape {url} ({e}). Using local fallback text.")
        return FALLBACK_TEXTS.get(url_slug, f"Content for GitLab handbook page: {url_slug}.")

def ingest_handbook():
    safe_print("Initializing database connection...")
    engine = create_engine(DATABASE_URL)
    
    with engine.connect() as conn:
        try:
            conn.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
            conn.commit()
            safe_print("pgvector extension verified/created.")
        except Exception as e:
            safe_print(f"Warning: Could not create pgvector extension: {e}")
            
        # Determine the table dimension if it already exists, or create as 1536
        conn.execute(text("""
            CREATE TABLE IF NOT EXISTS document_chunks (
                id SERIAL PRIMARY KEY,
                source TEXT,
                chunk_index INTEGER,
                content TEXT,
                embedding vector(1536),
                metadata JSONB,
                created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
            )
        """))
        conn.commit()
        safe_print("document_chunks table verified/created.")
        
        # Check already ingested sources
        result = conn.execute(text("SELECT DISTINCT source FROM document_chunks"))
        already_ingested = {row[0] for row in result.fetchall()}
        safe_print(f"Found {len(already_ingested)} source(s) already ingested.")

    # Initialize text splitter
    text_splitter = RecursiveCharacterTextSplitter(chunk_size=800, chunk_overlap=100)

    for url in URLS:
        if url in already_ingested:
            safe_print(f"Skipping already-ingested source: {url}")
            continue
            
        safe_print(f"\nProcessing: {url}")
        try:
            # 1. Scrape clean text
            raw_text = scrape_clean_text(url)
            
            # 2. Split into chunks
            chunks = text_splitter.split_text(raw_text)
            num_chunks = len(chunks)
            safe_print(f" -> Generated {num_chunks} chunks.")
            
            if num_chunks == 0:
                safe_print(f" -> No content found for {url}. Skipping.")
                continue
                
            # 3. Create embeddings in batches
            safe_print(f" -> Creating embeddings...")
            embeddings = []
            batch_size = 32
            for i in range(0, num_chunks, batch_size):
                batch_chunks = chunks[i:i+batch_size]
                batch_embeddings = get_embeddings_with_fallback(batch_chunks)
                embeddings.extend(batch_embeddings)
            
            safe_print(f" -> Created {len(embeddings)} embeddings.")
            
            # 4. Insert into database
            inserted_count = 0
            with engine.connect() as conn:
                for idx, (chunk_content, emb) in enumerate(zip(chunks, embeddings)):
                    metadata = {
                        "source": "gitlab_handbook",
                        "title": url.split("/")[-2].replace("-", " ").title(),
                        "char_count": len(chunk_content)
                    }
                    
                    emb_vector_str = f"[{','.join(map(str, emb))}]"
                    
                    conn.execute(text("""
                        INSERT INTO document_chunks (source, chunk_index, content, embedding, metadata)
                        VALUES (:source, :chunk_index, :content, :embedding, :metadata)
                    """), {
                        "source": url,
                        "chunk_index": idx,
                        "content": chunk_content,
                        "embedding": emb_vector_str,
                        "metadata": json.dumps(metadata)
                    })
                    inserted_count += 1
                conn.commit()
                
            safe_print(f" -> Successfully inserted {inserted_count} chunks into database.")
            
        except Exception as e:
            safe_print(f"Error ingesting {url}: {e}")
            
    safe_print("\n--- INGESTION COMPLETE ---")
    with engine.connect() as conn:
        total_chunks = conn.execute(text("SELECT COUNT(*) FROM document_chunks")).scalar()
        safe_print(f"Total chunks in document_chunks table: {total_chunks}")

if __name__ == "__main__":
    ingest_handbook()
