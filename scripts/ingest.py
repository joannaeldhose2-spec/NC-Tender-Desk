from app.database.queries import add_document, delete_document

import hashlib

import chromadb
from app.services.extractors import extract_sections
from app.utils.embeddings import generate_embeddings


# ==========================================
# CHROMADB CONNECTION
# ==========================================

client = chromadb.PersistentClient(path="database")

collection = client.get_or_create_collection(
    name="bidscope_documents"
)


# ==========================================
# SPLIT TEXT INTO CHUNKS
# ==========================================

def split_into_chunks(text, chunk_size=100, overlap=20):

    words = text.split()

    chunks = []

    start = 0

    while start < len(words):

        end = start + chunk_size

        chunk = " ".join(words[start:end])

        chunks.append(chunk)

        if end >= len(words):
            break

        start = end - overlap

    return chunks


# ==========================================
# PROCESS AN UPLOADED FILE
# ==========================================

def add_pdf_to_database(file_name, file_bytes):

    # Unique ID based on file content
    file_id = hashlib.sha256(file_bytes).hexdigest()

    chunks = []
    metadatas = []

    chunk_number = 1

    # Each section is a page, a block of table rows, or a whole text file
    for location, text, is_table in extract_sections(file_name, file_bytes):

        if not text.strip():
            continue

        # Table blocks are already small, so keep their rows intact
        section_chunks = [text] if is_table else split_into_chunks(text)

        for chunk in section_chunks:

            chunks.append(chunk)

            metadatas.append({
                "source": file_name,
                "file_id": file_id,
                "page": location,
                "chunk": chunk_number
            })

            chunk_number += 1

    if not chunks:

        raise ValueError(
            "No readable text found in this file."
        )

    # Generate embeddings
    embeddings = generate_embeddings(chunks)

    embeddings = [
        vector.tolist() if hasattr(vector, "tolist") else list(vector)
        for vector in embeddings
    ]

    # Generate unique chunk IDs
    ids = [
        file_id + "_chunk_" + str(i + 1)
        for i in range(len(chunks))
    ]

    # Store chunks and page metadata
    collection.upsert(
        ids=ids,
        documents=chunks,
        embeddings=embeddings,
        metadatas=metadatas
    )

    # Store document details in SQLite
    add_document(file_name, file_id)

    return len(chunks)


# ==========================================
# DELETE A FILE AND ITS CHUNKS
# ==========================================

def delete_pdf_from_database(file_id):

    stored_data = collection.get(
        include=["metadatas"]
    )

    ids_to_delete = []

    stored_ids = stored_data.get("ids") or []

    stored_metadatas = stored_data.get("metadatas") or []

    for chunk_id, metadata in zip(
        stored_ids,
        stored_metadatas
    ):

        if (
            chunk_id.startswith(file_id + "_chunk_")
            or (
                metadata
                and metadata.get("file_id") == file_id
            )
        ):

            ids_to_delete.append(chunk_id)

    if ids_to_delete:

        collection.delete(
            ids=ids_to_delete
        )

    delete_document(file_id)

    return len(ids_to_delete)