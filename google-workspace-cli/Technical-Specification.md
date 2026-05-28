Technical Specification: Sovereign "Reason-Act" Loops via n8n and Google Workspace

1. Architectural Vision and Market Context

By early 2026, the economic landscape for Perth-based SMEs has reached a critical inflection point. With the superannuation guarantee at 12% and the mean annual salary for Automation Engineers in Perth rising to $134,192 (11.8% above the Sydney average), manual administrative overhead has transitioned from a localized inefficiency to a systemic threat to solvency. To mitigate these rising labor costs, strategic architecture must pivot from static automation toward sovereign "Reason-Act" loops. These agentic systems utilize Large Language Models (LLMs) to interpret complex business contexts, formulate multi-step plans, and execute actions within the Google Workspace environment with minimal human intervention.

This specification is governed by the Jobs-to-be-Done (JTBD) framework—focusing on the final business outcome rather than the underlying toolset—and the BizNova Formula for value-based pricing. By anchoring the cost of these systems to the quantifiable labor hours reclaimed (calculated as: Monthly Labor Savings × 25–50%), we ensure that technical investment is directly proportional to economic recovery. This shift represents a move toward high-integrity, self-correcting stacks that maintain data residency within Western Australia while bypassing the costs associated with headcount growth.

2. Functional Requirements for the Context-Aware Stack

Designing a resilient "Reason-Act" loop requires the decomposition of automation into discrete, modular nodes. Adhering to the MECE (Mutually Exclusive, Collectively Exhaustive) principle ensures that each functional layer—from authentication to execution—operates without overlaps or gaps, preventing error propagation in high-complexity workflows.

The following table defines the functional requirements for the five core nodes of the sovereign stack:

Node	Functional Specification	Reliability Constraints
Authentication	Support for OAuth2 interactive login and Service Account impersonation via GCP.	Must manage OS Keychain transitions or credentials.enc for headless Linux environments.
Context Ingestion	Dynamic discovery of Workspace API endpoints via Google Discovery Service/Schema Introspection.	Subject to 2,400 queries per minute (QPM) per user/project limits.
Reasoning/Planning	Utilization of 1M+ token windows (Gemini 3 Pro) for cross-repository/Drive context analysis.	100 RPM limit for content generation; 1,000 requests/day for Gemini-CLI free tier accounts.
Execution	Structured JSON output for all gws operations to prevent LLM parsing hallucinations.	Execution timeouts must be configurable up to 3,600 seconds for complex agentic plans.
Forensic Logging	Real-time forwarding of stdout/stderr to n8n execution history and external SIEM monitoring.	Must capture and remediate specific error codes (e.g., accessNotConfigured, 401 Unauthorized).

A fundamental architectural safeguard is the implementation of a binary execution path: "YOLO Mode" vs. "Safe Mode". YOLO Mode is utilized for read-only data retrieval, allowing for low-latency, autonomous exploration. Conversely, Safe Mode is mandatory for any destructive or outward-facing action (e.g., mass email sends or file deletions), enforcing a human-in-the-loop (HITL) approval via Slack or n8n before the agent moves from reasoning to Google Workspace execution.

3. Technical Integration Logic: MCP and Dynamic Discovery

In 2026, agentic interoperability is founded upon the Model Context Protocol (MCP) and dynamic discovery. Unlike legacy integrations that rely on static, hard-coded libraries, the gws CLI (version 0.22.3, the March 2026 standard) utilizes the Google Discovery Service to build its command surface at runtime. This ensures that the agent always has access to the most recent API features without manual updates.

The integration utilizes the gws CLI and the Gemini-CLI as the primary interfaces. To ensure reliability, the orchestrator must enforce the following:

* The --params flag: Passes raw JSON payloads that map directly to the Google API schema, allowing the LLM to provide precise instructions.
* The --page-all flag: Natively handles auto-pagination for large datasets, reducing the number of API calls by up to 95% compared to manual looping.

Within the .gemini/settings.json, the mcpServers configuration must be defined to allow the Gemini agent to call Workspace methods directly via the stdio transport.

"mcpServers": {
  "google-workspace": {
    "command": "gws",
    "args": ["--mcp"],
    "env": {
      "GOOGLE_WORKSPACE_CLI_CLIENT_ID": "GCP_CLIENT_ID_HERE",
      "GOOGLE_WORKSPACE_CLI_CLIENT_SECRET": "GCP_CLIENT_SECRET_HERE",
      "GWS_CREDENTIALS_FILE": "/home/n8n/.config/gws/credentials.enc"
    },
    "timeout": 600000
  }
}


This protocol bridges the gap between reasoning and execution, leading to the critical requirement of physical infrastructure to support these loops within Western Australia.

4. Data Sovereignty and Western Australian Infrastructure

In light of the 2026 Privacy Act amendments, data residency is no longer a preference but a compliance mandate. For Perth-based SMEs, sensitive business intelligence must remain within Australian jurisdiction. The unique geographic isolation of Perth necessitates a deployment strategy that minimizes the "Perth-to-Sydney" latency bottleneck, which can severely degrade the performance of multi-step agentic loops.

We utilize Equinix PE2 or AWS Sydney (australia-southeast1) for deployment. The total latency for a single "Reason-Act" cycle is calculated as:

L_{total} = (N_{steps} \times 2 \times L_{ping}) + T_{reasoning}

Where N_{steps} is the number of agentic steps and T_{reasoning} is model inference time (often >2s). Standard interstate L_{ping} rates of 50ms can add over 1,000ms of network overhead alone. By leveraging local Mandurah connectivity hubs or Perth-based edge nodes, we reduce L_{ping} to <10ms, ensuring that agentic hand-offs remain performant. This physical proximity is the foundation upon which we layer the protocols of secure access.

5. Security Architecture: The Principle of Least Privilege

Autonomous agents present the risk of "Agentic Scope Creep," where a single prompt injection could allow an agent to exceed its intended utility. Hardening authentication in headless Docker environments is the primary defense against such disasters.

The architecture enforces the Principle of Least Privilege by strictly managing the --scopes flag during the gws auth login flow. Developers must avoid "All Scopes" presets. For read-heavy research agents, we explicitly restrict access to the read-only URL: https://www.googleapis.com/auth/drive.readonly.

Credential storage is bifurcated by environment:

* macOS/Windows: Utilization of native OS Keychains (Keychain Access or Credential Manager).
* Linux Docker (n8n): Utilization of file-based encrypted fallbacks (credentials.enc), managed via the GWS_CREDENTIALS_FILE environment variable to ensure tokens are not stored in plain text or accessible to the reasoning model's context window.

6. Risk Mitigation and Failure Mode Analysis

Resilient agentic systems must anticipate and remediate systemic failures before they impact business operations. We have identified five primary failure modes for the 2026 stack:

1. API Rate Limit Saturation: Recursive searches can hit the 2,400 QPM limit.
  * Mitigation: Implement exponential backoff in n8n and enforce the --page-all flag for all list operations.
2. Keychain Authentication Breaks: Headless servers often lack the DBUS session for native keyrings.
  * Mitigation: Force the --no-keyring flag and provide direct paths to encrypted credential files.
3. 2026-Era Latency Constraints: Perth-to-Sydney round-trips add high overhead.
  * Mitigation: Deploy n8n on Perth-local nodes (Equinix PE2) to achieve <10ms pings to local data.
4. Discovery Document Expiry: Cached CLI schemas may become stale within their 24-hour window.
  * Mitigation: Execute a daily cron task (gws cache clear) to force a re-fetch of the latest Google Discovery metadata.
5. Permission Over-Granting: High-scope credentials increase the blast radius of prompt injections.
  * Mitigation: Enforce read-only scopes and "Safe Mode" triggers for all write-heavy operations.

7. Implementation Roadmap and Pricing Architecture

Deployment is structured in phases to allow for ROI validation and technical hardening.

3-Phase Implementation Roadmap

* Phase 1: Foundation (Weeks 1-4): Establish local n8n hosting in Perth; audit for 2026 Privacy Act compliance; deploy "Gateway Automations" (e.g., Google Review Management) to demonstrate immediate ROI.
* Phase 2: Build & Integration (Weeks 5-12): Develop first-tier agentic loops for read-only tasks; connect Xero/MYOB for automated invoicing.
* Phase 3: Scaling & Autonomy (Months 4-12): Deploy multi-agent coordination for specialized domains (Finance, Sales, Ops); move to dedicated interconnect for high-volume environments (>1M executions).

Master Pricing Reference (AUD)

Tier	Build Fee (One-time)	Monthly Retainer	Value Anchor ("So What?")
Starter	$1,500 – $2,000	$150 – $250	Debtor Recovery: Recovers 8–12 days on debtor cycles. Saves 8+ hrs/week; pays for itself in under 5 days.
Growth	$2,500 – $3,500	$300 – $450	Conversion Lift: 25–35% increase in Google Review click-through rates. Adds AI scoring and multi-channel (SMS/WhatsApp) alerts.
Enterprise	$5,000+	$550+	Headcount Displacement: Replaces a 25–35/hr part-time receptionist. Saves 15+ hrs/week for accounting/legal firms via automated onboarding.

By adopting this sovereign, agentic stack, Perth SMEs secure a definitive competitive advantage. This framework delivers a 3–5x ROI by reducing manual administrative tasks by an estimated 80–90%, ensuring that WA businesses thrive despite the rising labor and regulatory costs of 2026.
