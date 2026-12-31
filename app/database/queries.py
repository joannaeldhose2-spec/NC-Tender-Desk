
import uuid

from app.database.connection import get_connection


# ==========================================
# CREATE DATABASE TABLES
# ==========================================

def create_tables():

    connection = get_connection()
    cursor = connection.cursor()

    # Documents table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS documents (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            file_name TEXT NOT NULL,
            file_id TEXT UNIQUE,
            uploaded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # Conversations table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS conversations (
            chat_id TEXT PRIMARY KEY,
            title TEXT DEFAULT 'New Chat',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # Messages table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            chat_id TEXT NOT NULL,
            role TEXT NOT NULL,
            content TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (chat_id)
                REFERENCES conversations(chat_id)
                ON DELETE CASCADE
        )
    """)

    # Old chat history table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS chat_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            question TEXT NOT NULL,
            answer TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # Migration tracking table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS migrations (
            migration_name TEXT PRIMARY KEY
        )
    """)

    # Migrate old chat history only once
    cursor.execute("""
        SELECT migration_name
        FROM migrations
        WHERE migration_name = 'chat_history_migration'
    """)

    migrated = cursor.fetchone()

    if not migrated:

        cursor.execute("""
            SELECT * FROM chat_history
            ORDER BY id ASC
        """)

        old_chats = cursor.fetchall()

        if old_chats:

            legacy_id = "chat_legacy"

            cursor.execute("""
                INSERT OR IGNORE INTO conversations
                (chat_id, title)
                VALUES (?, ?)
            """, (legacy_id, "Previous Chat History"))

            for chat in old_chats:

                cursor.execute("""
                    INSERT INTO messages
                    (chat_id, role, content, created_at)
                    VALUES (?, ?, ?, ?)
                """, (
                    legacy_id,
                    "user",
                    chat[1],
                    chat[3]
                ))

                cursor.execute("""
                    INSERT INTO messages
                    (chat_id, role, content, created_at)
                    VALUES (?, ?, ?, ?)
                """, (
                    legacy_id,
                    "assistant",
                    chat[2],
                    chat[3]
                ))

        cursor.execute("""
            INSERT INTO migrations (migration_name)
            VALUES ('chat_history_migration')
        """)

    connection.commit()
    connection.close()


# ==========================================
# DOCUMENT FUNCTIONS
# ==========================================

def add_document(file_name, file_id):

    connection = get_connection()

    connection.execute("""
        INSERT OR IGNORE INTO documents
        (file_name, file_id)
        VALUES (?, ?)
    """, (file_name, file_id))

    connection.commit()
    connection.close()


def get_documents():

    connection = get_connection()

    documents = connection.execute("""
        SELECT * FROM documents
        ORDER BY uploaded_at DESC
    """).fetchall()

    connection.close()

    return documents


def update_document(file_id, new_name):

    connection = get_connection()

    connection.execute("""
        UPDATE documents
        SET file_name = ?
        WHERE file_id = ?
    """, (new_name, file_id))

    connection.commit()
    connection.close()


def delete_document(file_id):

    connection = get_connection()

    connection.execute("""
        DELETE FROM documents
        WHERE file_id = ?
    """, (file_id,))

    connection.commit()
    connection.close()


# ==========================================
# MULTI-CHAT FUNCTIONS
# ==========================================

def create_chat():

    connection = get_connection()

    chat_id = "chat_" + str(uuid.uuid4())

    connection.execute("""
        INSERT INTO conversations (chat_id, title)
        VALUES (?, ?)
    """, (chat_id, "New Chat"))

    connection.commit()
    connection.close()

    return chat_id


def get_chats():

    connection = get_connection()

    chats = connection.execute("""
        SELECT chat_id, title, created_at
        FROM conversations
        ORDER BY created_at DESC, rowid DESC
    """).fetchall()

    connection.close()

    return chats


def get_chat_messages(chat_id):

    connection = get_connection()

    messages = connection.execute("""
        SELECT role, content, created_at
        FROM messages
        WHERE chat_id = ?
        ORDER BY id ASC
    """, (chat_id,)).fetchall()

    connection.close()

    return messages


def add_chat(*args):

    # New multi-chat format
    if len(args) == 3:

        chat_id, question, answer = args

        connection = get_connection()

        connection.execute("""
            INSERT INTO messages
            (chat_id, role, content)
            VALUES (?, ?, ?)
        """, (chat_id, "user", question))

        connection.execute("""
            INSERT INTO messages
            (chat_id, role, content)
            VALUES (?, ?, ?)
        """, (chat_id, "assistant", answer))

        title = question.strip()[:40] or "New Chat"

        connection.execute("""
            UPDATE conversations
            SET title = ?
            WHERE chat_id = ? AND title = 'New Chat'
        """, (title, chat_id))

        connection.commit()
        connection.close()

    # Old backend format
    elif len(args) == 2:

        question, answer = args

        connection = get_connection()

        connection.execute("""
            INSERT INTO chat_history (question, answer)
            VALUES (?, ?)
        """, (question, answer))

        connection.commit()
        connection.close()

    else:
        raise TypeError(
            "add_chat expects either 2 or 3 arguments"
        )


def get_chat_history():

    connection = get_connection()

    chats = connection.execute("""
        SELECT * FROM chat_history
        ORDER BY id DESC
    """).fetchall()

    connection.close()

    return chats


# ==========================================
# CLEAR CHAT
# ==========================================

def clear_chat(chat_id):

    connection = get_connection()

    connection.execute("""
        DELETE FROM messages
        WHERE chat_id = ?
    """, (chat_id,))

    connection.execute("""
        UPDATE conversations
        SET title = 'New Chat'
        WHERE chat_id = ?
    """, (chat_id,))

    connection.commit()
    connection.close()


# ==========================================
# DELETE COMPLETE CHAT
# ==========================================

def delete_chat(chat_id):

    connection = get_connection()

    connection.execute("""
        DELETE FROM messages
        WHERE chat_id = ?
    """, (chat_id,))

    connection.execute("""
        DELETE FROM conversations
        WHERE chat_id = ?
    """, (chat_id,))

    connection.commit()
    connection.close()


# ==========================================
# DELETE EMPTY CHATS
# ==========================================

def delete_empty_chats():

    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        SELECT chat_id
        FROM conversations
        WHERE NOT EXISTS (
            SELECT 1
            FROM messages
            WHERE messages.chat_id = conversations.chat_id
        )
    """)

    empty_chats = [
        row[0] for row in cursor.fetchall()
    ]

    cursor.execute("""
        DELETE FROM conversations
        WHERE NOT EXISTS (
            SELECT 1
            FROM messages
            WHERE messages.chat_id = conversations.chat_id
        )
    """)

    connection.commit()
    connection.close()

    return empty_chats
