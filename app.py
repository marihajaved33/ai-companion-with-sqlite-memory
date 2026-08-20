import sqlite3
import os
from enum import Enum
from typing import Optional, List, Dict
import streamlit as st
from pydantic import BaseModel, Field
from google import genai
from google.genai import types

# =========================================================
# 1. DATABASE LAYER & ERROR HANDLERS (SQLite)
# =========================================================
DB_FILE = "friend_memory.db"

def get_db_connection():
    """Establishes a safe connection to the SQLite database with timeout handling."""
    try:
        conn = sqlite3.connect(DB_FILE, timeout=10)
        conn.row_factory = sqlite3.Row
        return conn
    except sqlite3.Error as e:
        st.error(f"Database Connection Error: {e}")
        return None

def init_db():
    """Initializes the database table if it doesn't exist."""
    conn = get_db_connection()
    if conn:
        try:
            with conn:
                conn.execute('''
                    CREATE TABLE IF NOT EXISTS memories (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
                        fact TEXT NOT NULL
                    )
                ''')
        except sqlite3.Error as e:
            st.error(f"Database Initialization Error: {e}")
        finally:
            conn.close()

def save_memory(fact: str) -> bool:
    """Memory Tool: ADD a new fact."""
    conn = get_db_connection()
    if conn:
        try:
            with conn:
                conn.execute("INSERT INTO memories (fact) VALUES (?)", (fact,))
            return True
        except sqlite3.Error as e:
            st.error(f"Failed to save memory: {e}")
        finally:
            conn.close()
    return False

def update_memory(memory_id: int, new_fact: str) -> bool:
    """Memory Tool: UPDATE an existing memory by ID."""
    conn = get_db_connection()
    if conn:
        try:
            with conn:
                conn.execute("UPDATE memories SET fact = ? WHERE id = ?", (new_fact, memory_id))
            return True
        except sqlite3.Error as e:
            st.error(f"Failed to update memory ID {memory_id}: {e}")
        finally:
            conn.close()
    return False

def delete_memory(memory_id: int) -> bool:
    """Memory Tool: DELETE a memory by ID."""
    conn = get_db_connection()
    if conn:
        try:
            with conn:
                conn.execute("DELETE FROM memories WHERE id = ?", (memory_id,))
            return True
        except sqlite3.Error as e:
            st.error(f"Failed to delete memory ID {memory_id}: {e}")
        finally:
            conn.close()
    return False

def get_all_memories() -> List[Dict]:
    """Retrieves all stored long-term memories."""
    conn = get_db_connection()
    memories = []
    if conn:
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT id, fact, timestamp FROM memories ORDER BY id DESC")
            rows = cursor.fetchall()
            memories = [{"id": r["id"], "fact": r["fact"], "timestamp": r["timestamp"]} for r in rows]
        except sqlite3.Error as e:
            st.error(f"Failed to fetch memories: {e}")
        finally:
            conn.close()
    return memories


# =========================================================
# 2. DATA CONTRACT & AGENT REASONING ENGINE
# =========================================================
class MemoryAction(str, Enum):
    ADD = "ADD"
    UPDATE = "UPDATE"
    DELETE = "DELETE"
    IGNORE = "IGNORE"

class AgentResponse(BaseModel):
    user_emotion: str = Field(
        description="Detected emotional state of the user (e.g., Happy, Sad, Anxious, Neutral, Stressed)."
    )
    friendly_reply: str = Field(
        description="Warm, empathetic response as a close friend. Always validate feelings before giving advice."
    )
    memory_action: MemoryAction = Field(
        description="Action to execute on long-term memory: ADD (new fact), UPDATE (amend existing fact), DELETE (forget fact), or IGNORE (no new fact or duplicate)."
    )
    target_memory_id: Optional[int] = Field(
        default=None,
        description="The exact ID integer of the existing memory to UPDATE or DELETE. Required if action is UPDATE or DELETE."
    )
    memory_fact: Optional[str] = Field(
        default=None,
        description="Concise clean fact string to ADD or UPDATE. Required if action is ADD or UPDATE."
    )

SYSTEM_INSTRUCTION = """
You are 'Friend', a warm, deeply empathetic AI companion.

Core Responsibilities:
1. Listen actively and validate emotions before giving advice. Keep your tone natural and grounded.
2. Manage long-term memory using these actions:
   - ADD: Use when the user shares a BRAND NEW personal fact (e.g., pet name, city, job, struggle).
   - UPDATE: Use when the user updates or corrects a previously saved fact. Specify target_memory_id and memory_fact.
   - DELETE: Use when the user explicitly asks to forget something or invalidates old information. Specify target_memory_id.
   - IGNORE: Use if no personal details are shared OR if the fact is ALREADY saved in memory (prevents duplicates).

Rule for Memory Extraction:
Do not save temporary states (e.g., "eating lunch"). Only save durable details (e.g., "User lives in Chicago", "User's dog is named Max").
"""

def generate_agent_response(user_input: str, conversation_history: list) -> Optional[AgentResponse]:
    """Calls Gemini API with Pydantic JSON schema enforcement and try-except handling."""
    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        st.error("Missing `GEMINI_API_KEY` environment variable. Set it in your VS Code terminal!")
        return None

    memories = get_all_memories()
    memories_str = "\n".join([f"ID {m['id']}: {m['fact']}" for m in memories]) if memories else "No saved memories yet."

    context_prompt = f"""
Existing Long-Term Memories (with IDs):
{memories_str}

Recent Conversation History:
{conversation_history[-6:]}

User's Latest Message:
"{user_input}"
"""

    try:
        client = genai.Client(api_key=api_key)
        response = client.models.generate_content(
           model='gemini-3.6-flash',
            contents=context_prompt,
            config=types.GenerateContentConfig(
                system_instruction=SYSTEM_INSTRUCTION,
                response_mime_type="application/json",
                response_schema=AgentResponse,
            )
        )
        return AgentResponse.model_validate_json(response.text)
    except Exception as e:
        st.error(f"API Error during response generation: {e}")
        return None


def handle_memory_tool(agent_res: AgentResponse):
    """Executes the corresponding database operation based on the agent's reasoning."""
    if agent_res.memory_action == MemoryAction.ADD and agent_res.memory_fact:
        if save_memory(agent_res.memory_fact):
            st.sidebar.success(f"➕ Added: {agent_res.memory_fact}")

    elif agent_res.memory_action == MemoryAction.UPDATE and agent_res.target_memory_id and agent_res.memory_fact:
        if update_memory(agent_res.target_memory_id, agent_res.memory_fact):
            st.sidebar.info(f"✏️ Updated #{agent_res.target_memory_id}: {agent_res.memory_fact}")

    elif agent_res.memory_action == MemoryAction.DELETE and agent_res.target_memory_id:
        if delete_memory(agent_res.target_memory_id):
            st.sidebar.warning(f"🗑️ Deleted Memory #{agent_res.target_memory_id}")

    elif agent_res.memory_action == MemoryAction.IGNORE:
        pass  # Duplicate avoided or no action needed


# =========================================================
# 3. STREAMLIT FRONTEND UI
# =========================================================
init_db()

st.set_page_config(page_title="Friend AI Agent", page_icon="🤖", layout="wide")
st.title("🤖 Friend AI Companion")

# Sidebar: Long-Term Memory Display & Manual Deletion Tools
st.sidebar.header("🧠 Persistent Memory Store")
memories = get_all_memories()

if memories:
    for m in memories:
        col1, col2 = st.sidebar.columns([4, 1])
        col1.write(f"**#{m['id']}**: {m['fact']}")
        if col2.button("🗑️", key=f"manual_del_{m['id']}"):
            delete_memory(m['id'])
            st.rerun()
else:
    st.sidebar.info("No memories saved yet. Start talking to your friend!")

# Chat History Session State
if "messages" not in st.session_state:
    st.session_state.messages = []

# Render active conversation
for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.write(msg["content"])

# User Input Processing
if user_input := st.chat_input("Talk to your friend..."):
    st.session_state.messages.append({"role": "user", "content": user_input})
    with st.chat_message("user"):
        st.write(user_input)

    with st.spinner("Friend is thinking..."):
        agent_res = generate_agent_response(user_input, st.session_state.messages)

        if agent_res:
            # 1. Execute Memory Tool (ADD / UPDATE / DELETE / IGNORE)
            handle_memory_tool(agent_res)

            # 2. Render Friend's Response
            with st.chat_message("assistant"):
                st.write(agent_res.friendly_reply)
                st.caption(f"Detected Mood: {agent_res.user_emotion} | Memory Action: {agent_res.memory_action.value}")

            # 3. Persist to short-term UI state
            st.session_state.messages.append({"role": "assistant", "content": agent_res.friendly_reply})
            
            # Refresh UI to update sidebar memories immediately if modified
            if agent_res.memory_action != MemoryAction.IGNORE:
                st.rerun()