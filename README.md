## RAG Backend 

## What is this?

This is a backend system that lets you:

1. **Upload your documents** (PDF or TXT)
2. **Chat with them** — ask questions and get answers pulled directly from your files
3. **Book an interview** — just tell the bot you want to book one and it collects your details through conversation

Everything runs **locally on your machine**. No OpenAI. No API keys. No internet needed after setup.

---

## The Problem It Solves

Normal LLMs (like ChatGPT) only know what they were trained on.
They cannot answer questions about *your* specific documents.

**RAG fixes this.** RAG stands for **Retrieval-Augmented Generation**.

Instead of asking the AI to answer from memory, we:
1. Search your documents for the relevant pieces
2. Hand those pieces to the AI as context
3. The AI answers *from your content*, not from guesswork

---

## API Endpoints at a Glance

### Document Ingestion
```
POST   /documents/upload      Upload a PDF or TXT file
GET    /documents/            List all uploaded documents
GET    /documents/{id}        Get one document's details
DELETE /documents/{id}        Delete a document
```

### Chat & Booking
```
POST   /chat/                     Send a message, get an answer
GET    /chat/{session_id}/history  View conversation history
DELETE /chat/{session_id}          Clear a conversation
GET    /chat/{session_id}/bookings View bookings from a session
```

---
## Running It

```bash
# 1. Pull the local AI models 
ollama pull llama3.2
ollama pull nomic-embed-text

# 2. Start the databases
docker-compose up -d

# 3. Install Python packages
pip install -r Requirements.txt

# 4. Start the server
uvicorn app.main:app --reload

# 5. Open the interactive docs
# http://localhost:8000/docs
```

---
