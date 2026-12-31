import os
import logging
import chromadb

from datetime import date
from dotenv import load_dotenv
from openai import OpenAI

from app.utils.embeddings import generate_embeddings


logger = logging.getLogger(__name__)


# ==========================================
# CHROMADB CONNECTION
# ==========================================

client = chromadb.PersistentClient(path="database")

collection = client.get_or_create_collection(
    name="bidscope_documents"
)


# ==========================================
# STEP 1: RETRIEVE RELEVANT CHUNKS
# ==========================================

def retrieve_chunks(question, n_results=20):

    if collection.count() == 0:
        return []

    question_embedding = generate_embeddings([question])[0]

    results = collection.query(
        query_embeddings=[question_embedding.tolist()],
        n_results=min(n_results, collection.count()),
        include=["documents", "metadatas", "distances"]
    )

    documents = results.get("documents") or [[]]
    metadatas = results.get("metadatas") or [[]]

    retrieved_chunks = []

    if not documents or not documents[0]:
        return []

    for document, metadata in zip(
        documents[0],
        metadatas[0]
    ):

        metadata = metadata or {}

        retrieved_chunks.append({
            "text": document,
            "source": metadata.get("source", "Unknown document"),
            "page": metadata.get("page", "Unknown"),
            "chunk": metadata.get("chunk", "Unknown")
        })

    return retrieved_chunks


# ==========================================
# STEP 2: GENERATE AN ANSWER USING GROQ
# ==========================================

def generate_answer(question, retrieved_chunks):

    load_dotenv()

    api_key = os.getenv("GROQ_API_KEY")

    if not api_key:
        raise ValueError("Groq API key not found in .env")

    model = os.getenv(
        "GROQ_MODEL",
        "openai/gpt-oss-20b"
    )

    llm = OpenAI(
        api_key=api_key,
        base_url="https://api.groq.com/openai/v1"
    )

    # Include source information in the AI context
    context_parts = []

    for chunk in retrieved_chunks:

        context_parts.append(
            f"""
            Source: {chunk['source']}
            Page: {chunk['page']}

            Content:
            {chunk['text']}
            """
        )

    context = "\n\n".join(context_parts)

    response = llm.chat.completions.create(
        model=model,

        messages=[
            {
                "role": "system",
                "content": (
                    "You are NC TenderDesk, an AI-powered tender "
                    "document analysis assistant. "
                    "Answer questions using only the supplied "
                    "document context. "
                    "Be clear, professional and accurate. "
                    "Never invent prices, dates, requirements "
                    "or other tender information. "
                    "If information is unavailable, clearly "
                    "state that the supplied documents do not "
                    "contain that information. "
                    "Do not invent page references. "
                    "Before answering, check every document in the "
                    "context. If the question does not say which "
                    "quotation and there are several, list the answer "
                    "for EVERY quotation with its supplier and "
                    "quotation number, and say which ones do not "
                    "give it. "
                    "Cite only the file and page you actually used. "
                    "Do not use HTML tags. "
                    "Dates in Henkel quotations are written as "
                    "month/day/year. "
                    f"Today's date is {date.today():%d %B %Y}."
                )
            },

            {
                "role": "user",
                "content": f"""
                Document context:

                {context}

                Question:

                {question}

                Provide a clear and accurate answer.
                """
            }
        ]
    )

    return response.choices[0].message.content


# ==========================================
# STEP 3: TEST THE RAG SYSTEM
# ==========================================

if __name__ == "__main__":

    question = "What is the grand total of the quotation?"

    logger.info("Searching tender documents...")

    chunks = retrieve_chunks(question)

    logger.info("Retrieved %s chunks", len(chunks))

    for chunk in chunks:

        logger.info(
            "Source: %s | Page: %s",
            chunk["source"],
            chunk["page"]
        )

    if chunks:

        answer = generate_answer(question, chunks)

        logger.info("AI Answer: %s", answer)

    else:

        logger.info("No relevant document information found.")