# ProposalLens — Student Project Proposal Evaluator

A Flask-based multi-agent RAG application that evaluates student project proposals against departmental guidelines, a scoring rubric, and resource limits. CrewAI coordinates three reviewer agents; LangGraph manages the shared review state and routing; a technical specialist runs in a separate process and is contacted using an A2A JSON-RPC `message/send` exchange. n8n receives submissions, records the evaluation hand-off, and sends the result only after a mentor approves it. The app includes IMAP inbox verification because a successful SMTP/n8n send node is not proof of delivery.

> The included department documents are fictional sample documents created for this assignment. Replace them with your institution's approved documents before using the system for real decisions.

## 1. Problem statement

Manual project proposal review can be inconsistent and time-consuming. ProposalLens retrieves relevant policy passages, asks specialist agents to review different dimensions, combines the findings, flags missing evidence or disagreement, and leaves the final decision to a human mentor.

## 2. Agent roles

| Agent | Responsibility | Runtime |
|---|---|---|
| Proposal Analyst | Problem clarity, objectives, scope and completeness | CrewAI in Flask process |
| Technical Reviewer | Architecture, data, tools, feasibility and testing plan | CrewAI in Flask process |
| Budget Reviewer | Itemised costs, INR 5,000 limit and approval conditions | CrewAI in Flask process |
| Independent Technical Feasibility Specialist | Separate technical review; returned to the workflow for comparison | Separate FastAPI process over A2A |

The three primary agents collaborate through a sequential CrewAI crew. The additional independent specialist is reached over HTTP using a JSON-RPC 2.0 A2A `message/send` request and returns an A2A task with a completed status and text artifact. LangGraph holds the proposal, retrieved passages, citations, specialist report, crew report, conflict list and recommendation in shared state.

## 3. Architecture

```mermaid
flowchart TD
    A[Student submits proposal in Flask UI] --> B[n8n Intake Webhook]
    B --> C[Flask evaluation endpoint]
    C --> D[LangGraph shared state]
    D --> E[RAG retrieval from sample documents]
    E --> F[A2A request to separate Technical Specialist]
    F --> G[CrewAI: Proposal Analyst]
    G --> H[CrewAI: Technical Reviewer]
    H --> I[CrewAI: Budget Reviewer]
    I --> J[Reconcile evidence and conflicts]
    J --> K[Pending mentor decision in Flask]
    K -->|Reject| L[Record rejection; no email]
    K -->|Approve| M[n8n Approval Webhook]
    M --> N[SMTP Email Send]
    N --> O[Record send-node result]
    O --> P[IMAP inbox receipt verification]
```

## 4. RAG and citations

`rag/retriever.py` indexes local Markdown, text, and PDF documents. It splits Markdown on section headings and PDF files by page, creates TF-IDF vectors, retrieves the most relevant passages, and attaches the source filename and page/section heading. The retrieved passages are included in the agent context and displayed as citations in the report. This is a lightweight local sparse-retrieval implementation; it does not claim semantic vector embeddings. To add your own documents, place `.md`, `.txt`, or `.pdf` files in `documents/` and restart Flask.

Included sample documents:
- `documents/project_rubric.md`
- `documents/department_guidelines.md`
- `documents/resource_limits.md`
- `documents/sample_proposal.md`

## 5. Requirements

- Python 3.10 or 3.11 recommended
- Flask
- CrewAI
- LangGraph
- FastAPI + Uvicorn (A2A specialist process)
- scikit-learn and pypdf (local RAG)
- n8n (local desktop, npm, or Docker)
- Groq API key **or** Ollama local model
- SMTP sender account and a separate test inbox; Gmail users should use an App Password with IMAP enabled

## 6. Setup (Windows CMD)

Open a terminal in the project folder:

```bat
py -m venv venv
venv\Scripts\activate
py -m pip install --upgrade pip
pip install -r requirements.txt
copy .env.example .env
```

Edit `.env`:

**Groq option:** set `LLM_PROVIDER=groq`, add your `GROQ_API_KEY`, and keep the configured model name (or choose a model available to your account).

**Ollama option:** install/start Ollama, pull a model such as `llama3.1:8b`, set `LLM_PROVIDER=ollama`, and configure `OLLAMA_MODEL` and `OLLAMA_BASE_URL`. CrewAI's Ollama integration must be installed by the dependency set. If your Ollama setup does not support tool/agent calls with the selected model, use Groq.

The app has an explicit offline fallback so the UI and A2A exchange can be demonstrated without credentials, but for a full live multi-agent LLM demonstration configure Groq or Ollama. The offline fallback is not a substitute for the configured live LLM review.

## 7. Run the application

Use three terminals, all opened in the project directory.

**Terminal 1 — A2A specialist (separate process):**

```bat
venv\Scripts\activate
py run_specialist.py
```

Check the Agent Card in a browser: `http://127.0.0.1:8001/.well-known/agent-card.json`

**Terminal 2 — Flask application:**

```bat
venv\Scripts\activate
py run.py
```

Open `http://127.0.0.1:5000`.

**Terminal 3 — n8n:** start your local n8n instance, for example `npx n8n` if installed through npm, then open `http://localhost:5678`.

## 8. Configure n8n

1. In n8n, choose **Import from File** and import `n8n/proposal_evaluator_workflow.json`.
2. In **Run LangGraph Evaluation**, set the URL to `http://127.0.0.1:5000/api/evaluate-from-n8n` when n8n runs directly on the same Windows host. If n8n runs in Docker, use `http://host.docker.internal:5000/api/evaluate-from-n8n`.
3. In **Record Send Node Result**, make the same host URL adjustment for `/api/n8n-email-result`.
4. Open **Send Approved Evaluation Email**, create/select SMTP credentials, and set the sender address. The recipient is read from the approval payload's `test_inbox` field.
5. Activate the workflow. Copy the **Production URL** for `proposal-intake` into `N8N_INTAKE_WEBHOOK` in `.env`, and the Production URL for `proposal-approved` into `N8N_APPROVAL_WEBHOOK`.
6. Set `TEST_INBOX` in `.env` to the inbox that should receive the approved report. Restart Flask after editing `.env`.
7. Submit through the Flask UI. The configured intake webhook triggers n8n, which calls Flask/LangGraph and returns a review ID. The mentor decision then triggers the approval webhook.

For local n8n testing, you can temporarily use each webhook's **Test URL** and click **Listen for test event**. For regular use, activate the workflow and use its Production URL.

## 9. Email receipt verification

The workflow's SMTP node sends the approved evaluation. A following node records only that the send node reported success. It deliberately does **not** label that as verified delivery.

To verify actual receipt:
1. Configure `SMTP_USERNAME`, `SMTP_PASSWORD`, `IMAP_HOST`, `IMAP_PORT`, and `TEST_INBOX` in `.env`. For Gmail, enable IMAP and use an App Password if 2-Step Verification is enabled.
2. Approve a review and wait for the n8n execution to complete.
3. Open the review page and use **Verify email receipt**, or visit `/verify-email/<review_id>`.
4. The app searches the last 50 inbox messages for the test inbox recipient and the unique review ID in the subject. A `verified: true` response means a matching email was found in the actual inbox. If false, check spam/promotions and retry after delivery.

Use a test inbox you control. Never commit SMTP credentials or API keys.

## 10. Human-in-the-loop and conflict handling

- Every evaluation is saved as `PENDING` and shown in the review page.
- The mentor can approve or reject and optionally add a note.
- Reject records the decision and does not trigger an email.
- Approve triggers the n8n approval webhook and email workflow.
- Missing citations, missing required proposal sections, an unavailable specialist, or possible agent disagreement are surfaced as escalation flags. The application does not automatically approve a proposal.
- A numerical score or agent recommendation cannot override a policy constraint.

## 11. API and process endpoints

| Endpoint | Purpose |
|---|---|
| `GET /` | Proposal submission dashboard |
| `POST /submit` | Submit proposal (uses n8n intake webhook when configured) |
| `POST /api/evaluate-from-n8n` | n8n calls the LangGraph evaluation workflow |
| `GET /review/<id>` | View agent findings, citations and mentor controls |
| `POST /review/<id>/decision` | Record approve/reject decision |
| `POST /api/n8n-email-result` | Record n8n send-node status (not receipt verification) |
| `GET /verify-email/<id>` | Verify matching email through IMAP |
| `GET http://127.0.0.1:8001/.well-known/agent-card.json` | A2A Agent Card |
| `POST http://127.0.0.1:8001/` | A2A JSON-RPC `message/send` endpoint |

## 12. Evidence to capture for submission

Capture your own screenshots after running with your own credentials and n8n instance. Do not submit fabricated screenshots.

1. **RAG citations:** review page showing source filenames and section names/page numbers.
2. **A2A exchange:** A2A specialist terminal log or an HTTP client request/response showing JSON-RPC `message/send` and the completed task artifact. The Agent Card URL should also load.
3. **Conflict handling:** submit a proposal with a missing evaluation plan or a cost above INR 5,000; capture the escalation list and mentor decision page.
4. **Human approval/rejection:** capture one approved review and one rejected review if possible. Rejection must not send an email.
5. **Received email:** capture the message in the actual test inbox and the `/verify-email/<review_id>` result returning `verified: true`.
6. **n8n execution:** capture intake and approval workflow executions, including the email node.

Create a folder `evidence/` and place your genuine screenshots there before pushing to GitHub. The folder is included with a placeholder README.

## 13. GitHub upload

```bat
git init
git add .
git status
git commit -m "Build ProposalLens multi-agent RAG evaluator"
git branch -M main
git remote add origin https://github.com/YOUR_USERNAME/Student_Project_Proposal_Evaluator.git
git push -u origin main
```

Before pushing, confirm `.env` is not listed by `git status`. Commit `.env.example`, not `.env`.

## 14. Limitations and responsible use

This is an academic decision-support prototype, not an autonomous approval authority. The sample policy documents are fictional. The TF-IDF retriever is lexical and may miss semantically related passages. Agent output can be wrong or incomplete. A faculty mentor must inspect citations and make the final decision. Do not upload confidential student information or real personal records into a public LLM API.
