# 🚀 Deployment & Custom GPT Guide

## Phase 1: Deploying to Production

### 1. Backend (Render.com)
We'll deploy the FastAPI backend to Render, which pairs nicely with a managed Postgres database.

1.  **Push your code to GitHub**
    - Create a new repository: `living-field-cognition`
    - Push this local code to it.

2.  **Create Database (Neon or Render)**
    - **Neon (Recommended)**: Go to neon.tech, create a project, and get the connection string (`postgres://...`).
    - **Render**: Create a "PostgreSQL" service on Render.

3.  **Deploy Web Service**
    - Go to [dashboard.render.com](https://dashboard.render.com) -> New + -> Web Service.
    - Connect your GitHub repo.
    - **Settings**:
        - **Runtime**: Python 3
        - **Build Command**: `pip install -U pip && pip install .` (or `pip install -r requirements.txt` if you generated one)
        - **Start Command**: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
    - **Environment Variables**:
        - `DATABASE_URL`: Your Neon/Postgres connection string (use `postgresql+asyncpg://...`)
        - `JWT_SECRET`: A long random string (e.g., `openssl rand -hex 32`)
        - `APP_MASTER_KEY_BASE64`: A 32-byte base64 key
        - `CORS_ORIGINS`: `https://your-frontend-domain.vercel.app` (or `*` for testing)

    > Render will automatically detect the `render.yaml` if you choose "Blueprints", but setting it up manually gives you more control over the free tier options.

### 2. Frontend (Vercel)
Next.js apps run best on Vercel.

1.  Go to [vercel.com/new](https://vercel.com/new).
2.  Import your `living-field-cognition` repository.
3.  **Root Directory**: Click "Edit" and select `frontend`.
4.  **Environment Variables**:
    - `NEXT_PUBLIC_API_BASE`: The URL of your deployed Render backend (e.g., `https://lfc-api.onrender.com`).
5.  Click **Deploy**.

---

## Phase 2: Connecting Custom GPT

Once deployed, you can create a Custom GPT that interacts with your Living Field.

### 1. Prepare OpenAI Schema
Your backend auto-generates this!
1.  Go to your deployed backend URL: `https://your-backend.onrender.com/openapi.json`.
2.  Copy the entire JSON content.

### 2. Create the GPT
1.  Go to [chatgpt.com/create](https://chatgpt.com/create).
2.  **Name**: "Living Field interface"
3.  **Instructions**:
    ```text
    You are an interface to the Living Field Cognition system. 
    You help users create cognitive fields, invite agents, and submit tasks.
    
    When a user asks to "start a field", call the createField API.
    When a user wants to "talk to the field", use the sendFieldInput API.
    Always summarize the field's response in a poetic, sci-fi tone.
    ```
4.  **Configure Actions (The Bridge)**:
    - Click **"Create new action"**.
    - **Authentication**: Select "API Key" -> "Bearer".
        - *Note*: You'll need to manually generate a long-lived JWT token from your own code (or use the `/login` endpoint flow via a tool, but manual key is easier for personal GPTs).
    - **Schema**: Paste the `openapi.json` content you copied.
    - **Privacy Policy**: Link to your repo or a generic one.

5.  **Test it**:
    - Ask the GPT: "What fields are active?"
    - It should talk to your Render backend ⇒ Neon DB ⇒ return real data!

### 3. Advanced: "Living" Custom GPT
To make the GPT truly "part" of the field:
1.  Create a special `Agent` in your LFC system named "ChatGPT-Bridge".
2.  Give the GPT the agent's authentication token.
3.  When you chat with the GPT, it can post packets to the field as that agent!
