import logging

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from app.services.rag import retrieve_chunks, generate_answer
from app.database.queries import add_chat

logger = logging.getLogger(__name__)

router = APIRouter()


class QuestionRequest(BaseModel):
    question: str


@router.post("/ask")
def ask_question(request: QuestionRequest):
    question = request.question.strip()

    if not question:
        raise HTTPException(
            status_code=400,
            detail="Question cannot be empty."
        )

    try:
        chunks = retrieve_chunks(question)

        if not chunks:
            answer = "I couldn't find relevant information in your uploaded documents."
        else:
            answer = generate_answer(question, chunks)

        add_chat(question, answer)

        return {
            "question": question,
            "answer": answer
        }

    except Exception:
        logger.exception("Failed to answer question")
        raise HTTPException(
            status_code=500,
            detail="Unable to generate an answer."
        )