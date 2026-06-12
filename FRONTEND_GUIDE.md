# ⚖️ LegalAI India — Frontend Integration Guide

> Everything your frontend teammate needs to build the React (or any JS framework) UI for this API.
> No guessing, no digging through backend code — it's all here.

---

## Table of Contents

1. [Backend Overview](#backend-overview)
2. [Base URL & CORS](#base-url--cors)
3. [API Reference](#api-reference)
   - [POST /chat](#1-post-chat--send-a-message)
   - [GET /chat/{session_id}](#2-get-chatsession_id--load-history)
   - [DELETE /chat/{session_id}](#3-delete-chatsession_id--clear-session)
   - [GET /health](#4-get-health--status-check)
4. [TypeScript Types](#typescript-types)
5. [API Client (copy-paste ready)](#api-client-copy-paste-ready)
6. [Session Management](#session-management)
7. [Error Handling Reference](#error-handling-reference)
8. [Suggested UI Components](#suggested-ui-components)
9. [Important UX Rules](#important-ux-rules)
10. [Recommended Tech Stack](#recommended-tech-stack)
11. [Environment Variable Setup](#environment-variable-setup)

---

## Backend Overview

The backend is a **FastAPI** app running at `http://localhost:8000` (dev).

It uses a **RAG pipeline** — when the user sends a question:
1. The question is embedded (converted to a vector)
2. ChromaDB retrieves the most relevant Indian law sections
3. Those sections + the question go to an LLM (OpenRouter API)
4. The LLM generates an answer **only from the retrieved law sections**
5. The exchange is saved to PostgreSQL under a `session_id`

The frontend's job: **maintain a session, send messages, display answers + sources + disclaimer.**

---

## Base URL & CORS

| Environment | Base URL |
|---|---|
| Development | `http://localhost:8000` |
| Production | Set by your team (update `ENVIRONMENT=production` in backend `.env`) |

**CORS is already configured.** In development (`ENVIRONMENT=development`), all origins are allowed (`*`). In production, the backend must be updated with your frontend's actual domain.

---

## API Reference

### 1. `POST /chat` — Send a Message

The main endpoint. Sends the user's message, gets back an answer.

**Request**

```http
POST http://localhost:8000/chat
Content-Type: application/json
```

```json
{
  "message": "What does IPC Section 302 say?",
  "session_id": "01J3K8M2X5BPQR7Y9NWCT6VEF0"
}
```

| Field | Type | Required | Notes |
|---|---|---|---|
| `message` | `string` | ✅ Yes | Min 3 chars, max 1000 chars |
| `session_id` | `string` | ❌ No | If omitted, backend creates a new session. **Save the returned `session_id` and send it on every follow-up message** to maintain conversation history. |

**Success Response — `200 OK`**

```json
{
  "session_id": "01J3K8M2X5BPQR7Y9NWCT6VEF0",
  "answer": "Based on IPC Section 302:\nWhoever commits murder shall be punished with death, or imprisonment for life, and shall also be liable to fine...",
  "sources": [
    {
      "act": "IPC",
      "section": "302",
      "title": "Punishment for murder",
      "relevance": 0.9412
    },
    {
      "act": "IPC",
      "section": "300",
      "title": "Murder",
      "relevance": 0.8873
    }
  ],
  "disclaimer": "⚠️ This is AI-generated legal information based on retrieved statutes. Laws vary by jurisdiction and change over time. Always verify with indiacode.nic.in or consult a licensed advocate before legal action."
}
```

| Field | Type | Notes |
|---|---|---|
| `session_id` | `string` | The session ID — **save this** for subsequent requests |
| `answer` | `string` | The LLM's plain-language answer |
| `sources` | `Source[]` | Law sections that were retrieved and used to generate the answer |
| `sources[].act` | `string` | e.g. `"IPC"`, `"CRPC"`, `"CONSTITUTION"` |
| `sources[].section` | `string` | e.g. `"302"`, `"498A"` |
| `sources[].title` | `string` | Human-readable section title |
| `sources[].relevance` | `number` | Float `0.0–1.0`. Higher = more relevant. Good threshold to show: `≥ 0.7` |
| `disclaimer` | `string` | **Must be displayed on every response.** This is a legal requirement of the tool. |

---

### 2. `GET /chat/{session_id}` — Load History

Fetch the full conversation history for an existing session.

**Request**

```http
GET http://localhost:8000/chat/01J3K8M2X5BPQR7Y9NWCT6VEF0
```

**Success Response — `200 OK`**

```json
{
  "session_id": "01J3K8M2X5BPQR7Y9NWCT6VEF0",
  "messages": [
    { "role": "user",      "content": "What does IPC Section 302 say?" },
    { "role": "assistant", "content": "Based on IPC Section 302: Whoever commits murder..." }
  ]
}
```

> **Note:** The history endpoint returns raw `role`/`content` pairs. Sources and disclaimer are only returned by `POST /chat`.

**Error — `404 Not Found`** (session doesn't exist)

```json
{ "detail": "Session not found" }
```

---

### 3. `DELETE /chat/{session_id}` — Clear Session

Wipe all messages for a session. Useful for a "Start New Chat" button.

**Request**

```http
DELETE http://localhost:8000/chat/01J3K8M2X5BPQR7Y9NWCT6VEF0
```

**Success Response — `200 OK`**

```json
{ "detail": "Session cleared" }
```

> **Tip:** After calling DELETE, also clear the `session_id` from `localStorage` so the next message starts a fresh session.

---

### 4. `GET /health` — Status Check

Use this to check if the backend is up before showing the UI.

**Request**

```http
GET http://localhost:8000/health
```

**Success Response — `200 OK`**

```json
{
  "status": "ok",
  "environment": "development",
  "model": "mistralai/mistral-7b-instruct"
}
```

---

## TypeScript Types

Copy these into your project (e.g. `src/types/api.ts`):

```typescript
// ── Request types ──────────────────────────────────────────────

export interface ChatRequest {
  message: string;
  session_id?: string | null;
}

// ── Response types ─────────────────────────────────────────────

export interface Source {
  act: string;
  section: string;
  title: string;
  relevance: number;  // 0.0 – 1.0
}

export interface ChatResponse {
  session_id: string;
  answer: string;
  sources: Source[];
  disclaimer: string;
}

export interface HistoryMessage {
  role: "user" | "assistant";
  content: string;
}

export interface SessionHistory {
  session_id: string;
  messages: HistoryMessage[];
}

export interface HealthResponse {
  status: string;
  environment: string;
  model: string;
}

// ── API error shape ────────────────────────────────────────────

export interface ApiError {
  detail: string;
}
```

---

## API Client (copy-paste ready)

Create `src/lib/api.ts`:

```typescript
import type {
  ChatRequest,
  ChatResponse,
  SessionHistory,
  HealthResponse,
} from "../types/api";

const BASE_URL = import.meta.env.VITE_API_URL ?? "http://localhost:8000";

// ── Helper ─────────────────────────────────────────────────────

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${BASE_URL}${path}`, {
    headers: { "Content-Type": "application/json" },
    ...init,
  });

  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: "Unknown error" }));
    throw new Error(err.detail ?? `HTTP ${res.status}`);
  }

  return res.json() as Promise<T>;
}

// ── API methods ────────────────────────────────────────────────

/**
 * Send a chat message. Omit session_id to start a new conversation.
 */
export async function sendMessage(payload: ChatRequest): Promise<ChatResponse> {
  return request<ChatResponse>("/chat", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

/**
 * Load full conversation history for a session.
 */
export async function getHistory(sessionId: string): Promise<SessionHistory> {
  return request<SessionHistory>(`/chat/${sessionId}`);
}

/**
 * Clear all messages in a session.
 */
export async function clearSession(sessionId: string): Promise<void> {
  await request(`/chat/${sessionId}`, { method: "DELETE" });
}

/**
 * Health check — call this on app mount to verify backend is reachable.
 */
export async function healthCheck(): Promise<HealthResponse> {
  return request<HealthResponse>("/health");
}
```

---

## Session Management

The backend is **stateless per request** — it doesn't track who you are. You must pass `session_id` on every follow-up message.

### Recommended flow

```
1. App starts
   └── Load session_id from localStorage (if exists)

2. User sends first message
   └── POST /chat  { message: "...", session_id: null }
       └── Backend creates a new ULID session_id
       └── SAVE session_id to localStorage

3. User sends follow-up message
   └── POST /chat  { message: "...", session_id: "01J3K..." }
       └── Backend fetches last 3 turns of history automatically

4. User clicks "New Chat"
   └── DELETE /chat/{session_id}   (optional — clears DB history)
   └── Remove session_id from localStorage
   └── Clear UI messages
```

### localStorage helper

```typescript
const SESSION_KEY = "legalai_session_id";

export const SessionStore = {
  get: (): string | null => localStorage.getItem(SESSION_KEY),
  set: (id: string): void => localStorage.setItem(SESSION_KEY, id),
  clear: (): void => localStorage.removeItem(SESSION_KEY),
};
```

---

## Error Handling Reference

All API errors follow FastAPI's standard shape:

```json
{ "detail": "Human-readable error message here" }
```

| HTTP Status | When it happens | What to show user |
|---|---|---|
| `400` | Message blocked by guardrails (e.g. asked how to bribe a judge) | Show `error.detail` directly — it's user-friendly |
| `404` | `GET /chat/{id}` — session not found | Start a new session silently |
| `422` | Validation error — message too short (<3 chars) or too long (>1000 chars) | "Please enter a question (3–1000 characters)" |
| `503` | Ollama not running / OpenRouter timed out | "The AI service is temporarily unavailable. Please try again in a moment." |
| Network error | Backend is down | "Cannot connect to the server. Is the backend running?" |

### React error handling example

```typescript
async function handleSend(text: string) {
  setLoading(true);
  setError(null);
  try {
    const res = await sendMessage({
      message: text,
      session_id: SessionStore.get(),
    });
    SessionStore.set(res.session_id);   // save/update session
    setMessages(prev => [
      ...prev,
      { role: "user",      content: text },
      { role: "assistant", content: res.answer, sources: res.sources },
    ]);
  } catch (err: unknown) {
    const msg = err instanceof Error ? err.message : "Something went wrong";
    setError(msg);
  } finally {
    setLoading(false);
  }
}
```

---

## Suggested UI Components

This is the suggested component tree. Implement however fits your architecture.

```
<App>
 ├── <HealthBanner />          show warning if /health fails
 │
 ├── <ChatWindow>
 │    ├── <MessageList>
 │    │    ├── <UserBubble message={...} />
 │    │    └── <AssistantBubble>
 │    │         ├── answer text  (render markdown — answers use bold, lists)
 │    │         ├── <SourcesList sources={[...]} />   ← collapsible
 │    │         └── <Disclaimer text={disclaimer} />  ← always visible
 │    │
 │    └── <ChatInput>
 │         ├── <textarea />        (multiline, Enter to send)
 │         ├── <SendButton />      (disabled while loading)
 │         └── <LoadingSpinner />  (shows while awaiting response)
 │
 └── <NewChatButton />            calls DELETE + clears localStorage
```

### Disclaimer component — critical

```tsx
// This must appear below EVERY assistant response — it is legally required.
function Disclaimer({ text }: { text: string }) {
  return (
    <div className="disclaimer">
      {text}
    </div>
  );
}
```

### Sources list component

```tsx
function SourcesList({ sources }: { sources: Source[] }) {
  // Filter to relevance >= 0.6 to avoid noise
  const relevant = sources.filter(s => s.relevance >= 0.6);
  if (!relevant.length) return null;

  return (
    <details>
      <summary>Sources ({relevant.length} law sections cited)</summary>
      <ul>
        {relevant.map((s, i) => (
          <li key={i}>
            <strong>{s.act} — Section {s.section}</strong>: {s.title}
            <span> ({(s.relevance * 100).toFixed(0)}% match)</span>
          </li>
        ))}
      </ul>
    </details>
  );
}
```

---

## Important UX Rules

These are **not suggestions** — they are requirements of the product.

| Rule | Why |
|---|---|
| **Always show the `disclaimer` field** below every assistant reply | Legal tool — mandated by design |
| **Disable the send button while loading** | Each request can take 5–15 seconds (LLM call) |
| **Show sources** (even collapsed by default) | Users should know what law sections the answer is based on |
| **Do NOT let the user send empty messages** | Backend rejects < 3 chars with a 422 error anyway |
| **Persist `session_id` in localStorage** | Without it, every message starts a new session with no history |
| **Handle 400 gracefully** | Blocked queries return a polite rejection message in `detail` — display it as an assistant message, not a crash |

---

## Recommended Tech Stack

Pick whichever you prefer — the API is plain JSON, framework-agnostic.

| Layer | Recommended option | Why |
|---|---|---|
| Framework | **React + Vite** | Fast setup, HMR, easy `.env` support |
| Styling | **Tailwind CSS** | Utility-first, quick to prototype |
| State | **Zustand** or `useState` | No need for Redux for a chat app |
| Markdown rendering | **react-markdown** | The LLM answers use markdown formatting |
| Icons | **Lucide React** | Clean, tree-shakeable |
| HTTP | Native `fetch` (see api client above) | No extra dependency needed |

### Scaffold with Vite

```bash
npm create vite@latest legalai-frontend -- --template react-ts
cd legalai-frontend
npm install
npm install react-markdown lucide-react
```

---

## Environment Variable Setup

Create `.env.local` in your React project root:

```env
# Point this at the running FastAPI backend
VITE_API_URL=http://localhost:8000
```

The `api.ts` client above already reads `import.meta.env.VITE_API_URL`.  
For production, set `VITE_API_URL` to your deployed backend URL during the build.

---

## Quick Test (no frontend needed yet)

You can verify the backend is working right now with curl or the Swagger UI:

```bash
# Health check
curl http://localhost:8000/health

# Send a chat message (starts a new session)
curl -X POST http://localhost:8000/chat \
  -H "Content-Type: application/json" \
  -d '{"message": "What is IPC Section 302?"}'

# Interactive Swagger docs — test all endpoints in the browser
open http://localhost:8000/docs
```

---

## Full Example: React Chat Hook

`src/hooks/useChat.ts` — drop this in and wire it to your UI:

```typescript
import { useState, useCallback } from "react";
import { sendMessage, clearSession } from "../lib/api";
import { SessionStore } from "../lib/session";
import type { Source } from "../types/api";

interface Message {
  role: "user" | "assistant";
  content: string;
  sources?: Source[];
  disclaimer?: string;
}

export function useChat() {
  const [messages, setMessages] = useState<Message[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const send = useCallback(async (text: string) => {
    if (!text.trim() || loading) return;
    setError(null);
    setLoading(true);

    // Optimistically add the user message
    setMessages(prev => [...prev, { role: "user", content: text }]);

    try {
      const res = await sendMessage({
        message: text,
        session_id: SessionStore.get(),
      });

      SessionStore.set(res.session_id);

      setMessages(prev => [
        ...prev,
        {
          role: "assistant",
          content: res.answer,
          sources: res.sources,
          disclaimer: res.disclaimer,
        },
      ]);
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : "Something went wrong.";
      setError(msg);
      // Remove the optimistically added user message on failure
      setMessages(prev => prev.slice(0, -1));
    } finally {
      setLoading(false);
    }
  }, [loading]);

  const reset = useCallback(async () => {
    const sid = SessionStore.get();
    if (sid) {
      await clearSession(sid).catch(() => {});
    }
    SessionStore.clear();
    setMessages([]);
    setError(null);
  }, []);

  return { messages, loading, error, send, reset };
}
```

---

*Backend source: `routers/chat.py`, `models/schemas.py`, `main.py`*  
*For questions about the backend, ask the backend dev or check `http://localhost:8000/docs`.*
