# Google Workspace CLI — Launch Work Plan
**Date:** Tuesday 31 March 2026
**Owner:** Kev
**Goal:** Build attempt / launch push for `gws` CLI product + Perth SME automation offering

---

## Pre-Flight (Before You Start Building)

- [ ] **Environment setup** — Confirm Node.js 18+ installed, `npm install -g @googleworkspace/cli` succeeds on target machine
- [ ] **GCP project** — Run `gws auth setup` to walk through Google Cloud project config. Confirm OAuth consent screen is configured with correct branding (Good AI / your test domain)
- [ ] **OAuth scopes audit** — Review which scopes you actually need for the demo/MVP. Start with read-only: `drive.readonly`, `gmail.readonly`, `calendar.readonly`. Add write scopes only for specific demo flows
- [ ] **Credentials** — Run `gws auth login` and confirm token persists. If headless Linux, use `--no-keyring` and set `GWS_CREDENTIALS_FILE` env var per the Technical Specification
- [ ] **Schema test** — Run `gws schema drive.files.list` and `gws schema gmail.users.messages.list` to confirm Discovery Service is resolving. If stale, run `gws cache clear`
- [ ] **n8n status** — Confirm your n8n instance at `localhost:5678` is running and healthy. Check Docker container `n8n/n8n-1` is up

---

## Phase 1: Core CLI Validation (Morning)

### 1.1 Drive Operations
- [ ] `gws drive files list --fields "files(id,name,mimeType)" --params '{"pageSize": 10}'` — confirm you get structured JSON back
- [ ] Test `--page-all` flag on a larger listing to validate auto-pagination
- [ ] Test file upload: `gws drive files create --upload <test-file> --json '{"name": "test-upload.txt"}'`
- [ ] Test download: `gws drive files get --params '{"fileId": "ID"}' --output ./test-download.txt`

### 1.2 Gmail Operations
- [ ] `gws gmail users messages list --params '{"userId": "me", "maxResults": 5}' --fields "messages(id,snippet)"` — confirm mail listing
- [ ] Read a specific message with full payload
- [ ] **Safe Mode test:** Draft a test email using `--dry-run` first, then send with approval

### 1.3 Calendar Operations
- [ ] List upcoming events from primary calendar
- [ ] Create a test event using `--dry-run`, then execute
- [ ] Confirm timezone handling for AWST (UTC+8)

### 1.4 Sheets Operations
- [ ] Create a test spreadsheet: `gws sheets spreadsheets create --json '{"properties": {"title": "CLI Test Sheet"}}'`
- [ ] Write data to a range, then read it back

---

## Phase 2: MCP + Gemini Integration (Midday)

### 2.1 MCP Server Config
- [ ] Confirm `.gemini/settings.json` has the `mcpServers.google-workspace` block configured per Technical Specification
- [ ] Set env vars: `GOOGLE_WORKSPACE_CLI_CLIENT_ID`, `GOOGLE_WORKSPACE_CLI_CLIENT_SECRET`, `GWS_CREDENTIALS_FILE`
- [ ] Test MCP stdio transport: verify Gemini-CLI can call Workspace methods via `gws --mcp`

### 2.2 First Agentic Loop
- [ ] Build a read-only "YOLO Mode" loop: Gemini reads Drive metadata → summarises recent files → outputs structured JSON
- [ ] Test the Reason-Act pattern: Gemini analyses a Gmail inbox → identifies action items → drafts responses (Safe Mode — approval required)
- [ ] Validate context window usage — ensure `--fields` masks are keeping payloads under control

### 2.3 n8n Orchestration
- [ ] Create a basic n8n workflow: Webhook trigger → Execute gws command → Return result
- [ ] Wire up Slack/notification channel for Safe Mode approvals
- [ ] Test forensic logging: confirm stdout/stderr from gws flows into n8n execution history

---

## Phase 3: Demo Automation Builds (Afternoon)

Pick 1-2 from the Service Catalogue to have as working demos:

### Option A: Cash Flow Accelerator (Recommended first demo)
- [ ] Trigger: Xero webhook on invoice creation
- [ ] Action: gws sends payment reminder email via Gmail
- [ ] Follow-up: SMS via Twilio if unpaid after 3 days
- [ ] Dashboard: Basic n8n execution dashboard showing flow

### Option B: Google Review Management
- [ ] Trigger: New Google Business Profile review
- [ ] Reasoning: Gemini analyses sentiment and drafts response
- [ ] Action: Auto-posts response (with Safe Mode approval)
- [ ] Alert: Slack notification for negative reviews

### Option C: Speed-to-Lead
- [ ] Trigger: Form submission (Fillout/web form)
- [ ] Action: Create contact in CRM + send personalised email via gws Gmail
- [ ] Timing: Measure sub-30-second response time

---

## Phase 4: Content & Positioning (Late Afternoon)

- [ ] **Landing page copy** — Review `concept-overview.md` and `Service-Catalogue.md`. Extract key messaging for a landing page or pitch deck
- [ ] **Pricing validation** — Cross-check the Master Pricing Reference against your actual costs. Confirm the BizNova Formula math works for your target client (monthly labor savings × 25-50%)
- [ ] **Demo recording** — Screen-record one end-to-end automation flow for portfolio/client pitch
- [ ] **JTBD messaging** — Ensure all client-facing copy leads with outcomes ("Cash Flow Accelerator") not tools ("n8n + Xero integration")

---

## Phase 5: Hardening & Risk Checks (End of Day)

- [ ] **Rate limits** — Confirm you're not hitting the 2,400 QPM Directory API limit during testing
- [ ] **Scope audit** — Review all OAuth scopes granted. Remove any that aren't needed for current demo flows
- [ ] **Privacy Act compliance** — Verify no PII is being passed to LLM context without anonymisation
- [ ] **Error handling** — Test known failure modes:
  - [ ] Expired token → does gws handle re-auth gracefully?
  - [ ] Rate limit hit → does exponential backoff kick in?
  - [ ] Stale discovery cache → does `gws cache clear` resolve?
- [ ] **Backup** — Commit all working configs and workflow JSONs to the repo

---

## Documents Already In Place

| Document | Status | Notes |
|----------|--------|-------|
| `brief.md` | Done | Perth SME market analysis, pricing, roadmap |
| `concept-overview.md` | Done | JTBD framework, sector deep-dives, ROI map |
| `Technical-Specification.md` | Done | Architecture, MCP config, security, failure modes |
| `Service-Catalogue.md` | Done | 10 products with 3-tier pricing |
| `Integration-guide.md` | Done | n8n integration walkthrough |
| `CONTEXT.md` | Done | CLI syntax reference, agent rules of engagement |
| `README.md` | Done | Installation, quick start, full CLI docs |
| `AGENTS.md` | Done | Agent contribution guidelines |

---

## What's Missing / To Create Tomorrow

- [ ] `.env` file with real GCP credentials (from `.env.example`)
- [ ] Working n8n workflow JSON for at least one demo automation
- [ ] MCP server config tested end-to-end with Gemini-CLI
- [ ] A recorded demo (screen capture) of one full Reason-Act loop
- [ ] Client-facing one-pager or pitch deck (pull from Service Catalogue)

---

## Success Criteria for Tomorrow

By end of day Tuesday 31 March, you should have:

1. **CLI working** — `gws` authenticated and executing commands against your Workspace
2. **MCP bridge live** — Gemini-CLI calling Workspace via MCP stdio
3. **One demo automation** — End-to-end flow running through n8n
4. **Positioning locked** — Key messaging extracted and ready for client conversations
5. **Known risks mitigated** — Rate limits, scopes, and error handling validated
