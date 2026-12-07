StayWize AI — Product & Technical Specification

AI-Powered Multi-Tenant PG & Hostel Management Platform Version 1.0 · Status: Draft for implementation

1. Overview
1.1 Purpose

StayWize AI digitizes day-to-day operations of Paying Guest (PG) accommodations and hostels for four user types: Tenants, Managers, Owners and Admins. It combines a conventional management suite (rooms, rent, electricity, complaints, food) with Generative AI, Machine Learning, analytics and an interactive 3D building view.

1.2 Problem Statement

PG operators typically run on WhatsApp, paper registers and spreadsheets. This causes missed rent, disputed electricity splits, unresolved complaints, empty beds, food waste and no visibility into business performance.

1.3 Goals
G1: Replace manual PG operations with one role-based web platform.
G2: Cut rent collection effort via UPI payments, auto-verification and reminders.
G3: Give owners data-driven insight (revenue, occupancy, forecasts, anomalies).
G4: Provide an AI assistant for tenants (RAG) and owners (agentic reports).
G5: Be a production-grade, multi-tenant SaaS portfolio project (clean architecture, tests, CI/CD, cloud deploy).
1.4 Non-Goals (v1)
Native mobile apps (responsive web / PWA only).
Accounting-software integration (Tally, Zoho).
Smart-lock / IoT meter hardware integration (meter readings are manual or OCR-assisted).
Fully automated ML decisions; AI outputs are advisory and human-reviewable.
1.5 Assumptions & Constraints
Real payments require Razorpay (or equivalent) credentials; development uses test mode.
ML forecasts need historical data; the system ships with synthetic seed data and shows confidence/“insufficient data” states.
Currency is INR; primary market is India (GST/rent formats, UPI).
2. Branding
Item	Value
Product name	StayWize AI
Tagline	Intelligent PG & Hostel Management
Alternates considered	PG360 AI, SmartStay AI, NestFlow, RentSync AI, StayOS
3. Users & Roles
Role	Scope	Primary goals
Tenant	Own record only	Pay rent, view menu, raise complaints, chat with AI, view bills
Manager	Assigned PG(s)	Allocate rooms, onboard/offboard tenants, resolve complaints, enter meter readings, manage menu
Owner	Owned PG(s)	Revenue, expenses, occupancy, outstanding dues, AI insights
Admin	Platform-wide	Manage organizations/PGs, users, permissions, system monitoring, audit logs
3.1 RBAC Matrix

Legend: Create · Read · Update · Delete · own = own records only · — = no access

Resource	Tenant	Manager	Owner	Admin
PG / Organization	—	R (assigned)	R/U (owned)	CRUD
Floors / Rooms / Beds	R (own room)	CRUD	R	CRUD
Tenant profiles & documents	R/U own	CRUD	R	R
Rent invoices	R own	R/U	R	R
Payments	C/R own	R/verify	R	R
Electricity readings & bills	R own	CRUD	R	R
Complaints	C/R own	R/U/assign	R	R
Food menu & feedback	R / C feedback	CRUD menu, R feedback	R	R
Announcements	R	C/U/D	C/U/D	CRUD
Expenses	—	C/R	CRUD	R
Analytics & AI insights	—	limited ops views	Full	Platform-wide
Users & roles	—	C/R tenants only	R/C managers	CRUD
Audit logs	—	—	R (own PGs)	R (all)
4. Functional Requirements

Priority: P0 = MVP, P1 = important, P2 = stretch.

4.1 Authentication & Authorization (FR-AUTH)
ID	Requirement	Pri
FR-AUTH-1	Email/phone + password login with JWT access (short-lived) and refresh tokens	P0
FR-AUTH-2	OAuth 2.0 social login (Google)	P1
FR-AUTH-3	Role-based route and API guards; role-specific dashboard after login	P0
FR-AUTH-4	Password reset via email/OTP; rate-limited login attempts	P0
FR-AUTH-5	Tenant-scoped data isolation (every query filtered by organization_id)	P0
FR-AUTH-6	Session/device listing and revoke	P2
4.2 Room Management (FR-ROOM)
ID	Requirement	Pri
FR-ROOM-1	Define PG → floors → rooms → beds with attributes (AC/non-AC, sharing type, attached bath, rent, amenities)	P0
FR-ROOM-2	Bed status: available, occupied, reserved, maintenance	P0
FR-ROOM-3	Allocate / transfer / vacate a tenant to a bed with history	P0
FR-ROOM-4	Occupancy tracking (current %, trend)	P0
FR-ROOM-5	Reservation with hold expiry	P1
FR-ROOM-6	Prevent double allocation (DB constraint + transactional check)	P0
4.3 Tenant Management (FR-TEN)
ID	Requirement	Pri
FR-TEN-1	Registration with profile, emergency contact, ID details	P0
FR-TEN-2	Document upload (ID proof, photo, agreement) to object storage with signed URLs	P0
FR-TEN-3	Check-in workflow (agreement, deposit, bed assignment)	P0
FR-TEN-4	Check-out workflow (dues settlement, deposit refund, final bill)	P0
FR-TEN-5	Tenant status: prospect, active, notice, exited	P1
4.4 Rent Management (FR-RENT)
ID	Requirement	Pri
FR-RENT-1	Auto-generate monthly invoices (rent + electricity share + other charges)	P0
FR-RENT-2	UPI QR payment (Razorpay) with webhook-based confirmation	P0
FR-RENT-3	Manual payment entry (cash/UPI screenshot) with manager verification	P0
FR-RENT-4	Digital receipt (PDF) generated and emailed	P0
FR-RENT-5	Late fee rules, grace period, partial payments	P1
FR-RENT-6	Outstanding dues dashboard and ageing buckets	P0
FR-RENT-7	Idempotent webhook handling and signature verification	P0
4.5 Electricity Management (FR-ELEC)
ID	Requirement	Pri
FR-ELEC-1	Record meter readings per room/floor/building with date	P0
FR-ELEC-2	Compute units consumed and amount using configured tariff	P0
FR-ELEC-3	Automatic bill splitting among occupants (equal or pro-rata by days stayed)	P0
FR-ELEC-4	Attach split to next rent invoice	P0
FR-ELEC-5	Smart Bill Scanner: OCR/Vision extraction from electricity bill image with human confirm	P1
4.6 Complaint Management (FR-CMP)
ID	Requirement	Pri
FR-CMP-1	Tenant raises complaint (title, description, photos, category)	P0
FR-CMP-2	Manager assignment, status workflow: open → assigned → in_progress → resolved → closed	P0
FR-CMP-3	Status-change notifications and comment thread	P0
FR-CMP-4	AI classifier auto-suggests category and priority (editable)	P1
FR-CMP-5	SLA timers and overdue highlighting	P2
4.7 Food Management (FR-FOOD)
ID	Requirement	Pri
FR-FOOD-1	Weekly/daily menu per meal (breakfast, lunch, snacks, dinner)	P0
FR-FOOD-2	Tenant meal preference (veg/non-veg/skip meal for date)	P1
FR-FOOD-3	Meal feedback (rating + comment)	P1
FR-FOOD-4	Food demand prediction for next-day counts	P2
4.8 Notifications & Announcements (FR-NOTIF)
ID	Requirement	Pri
FR-NOTIF-1	In-app real-time notifications via WebSockets	P0
FR-NOTIF-2	Email (and optional SMS/WhatsApp) for rent reminders, receipts, complaint updates	P1
FR-NOTIF-3	Announcements targeted to PG, floor or individual	P0
FR-NOTIF-4	Scheduled reminders (T-5, T-1, due date, overdue) via background workers	P0
FR-NOTIF-5	User notification preferences	P2
4.9 Analytics & Reporting (FR-ANA)
ID	Requirement	Pri
FR-ANA-1	Owner dashboard: revenue, expenses, net, occupancy, outstanding	P0
FR-ANA-2	Expense tracking by category (maintenance, food, salaries, utilities)	P0
FR-ANA-3	Time-range filters, per-PG comparison	P1
FR-ANA-4	Export CSV/PDF reports	P1
FR-ANA-5	Admin system monitoring (active users, API health, job queues)	P1
4.10 Security & Audit (FR-SEC)
ID	Requirement	Pri
FR-SEC-1	Append-only audit log: actor, action, entity, before/after, IP, timestamp	P0
FR-SEC-2	Input validation (Pydantic), output encoding, CSRF/XSS protections	P0
FR-SEC-3	Rate limiting (Redis) on auth, payments, AI endpoints	P0
FR-SEC-4	Encryption in transit (TLS) and at rest for sensitive fields/documents	P0
5. AI & ML Features

All AI features are advisory, logged, and degrade gracefully when the model or data is unavailable.

ID	Feature	Users	Technique	Input → Output	Pri
AI-1	Generative AI Chatbot	Tenant, Owner	LLM + RAG (LangChain, pgvector)	Question → grounded answer on rent, rules, food, facilities with source citations	P0
AI-2	Complaint Classifier	Manager	NLP (zero-shot LLM or fine-tuned classifier)	Complaint text → category + priority + confidence	P1
AI-3	Room Recommendation	Manager, Prospect	Content-based scoring / recommender	Preferences (budget, sharing, AC, floor) → ranked beds with match score	P1
AI-4	Occupancy Prediction	Owner	ML (XGBoost / time series)	Historical occupancy, seasonality → 30/60/90-day demand	P2
AI-5	Revenue Forecasting	Owner	Time-series (Prophet / SARIMA / XGBoost)	Monthly revenue history → next-month forecast + interval	P2
AI-6	Smart Bill Scanner	Manager	Vision LLM / OCR	Bill image → structured fields (units, amount, dates)	P1
AI-7	Sentiment Analysis	Owner, Manager	NLP	Feedback text → sentiment + topics, trend	P2
AI-8	AI Business Assistant	Owner	Agentic AI (LangGraph) with SQL/analytics tools	Natural-language query → report + recommendations	P1
AI-9	Food Demand Prediction	Manager	Predictive ML	Attendance, day, menu, history → meal count estimate	P2
AI-10	Payment Anomaly Detection	Manager, Owner	Isolation Forest + rules	Payments → flags (duplicate, unusual amount/time, mismatched)	P1
5.1 RAG Pipeline (AI-1)
Ingest: PG rules, FAQs, menu, facility info, fee policy → chunk → embed → store in pgvector per organization.
Retrieve: Embed query → top-k similarity search filtered by organization_id → optional rerank.
Generate: Prompt with retrieved context + role-scoped live data (e.g., the tenant’s own dues via tool call).
Guardrails: Answer only from context/tools; cite sources; refuse out-of-scope or other tenants’ data; PII redaction in logs.
Evaluate: Golden Q&A set; track groundedness, latency, thumbs up/down.
5.2 Agentic Business Assistant (AI-8)
LangGraph agent with read-only, parameterized tools: get_revenue, get_occupancy, get_dues, get_expenses, forecast_revenue.
No free-form SQL against production; tools enforce organization_id scoping.
Output: structured summary (metrics + insight + recommended action).

Example

Owner: How is my PG performing this month?
Assistant: Revenue ₹2,45,000 · Occupancy 92% · Pending rent ₹18,000 · Available beds 8. Recommendation: Follow up on outstanding rent and promote the available rooms to improve occupancy.

(Illustrative values only.)

5.3 ML Governance
Model versioning, training date and metrics stored in ml_models table.
Minimum data thresholds (e.g., ≥ 6 months) before showing forecasts; otherwise show “insufficient data”.
Show confidence intervals; never auto-act on predictions.
6. Interactive 3D Visualization

Goal: A navigable 3D model of the building where managers explore floors, rooms and beds.

Aspect	Specification
Tech	Three.js, React Three Fiber, drei
Data	Generated procedurally from floors/rooms/beds data (no hand-modelled assets required)
Bed colours	🟢 Available · 🔴 Occupied · 🟡 Reserved · ⚪/🟠 Maintenance
Interactions	Orbit/zoom, floor selector (explode/slice), hover tooltip, click bed → side panel
Side panel	Tenant name, rent status, electricity charges, availability — filtered by role permissions
Real-time	Bed status updates via WebSocket
Performance	≥ 30 FPS on mid-range laptop; instancing for beds; lazy-load; 2D fallback grid for low-end devices
Accessibility	Keyboard-accessible 2D list/grid alternative with same data
7. System Architecture
REST + WebSocket
webhooks
Tenant / Manager / Owner /Admin
Next.js Frontend
FastAPI Backend
Auth & RBAC
PG Management Services
AI Intelligence Engine
Payment Gateway -Razorpay
PostgreSQL
RAG + LLM
ML Prediction Models
pgvector
Redis: cache, queues,pub/sub
Background Workers
Real-time & EmailNotifications
Object Storage: S3/Blob
7.1 Architectural Principles
Modular monolith (FastAPI) with clear domain modules; AI engine isolated behind an internal interface so it can be split into a service later.
Multi-tenancy: shared database, shared schema, organization_id on every tenant-owned table, enforced in a repository layer plus PostgreSQL Row-Level Security (RLS) as defence in depth.
Async by default: async SQLAlchemy, background jobs for reminders, invoice generation, ML retraining, embeddings.
Contract-first: OpenAPI spec auto-generated; typed frontend client generated from it.
7.2 Technology Stack
Layer	Choice
Frontend	React, Next.js, TypeScript, Tailwind CSS, shadcn/ui
3D	Three.js, React Three Fiber
Charts	Recharts, Plotly
Backend	Python, FastAPI, Pydantic, SQLAlchemy 2.x, Alembic
Database	PostgreSQL, pgvector
Cache / queue	Redis (+ Celery / ARQ / RQ for workers)
Real-time	WebSockets (FastAPI)
GenAI	LLM provider API, LangChain, LangGraph, RAG
ML	scikit-learn, XGBoost, Pandas, NumPy
Auth	JWT, OAuth 2.0, RBAC
Payments	UPI, Razorpay, webhooks
DevOps	Docker, Docker Compose, GitHub Actions CI/CD
Cloud	AWS (ECS/EC2, RDS, S3, ElastiCache) or Azure equivalents
Testing	Pytest, Playwright, (Vitest/Jest for frontend units)
8. Data Model (High-Level)
8.1 Core Entities
organizations ─┬─ pgs ─┬─ floors ─ rooms ─ beds
               │       ├─ announcements
               │       ├─ food_menus ─ meal_feedback
               │       └─ expenses
               └─ users (role: admin|owner|manager|tenant)

tenants (user_id, pg_id, status, documents)
allocations (tenant_id, bed_id, start_date, end_date, rent, deposit)
invoices (tenant_id, period, rent, electricity, other, late_fee, status)
payments (invoice_id, amount, method, gateway_ref, status, verified_by)
meter_readings (room_id, reading, read_at, source[manual|ocr])
electricity_bills (pg_id, period, total_units, total_amount) ─ bill_splits (tenant_id, share)
complaints (tenant_id, category, priority, status, assigned_to) ─ complaint_comments
notifications (user_id, type, payload, read_at)
audit_logs (actor_id, action, entity, entity_id, diff, ip, created_at)
documents (owner_id, type, storage_key)
ai_conversations / ai_messages / knowledge_chunks (embedding vector)
ml_models (name, version, metrics, trained_at) / predictions
8.2 Key Constraints & Indexes
Unique active allocation per bed: partial unique index on (bed_id) WHERE end_date IS NULL.
Unique (room_id, read_at) for meter readings; monotonic reading validation.
Unique gateway_ref on payments for idempotency.
Indexes on (organization_id, status), (tenant_id, period), vector index (HNSW/IVFFlat) on embeddings.
Money stored as integer paise or NUMERIC(12,2); never float.
9. API Design
Base path /api/v1, REST + JSON, OpenAPI docs at /docs.
Auth: Authorization: Bearer <JWT>; refresh via /auth/refresh.
Pagination (limit, cursor), filtering and sorting on list endpoints.
Consistent error shape: { "error": { "code", "message", "details" } }.
Idempotency-Key header on payment-creating endpoints.
9.1 Endpoint Groups (representative)
Group	Examples
Auth	POST /auth/login, POST /auth/refresh, POST /auth/logout, POST /auth/forgot-password
PGs & Rooms	GET/POST /pgs, GET /pgs/{id}/floors, GET/PATCH /beds/{id}, POST /allocations, POST /allocations/{id}/transfer
Tenants	GET/POST /tenants, POST /tenants/{id}/documents, POST /tenants/{id}/checkout
Billing	GET /invoices, POST /invoices/generate, POST /payments/qr, POST /payments/{id}/verify, POST /webhooks/razorpay
Electricity	POST /meter-readings, POST /electricity-bills, POST /electricity-bills/{id}/split, POST /electricity-bills/scan
Complaints	POST /complaints, PATCH /complaints/{id}, POST /complaints/{id}/comments
Food	GET/PUT /menus, POST /meal-feedback, POST /meal-preferences
Analytics	GET /analytics/revenue, /occupancy, /dues, /expenses
AI	POST /ai/chat (SSE streaming), POST /ai/classify-complaint, GET /ai/recommend-rooms, GET /ai/forecast/revenue, POST /ai/business-assistant
Realtime	WS /ws (notifications, bed status)
Admin	GET/POST /admin/organizations, GET /admin/audit-logs, GET /admin/health
10. Dashboards & UX
10.1 Tenant Portal

Dues & pay-now (UPI QR), payment history/receipts, electricity share, today’s menu + feedback, raise/track complaints, announcements, AI chatbot, profile & documents.

10.2 Manager Dashboard

Room/bed grid + 3D view, allocations & transfers, tenant onboarding/checkout, complaint queue with AI priority, meter readings & bill scan, menu editor, payment verification & anomaly flags.

10.3 Owner Dashboard

KPI cards (revenue, occupancy, outstanding, net), revenue/expense charts, forecasts, sentiment trends, AI business assistant, multi-PG switcher.

10.4 Admin Console

Organization/PG management, user and role administration, permissions, audit-log viewer, system health, job queue monitor.

10.5 UX Requirements
Responsive (mobile-first for tenants), dark/light theme.
Loading, empty and error states everywhere; optimistic updates where safe.
Accessibility: WCAG 2.1 AA target; keyboard navigation; non-colour status indicators.
Streaming AI responses with source citations and feedback buttons.
11. Non-Functional Requirements
Category	Target
Performance	API p95 < 300 ms (non-AI); chat first token < 2 s; dashboard load < 2.5 s
Scalability	Support 500 PGs / 50k tenants on baseline infra; stateless API for horizontal scaling
Availability	99.5% target; health checks; graceful degradation if AI/LLM is down
Security	OWASP Top 10 coverage; secrets in a manager (not in repo); least privilege
Privacy	PII minimization; data export/delete on request; consent for document storage
Reliability	Idempotent webhooks, retried jobs with dead-letter queue, DB backups + PITR
Observability	Structured logs, request IDs, metrics (Prometheus/CloudWatch), error tracking (Sentry), LLM call tracing
Maintainability	Type hints + mypy/ruff, ESLint/Prettier, ≥ 80% backend coverage on core modules
Compatibility	Latest 2 versions of Chrome, Edge, Safari, Firefox; WebGL fallback
12. Security & Compliance Details
Passwords: Argon2/bcrypt; lockout and rate limiting.
Tokens: Access ≤ 15 min; refresh rotation; revoke on logout/role change.
Payments: Verify Razorpay webhook signatures; never store card/UPI credentials; reconcile payments daily.
Files: Virus/type/size validation; private bucket; short-lived signed URLs.
AI safety: Prompt-injection defences, tool allow-lists, per-tenant retrieval filters, no secrets in prompts, output PII checks.
Audit: All privileged actions and data changes logged and immutable.
Data protection: Align with India’s DPDP Act principles (consent, purpose limitation, retention policy).
13. Testing Strategy
Level	Tools	Focus
Unit	Pytest	Billing math, bill splitting, allocation rules, RBAC policies
Integration	Pytest + test DB (Testcontainers)	API + DB, webhooks, tenant isolation
E2E	Playwright	Login per role, allocate bed, pay rent, raise complaint, chat
AI evaluation	Custom eval set	RAG groundedness, classifier accuracy/F1, forecast MAE/MAPE
Security	Bandit, dependency audit, ZAP baseline	Injection, auth bypass, IDOR
Load	Locust / k6	Dashboard, payments, chat endpoints

Critical test cases: cross-tenant data leakage (must fail), double bed allocation (must fail), duplicate webhook (single payment), role escalation (must fail).

14. DevOps & Deployment
Containers: Dockerfiles for frontend, backend, worker; Docker Compose for local dev (Postgres+pgvector, Redis).
CI (GitHub Actions): lint → type-check → unit/integration tests → build images → security scan.
CD: Deploy to staging on merge to main; manual approval for production.
Environments: local, staging, production; config via environment variables.
Infra (AWS example): ECS Fargate (API/workers), RDS PostgreSQL (pgvector), ElastiCache Redis, S3, CloudFront, Secrets Manager, CloudWatch. Infra as code (Terraform) is a P2.
Migrations: Alembic, run as a release step; backward-compatible changes.
15. Suggested Repository Structure
staywize-ai/
├── apps/
│   ├── web/                     # Next.js app
│   │   ├── app/(tenant|manager|owner|admin)/
│   │   ├── components/ (ui, charts, three/)
│   │   └── lib/ (api client, auth)
│   └── api/                     # FastAPI app
│       ├── app/
│       │   ├── core/            # config, security, deps, tenancy
│       │   ├── modules/
│       │   │   ├── auth/ rooms/ tenants/ billing/
│       │   │   ├── electricity/ complaints/ food/
│       │   │   ├── notifications/ analytics/ audit/
│       │   │   └── ai/ (rag/, agents/, ml/, vision/)
│       │   ├── workers/         # scheduled & async jobs
│       │   └── main.py
│       ├── alembic/
│       └── tests/
├── ml/                          # notebooks, training scripts, datasets (synthetic)
├── infra/                       # docker, terraform, CI configs
├── docs/                        # architecture, ADRs, API, runbooks
├── docker-compose.yml
└── README.md
16. Development Roadmap
Phase	Scope	Exit criteria
1	Auth, RBAC, DB schema, multi-tenancy, four dashboard shells	Each role logs in and sees its dashboard; tenant isolation tests pass
2	Rooms/beds, allocation, tenants, rent invoices, electricity, complaints	Full onboarding → invoice → complaint flow works end to end
3	Razorpay UPI payments, webhooks, receipts, WebSocket + email notifications	Test-mode payment auto-marks invoice paid; reminders fire
4	GenAI chatbot, RAG, complaint classifier, bill scanner	Chat answers grounded with citations; classifier meets accuracy target
5	Analytics, ML forecasting, anomaly detection, sentiment, business assistant	Owner dashboard shows forecasts with confidence; anomalies flagged
6	3D building visualization	Real-time bed-status 3D view with permission-aware panel
7	Hardening: tests, security review, observability, cloud deployment, demo data	CI green, staging/prod live, README + demo video
16.1 MVP Definition

Phases 1–3 plus the RAG chatbot (AI-1) constitute a demonstrable MVP.

17. Success Metrics
Metric	Target
Rent collected on time	+20% vs. baseline (simulated/pilot)
Complaint first-response time	< 4 working hours
Chatbot answer helpfulness	≥ 80% thumbs-up on eval set
Complaint classifier F1	≥ 0.85 on labelled set
Revenue forecast error	MAPE ≤ 15% with sufficient history
Test coverage (core modules)	≥ 80%
18. Risks & Mitigations
Risk	Impact	Mitigation
No real historical data for ML	Weak forecasts	Synthetic data generator, clear “insufficient data” UX, label demo data
Payment provider access/credentials	Blocks real payments	Razorpay test mode, abstracted payment interface
LLM cost/latency/hallucination	Poor UX, spend	Caching, small models for classification, RAG grounding, rate limits, fallbacks
Scope creep (many AI features)	Unfinished product	Strict P0/P1/P2 prioritization, phased delivery
Cross-tenant data leak	Critical	Repository-level scoping + RLS + automated isolation tests
3D performance on low-end devices	Poor UX	Instancing, LOD, 2D fallback
19. Resume Description (use once features are implemented)

StayWize AI – AI-Powered Multi-Tenant PG & Hostel Management Platform Developed an intelligent full-stack accommodation management platform integrating Generative AI, RAG-based conversational assistants, predictive machine learning, interactive 3D room visualization, automated billing, digital payments and role-based dashboards to streamline hostel operations and enable data-driven business decisions.

Target roles: AI/ML Engineer · Generative AI Engineer · Full Stack Developer · SDE · Python/Backend Developer · Frontend Developer · Data Analyst · Cloud & DevOps Engineer.

20. Open Questions
Single-organization-per-owner or can one owner hold multiple organizations?
Which LLM provider and embedding model (cost, data residency)?
Billing rules: pro-rata for partial months? Fixed vs. variable late fees?
Notification channels beyond email (SMS/WhatsApp) and their provider?
Hosting target for the demo: AWS or Azure?
21. Glossary
Term	Meaning
PG	Paying Guest accommodation
RBAC	Role-Based Access Control
RAG	Retrieval-Augmented Generation
RLS	Row-Level Security (PostgreSQL)
pgvector	PostgreSQL extension for vector similarity search
UPI	Unified Payments Interface (India)
SLA	Service Level Agreement