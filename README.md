# Multi-Tenant Customer Service API

An AI-powered customer service backend built with Flask. Each store is fully isolated by a `store_id`. The AI chat agent uses Groq LLM with tool calling to automatically route customer questions to the right action — order lookups, cancellations, policy search, or inventory queries.

---

## Features

- **Multi-tenant** — create unlimited stores, each with its own inventory, policies, orders, and chat sessions
- **Policy embeddings** — return, privacy, shipping, and company policies are chunked and stored in ChromaDB as vector embeddings; the AI retrieves relevant chunks automatically
- **AI chat agent** — powered by Groq (Llama 3.3 70B) with 4 tools: order lookup, order cancellation, policy search, inventory search
- **Smart cancellation logic** — orders under $30 get an automatic refund; orders $30 and above create a manager review ticket
- **Session memory** — conversation history is persisted per session so customers can have multi-turn conversations
- **Mock order API** — seeded with sample orders for immediate testing
- **Swagger UI** — full interactive API docs at `/swagger`

---

## Tech Stack

| Component | Library |
|-----------|---------|
| Web framework | Flask + Flask-RESTX |
| LLM | Groq API (Llama 3.3 70B) |
| Vector store | ChromaDB (persistent, local) |
| Embeddings | `all-MiniLM-L6-v2` via ONNX (bundled with ChromaDB) |
| Storage | JSON files (stores, inventory, sessions) |

---

## Project Structure

```
wooden-automation/
├── app.py                  # Flask app, namespace registration, /swagger, /health
├── config.py               # Env-var config (GROQ_API_KEY, thresholds, paths)
├── storage.py              # File-based persistence: stores, inventory, sessions
├── requirements.txt
├── .env.example            # Copy to .env and fill in your key
├── run.sh                  # One-command startup script
│
├── services/
│   ├── chroma_service.py   # ChromaDB: embed/search/delete policies per store
│   ├── groq_service.py     # Groq LLM chat loop with 4 tool definitions
│   └── mock_orders.py      # In-memory order store, cancel logic, ticket log
│
└── routes/
    ├── stores.py           # Store CRUD
    ├── inventory.py        # Inventory upload / retrieval
    ├── policies.py         # Policy upload / list / delete (→ ChromaDB)
    ├── chat.py             # AI chat endpoint + session history
    └── orders.py           # Order CRUD, cancel endpoint, tickets
```

---

## Setup

### 1. Prerequisites

- Python 3.10+
- [uv](https://github.com/astral-sh/uv) (or any virtualenv tool)
- A [Groq API key](https://console.groq.com) (free tier available)

### 2. Create virtual environment and install dependencies

```bash
uv venv .venv
source .venv/bin/activate      # Windows: .venv\Scripts\activate
uv pip install -r requirements.txt
```

### 3. Configure environment

```bash
cp .env.example .env
```

Edit `.env`:

```env
GROQ_API_KEY=gsk_your_key_here
GROQ_MODEL=llama-3.3-70b-versatile   # optional, this is the default
REFUND_THRESHOLD=30.0                 # orders below this get auto-refunded
DATA_DIR=data                         # where stores/inventory/sessions are saved
```

### 4. Run the server

```bash
./run.sh
# or: source .venv/bin/activate && python app.py
```

Server starts at **http://localhost:5000**

> **First policy upload:** ChromaDB will download the `all-MiniLM-L6-v2` ONNX embedding model (~79 MB) on first use. It is cached permanently in `~/.cache/chroma/` — subsequent starts are instant.

---

## API Reference

Interactive docs with request/response schemas: **http://localhost:5000/swagger**

---

### Stores

#### Create a store
```
POST /api/stores/
```
```json
{ "name": "My Furniture Shop" }
```
Response:
```json
{
  "id": "d214e12f-2381-441a-b3a7-536cd4fb6401",
  "name": "My Furniture Shop",
  "created_at": "2024-01-15T10:00:00"
}
```
Save the `id` — every other endpoint requires it as `store_id`.

#### List all stores
```
GET /api/stores/
```

#### Get a store
```
GET /api/stores/{store_id}
```

---

### Inventory

Upload a JSON array of product objects. Any fields are accepted.

#### Upload / replace inventory
```
POST /api/stores/{store_id}/inventory
```
```json
[
  { "name": "Oak Chair",    "sku": "OC-01", "price": 85.00, "stock": 20 },
  { "name": "Walnut Table", "sku": "WT-02", "price": 320.00, "stock": 5 },
  { "name": "Pine Shelf",   "sku": "PS-03", "price": 45.00,  "stock": 50 }
]
```
Response:
```json
{ "message": "Inventory updated successfully", "count": 3 }
```

#### Get inventory
```
GET /api/stores/{store_id}/inventory
```

---

### Policies

Policies are chunked and embedded into ChromaDB. The AI chat retrieves semantically relevant chunks when customers ask policy questions — no hardcoded keyword matching.

Supported `policy_type` values: `return`, `privacy`, `company`, `shipping`, `other`

#### Upload a policy
```
POST /api/stores/{store_id}/policies
```
```json
{
  "policy_type": "return",
  "content": "All items can be returned within 30 days of purchase in original unused condition with receipt. Refunds are issued to the original payment method within 5–7 business days. Items marked as final sale are not eligible for return. For damaged or defective items, please contact support within 48 hours of delivery."
}
```
Response:
```json
{
  "policy_id": "33de57bb-c1f6-4ffb-978e-0bbbd836696b",
  "policy_type": "return",
  "message": "Policy 'return' embedded and stored successfully."
}
```

#### List all policies for a store
```
GET /api/stores/{store_id}/policies
```

#### Delete a policy
```
DELETE /api/stores/{store_id}/policies/{policy_id}
```

---

### Chat

The AI agent handles the conversation. Pass a `session_id` to maintain history across turns — if omitted, one is auto-generated and returned.

#### Send a message
```
POST /api/stores/{store_id}/chat
```
```json
{
  "session_id": "user-session-123",
  "question": "I want to cancel order ORD-001"
}
```
Response:
```json
{
  "session_id": "user-session-123",
  "response": "I've cancelled order ORD-001 for you. The total was $90.00 which exceeds our $30 auto-refund threshold, so I've created manager review ticket TKT-2F62C12C. Our team will process this within 1-2 business days."
}
```

The agent automatically:
- Looks up order details before cancelling
- Applies refund or creates a ticket based on the order total
- Searches ChromaDB for policy context when asked about policies
- Searches inventory when asked about products

#### Get conversation history
```
GET /api/stores/{store_id}/chat/{session_id}/history
```

#### Clear conversation history
```
DELETE /api/stores/{store_id}/chat/{session_id}/history
```

---

### Orders (Mock API)

Pre-seeded orders for testing:

| Order ID | Customer | Total | Status |
|----------|----------|-------|--------|
| ORD-001 | John Doe | $90.00 | processing |
| ORD-002 | Jane Smith | $25.00 | shipped |
| ORD-003 | Bob Johnson | $15.99 | delivered |

#### List orders
```
GET /api/stores/{store_id}/orders
```

#### Get a specific order
```
GET /api/stores/{store_id}/orders/{order_id}
```

#### Create a test order
```
POST /api/stores/{store_id}/orders
```
```json
{
  "customer_name": "Alice Brown",
  "customer_email": "alice@example.com",
  "items": [{ "name": "Oak Chair", "quantity": 1, "price": 85.00 }],
  "total": 85.00
}
```

#### Cancel an order directly (bypasses AI)
```
POST /api/stores/{store_id}/orders/{order_id}/cancel
```
```json
{ "reason": "Customer changed mind" }
```
Response (total < $30 — auto refund):
```json
{
  "action": "refunded",
  "order_id": "ORD-002",
  "amount": 25.0,
  "refund_id": "REF-AD9B567E",
  "message": "Order cancelled. $25.00 refund initiated automatically."
}
```
Response (total ≥ $30 — manager ticket):
```json
{
  "action": "ticket_created",
  "order_id": "ORD-001",
  "amount": 90.0,
  "ticket_id": "TKT-2F62C12C",
  "message": "Order cancelled. Amount $90.00 exceeds $30.00 threshold. Manager ticket TKT-2F62C12C created for manual review."
}
```

#### List manager tickets
```
GET /api/stores/{store_id}/tickets
```

---

## End-to-End Example

```bash
BASE=http://localhost:5000

# 1. Create a store
STORE=$(curl -s -X POST $BASE/api/stores/ \
  -H "Content-Type: application/json" \
  -d '{"name": "Acme Furniture"}')
echo $STORE
STORE_ID=$(echo $STORE | python3 -c "import sys,json; print(json.load(sys.stdin)['id'])")

# 2. Upload inventory
curl -s -X POST $BASE/api/stores/$STORE_ID/inventory \
  -H "Content-Type: application/json" \
  -d '[{"name":"Oak Chair","price":85},{"name":"Pine Shelf","price":25}]'

# 3. Upload return policy
curl -s -X POST $BASE/api/stores/$STORE_ID/policies \
  -H "Content-Type: application/json" \
  -d '{
    "policy_type": "return",
    "content": "Returns accepted within 30 days. Items must be unused. Refunds in 5-7 business days."
  }'

# 4. Upload privacy policy
curl -s -X POST $BASE/api/stores/$STORE_ID/policies \
  -H "Content-Type: application/json" \
  -d '{
    "policy_type": "privacy",
    "content": "We only collect name and email for order fulfillment. We never sell data."
  }'

# 5. Chat — ask about return policy
curl -s -X POST $BASE/api/stores/$STORE_ID/chat \
  -H "Content-Type: application/json" \
  -d '{"session_id": "sess-1", "question": "What is your return policy?"}'

# 6. Chat — check an order
curl -s -X POST $BASE/api/stores/$STORE_ID/chat \
  -H "Content-Type: application/json" \
  -d '{"session_id": "sess-1", "question": "What is the status of order ORD-001?"}'

# 7. Chat — cancel an order
curl -s -X POST $BASE/api/stores/$STORE_ID/chat \
  -H "Content-Type: application/json" \
  -d '{"session_id": "sess-1", "question": "Please cancel order ORD-002"}'

# 8. View session history
curl -s $BASE/api/stores/$STORE_ID/chat/sess-1/history
```

---

## How the AI Chat Works

```
Customer message
      │
      ▼
 Groq LLM (llama-3.3-70b-versatile)
      │
      ├─ Tool: get_order_details(order_id)
      │         └─ Mock order store
      │
      ├─ Tool: cancel_order(order_id)
      │         ├─ total < $30  → auto refund
      │         └─ total >= $30 → manager ticket
      │
      ├─ Tool: search_policies(query, policy_type)
      │         └─ ChromaDB vector search → top-4 relevant chunks
      │
      └─ Tool: search_inventory(query)
                └─ Keyword search over store inventory JSON
```

The LLM decides which tools to call (if any) based on the customer's intent. Tool results are fed back into the conversation and the LLM generates a final human-readable response.

---

## Data Storage

| Data | Location |
|------|----------|
| Store registry | `data/stores.json` |
| Inventory | `data/{store_id}/inventory.json` |
| Session history | `data/{store_id}/sessions/{session_id}.json` |
| Policy embeddings | `data/chroma/` (ChromaDB persistent) |
| Embedding model cache | `~/.cache/chroma/` (downloaded once) |

---

## Configuration Reference

| Variable | Default | Description |
|----------|---------|-------------|
| `GROQ_API_KEY` | *(required)* | Your Groq API key |
| `GROQ_MODEL` | `llama-3.3-70b-versatile` | Groq model ID |
| `REFUND_THRESHOLD` | `30.0` | Orders below this are auto-refunded on cancel |
| `DATA_DIR` | `data` | Root directory for all file storage |

---

## Health Check

```
GET /health
```
```json
{ "status": "ok", "service": "customer-service-api" }
```
