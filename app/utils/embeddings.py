
from chromadb.utils.embedding_functions import DefaultEmbeddingFunction
import logging

logger = logging.getLogger(__name__)

# Create the embedding function
embedding_function = DefaultEmbeddingFunction()


# Function to convert text into embeddings
def generate_embeddings(texts):

    embeddings = embedding_function(texts)

    return embeddings


# Test with sample sentences
if __name__ == "__main__":

    sample_texts = [
        "A variable stores a value.",
        "A loop repeats instructions."
    ]

    vectors = generate_embeddings(sample_texts)

    logger.info("Number of texts: %s", len(sample_texts))
    logger.info("Number of embeddings: %s", len(vectors))
    logger.info("Length of first vector: %s", len(vectors[0]))
    logger.info("First 5 values: %s", vectors[0][:5])