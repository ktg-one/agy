# 📊 Active Agent State Matrix (STATE.md)

Active snapshot of the SOTA Developer Environment, active lanes, and system boundaries.

---

## 🚀 Active Agent Profile
*   **Agent ID**: `Antigravity-v3`
*   **Active Domain**: `Task-Google-Workspace-CLI-—-Ph`
*   **Active Tags**: `#TASK`, `#GWS-CLI`, `#AUTH`
*   **Active Anchors**: `['task_name', 'sign_in_time', 'workspace']`
*   **Domain Context**: "Actively executing: Google Workspace CLI — Phase 1: Install & Auth. Successfully completed and delivered the 3CX Google Workspace Integration Runbook for Kismet Finance Group."

---

## 📋 Active Lanes & Task Allocation
*   **Max Concurrent Lanes**: 4 (ADHD research limit)
*   **Current Occupied Lanes**: 1 / 4
*   **Active Task**: `Google Workspace CLI — Phase 1: Install & Auth`
    *   *Sign-In Timestamp*: `2026-05-26 15:21`
    *   *Sign-In Status*: Start state successfully simulated and logged to AgentMemory (`standalone.json`).

---

## 🔌 NAS Local Port Registry

All core automation services are running as native Docker containers directly in WSL:

| Port | Protocol | Container Name | Service | Status |
|------|----------|----------------|---------|--------|
| **3111** | HTTP (REST) | `n8n-iii-engine-1` | **AgentMemory API** | **ACTIVE** |
| **3113** | HTTP (HTML) | `iii-console` | **AgentMemory Viewer** | **ACTIVE** |
| **5678** | HTTP (REST) | `n8n-n8n-1` | **n8n Webhook / UI** | **ACTIVE** |
| **3000** | HTTP (HTML) | `n8n-open-webui-1` | **Open WebUI** | **ACTIVE** |
| **11434** | HTTP (REST) | `n8n-ollama-1` | **Ollama Local LLM** | **ACTIVE** |
| **6333** | HTTP (REST) | `qdrant` | **Qdrant Vector DB** | **ACTIVE** |

---

## 🛠️ Repository Status: `n8n-ai`
*   **WSL Directory**: `/home/kevin/projects/n8n-ai`
*   **GitHub Remote**: `https://github.com/ktg-one/n8n-ai.git`
*   **Branch**: `main` (Working tree clean, successfully synchronized)
*   **Framework**: n8n Official `self-hosted-ai-starter-kit` (Docker-compose postgres + qdrant + ollama)
