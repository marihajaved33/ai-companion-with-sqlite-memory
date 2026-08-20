#  Friend AI Companion

A Streamlit-based AI companion that uses Google's Gemini API to have empathetic conversations and maintain persistent long-term memories about the user.

## Features

-  Conversational AI companion with an empathetic, friendly tone
-  Persistent long-term memory stored in SQLite
-  Automatically adds new durable user facts
-  Updates existing memories when the user corrects or changes information
-  Deletes memories when the user asks the AI to forget them
-  Avoids saving duplicate or temporary information
-  Detects the user's emotional state
-  Displays saved memories in the Streamlit sidebar
-  Allows manual deletion of saved memories
-  Uses structured Pydantic responses for reliable memory actions

## Tech Stack

- **Python**
- **Streamlit** — web interface
- **Google Gemini API** — AI response generation
- **Pydantic** — structured response validation
- **SQLite** — persistent memory storage

## Project Structure

```text
.
├── app.py
├── requirements.txt
├── README.md
└── friend_memory.db   # Created automatically when the app runs
```

## Prerequisites

Make sure you have:

- Python 3.9 or newer
- A Google Gemini API key
- Internet access for Gemini API requests

## Installation

### 1. Clone the repository

```bash
git clone https://github.com/marihajaved33/ai-companion-with-sqlite-memory.git
cd ai-companion-with-sqlite-memory
```

### 2. Create a virtual environment (recommended)

#### Windows

```bash
python -m venv venv
venv\Scripts\activate
```

#### macOS/Linux

```bash
python3 -m venv venv
source venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

## Configure the Gemini API Key

The application reads the API key from the `GEMINI_API_KEY` environment variable.

### Windows PowerShell

```powershell
$env:GEMINI_API_KEY="YOUR_GEMINI_API_KEY"
```

### Windows Command Prompt

```cmd
set GEMINI_API_KEY=YOUR_GEMINI_API_KEY
```

### macOS/Linux

```bash
export GEMINI_API_KEY="YOUR_GEMINI_API_KEY"
```


## Run the Application

From the project directory, run:

```bash
streamlit run app.py
```

Streamlit will provide a local URL, normally:

```text
http://localhost:8501
```

Open that URL in your browser.

## How It Works

1. The user enters a message in the Streamlit chat interface.
2. The application loads the existing memories from `friend_memory.db`.
3. Recent conversation history and saved memories are sent to Gemini.
4. Gemini returns a structured response containing:
   - Detected user emotion
   - Friendly reply
   - Memory action
   - Memory ID when an existing memory should be updated or deleted
   - Memory fact when a memory should be added or updated
5. The application executes the requested memory operation in SQLite.
6. The AI response is displayed in the chat.
7. Updated memories appear in the sidebar.

## Memory Actions

The AI can perform four memory actions:

| Action | Purpose |
|---|---|
| `ADD` | Saves a new durable personal fact |
| `UPDATE` | Changes an existing saved fact |
| `DELETE` | Removes a saved fact |
| `IGNORE` | Does nothing when no memory operation is needed |

The application is designed to store durable information rather than temporary states.

## Database

The SQLite database is created automatically as:

```text
friend_memory.db
```

The `memories` table contains:

- `id` — unique memory ID
- `timestamp` — time the memory was created
- `fact` — saved personal fact

The database does not need to be created manually.


## License

This project is for educational and development purposes. Add a license appropriate for your project before distributing it publicly.
