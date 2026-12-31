from app.database.queries import add_chat, get_chat_history
import logging

logger = logging.getLogger(__name__)
# Insert a sample conversation
add_chat(
    "What is Python?",
    "Python is a high-level programming language."
)

# Retrieve chat history
chats = get_chat_history()

for chat in chats:
    logger.info("Chat: %s", dict(chat))