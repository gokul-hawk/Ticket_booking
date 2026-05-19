# Theater Seat Booking Agent

An intelligent, AI-driven theater seat booking system built with **Python**, **LangGraph**, **MongoDB Atlas**, and **Streamlit**. 

This application allows users to naturally converse with an AI agent to discover available movies, check showtimes, and book specific theater seats in real-time.

## Tech Stack
- **Frontend**: Streamlit (migrated from Tkinter for web deployment)
- **Agent Orchestration**: LangGraph (Flow-based State Machine)
- **LLM**: Groq (Llama-3.1-8b-instant)
- **Database**: MongoDB Atlas
- **Environment**: Python `dotenv`

---

## 🛠️ Architectural Challenges & Solutions

Building a stateful agent with free-tier LLMs presents unique challenges. Below are the major problems we faced during development and the custom architectural solutions we implemented to solve them.

### 1. The Token Limit Bottleneck (Rate Limit Exceeded)
**Problem**: Initially, the agent was built using standard LangChain tool-binding (`llm.bind_tools()`). This standard approach injects massive JSON schemas into the prompt under the hood so the LLM understands how to call the tools. This massive overhead instantly maxed out Groq's free-tier rate limits (6,000 Tokens Per Minute), crashing the application.

**Solution: Manual Flow-Based Routing**
We completely ripped out `bind_tools` and transitioned to a highly constrained, manual flow-based architecture in LangGraph. Instead of forcing the LLM to understand 4 complex tools simultaneously, we broke the flow into explicit nodes (`fetch_movies`, `check_time`, `search_seats`). 
We then used the LLM strictly as a **conditional router** with a tiny system prompt asking it to output a single word (e.g., "search_seats"). This dropped token consumption from >6,000 down to **~150-250 tokens per hop**, making it incredibly fast and efficient.

### 2. Context Amnesia & LLM Hallucinations
**Problem**: To save tokens, the agent was configured to only look at the last 4 messages to extract booking arguments. Because LangGraph generates multiple internal messages per interaction (system messages, tool outputs), the context window quickly pushed the originally requested movie name out of memory. When the agent lost the context, the eager-to-please Llama-3 model began heavily hallucinating fake "VIP and Premium" seating layouts instead of admitting it lacked data.

**Solution: Global State Memory**
We upgraded the `AgentState` from a simple message list to a formal global memory dictionary explicitly tracking `movie`, `time`, `seat`, and `user_name`. We introduced a dedicated `memory_node` that runs at the very beginning of the graph (`START`). It reads the conversation, permanently saves extracted entities into the global state, and ensures that down-stream database nodes always have the exact context they need without relying on short-term message history.

### 3. Database Initialization Loops
**Problem**: The initial database population script was accidentally wired as the `START` node in the LangGraph machine. Because LangGraph executes from `START` on every single human interaction, the application was forcefully dropping the collection and wiping all booked seats every time the user sent a chat message.

**Solution: Decoupled Initialization**
We decoupled the database initialization from the agent's logic flow. The initialization now strictly occurs once in `app.py` upon server boot. Furthermore, `db.py` was updated with a safety check to only inject the default dataset if the collection is entirely devoid of movies, safely preserving user bookings across reboots.

### 4. Deployment Hurdles
**Problem**: The application was originally built using Tkinter for a desktop interface. Deploying a Tkinter app with heavy AI dependencies requires packaging via PyInstaller, which is highly susceptible to hidden-import errors, is platform-dependent, and makes sharing the app with others difficult.

**Solution: Streamlit Migration**
We decoupled the backend (`agent.py` and `db.py`) from the frontend and completely rewrote `app.py` using Streamlit. This allowed us to ditch desktop packaging entirely and deploy the application for 100% free via the Streamlit Community Cloud, providing users with a gorgeous, ChatGPT-style web interface accessible from any device.

---

## How to Run Locally

1. **Clone the repository**
2. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```
3. **Configure Environment Variables**:
   Create a `.env` file in the root directory:
   ```env
   GROQ_API_KEY=your_groq_api_key
   MONGODB_URI=your_mongodb_atlas_connection_string
   ```
4. **Run the Application**:
   ```bash
   streamlit run app.py
   ```
