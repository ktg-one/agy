#!/usr/bin/env python3
"""
conductor.py - Master Orchestrator for the Straw Hat Prompt / SCCD Runtime.
Ties together:
1. mem0 memory system (REST client with default user 'kevinktg')
2. sccd_model.py (Cognitive simulator, Negentropic collapse)
3. self_token.py (Domain isolation and Time-Travel snapshot restoration)
4. kanban.md (Automatic task parsing, sign-in/out, and memory updates)
"""

import os
import sys
import re
import yaml
import time
import requests
import json
from datetime import datetime
from typing import List, Dict, Any, Tuple

# Add current dir to path for imports
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

# Force UTF-8 encoding for stdout/stderr to prevent CP1252/UnicodeEncodeError on Windows
if sys.platform.startswith('win'):
    try:
        sys.stdout.reconfigure(encoding='utf-8')
        sys.stderr.reconfigure(encoding='utf-8')
    except AttributeError:
        pass # Fallback for old python versions

try:
    from sccd_model import Anchor, Self, Consciousness, Choice, Decision
    from self_token import SelfToken, StateSnapshotStore, StateIndexer
except ImportError:
    print("[Warning] Could not import sccd_model or self_token. Ensure they are in the same folder.")
    sys.exit(1)

# Paths
ENV_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env")
CONFIG_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "shp", "starter_harness", "config.yaml")
KANBAN_PATH = r"C:\Users\kevin\projects\knowledge2026\tasks\kanban.md"

# ANSI colors for slick terminal output
class Colors:
    CYAN = '\033[96m'
    GREEN = '\033[92m'
    YELLOW = '\033[93m'
    RED = '\033[91m'
    BOLD = '\033[1m'
    UNDERLINE = '\033[4m'
    END = '\033[0m'
    MAGENTA = '\033[95m'
    BLUE = '\033[94m'

# Helper to print slick panels
def print_header(title: str):
    print(f"\n{Colors.BOLD}{Colors.CYAN}+----------------------------------------------------------+{Colors.END}")
    print(f"{Colors.BOLD}{Colors.CYAN}| {title.ljust(56)} |{Colors.END}")
    print(f"{Colors.BOLD}{Colors.CYAN}+----------------------------------------------------------+{Colors.END}")

# --- Load Environment & Configurations ---
def load_env(path: str) -> Dict[str, str]:
    env = {}
    if os.path.isfile(path):
        with open(path, 'r', encoding='utf-8') as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith('#') and '=' in line:
                    k, v = line.split('=', 1)
                    env[k.strip()] = v.strip()
    return env

ENV = load_env(ENV_PATH)
MEM0_API_KEY = ENV.get("MEM0_API_KEY", "")
MEM0_USER_ID = ENV.get("MEM0_DEFAULT_USER_ID", "kevinktg")

def get_config() -> dict:
    if os.path.isfile(CONFIG_PATH):
        with open(CONFIG_PATH, 'r', encoding='utf-8') as f:
            return yaml.safe_load(f)
    return {
        "execution": {"max_active_lanes": 4, "atomic_task": True, "caveman_output": True},
        "goals": {"autonomous_coding": True}
    }

# --- AgentMemory Local JSON DB Client ---
class AgentMemoryClient:
    def __init__(self, db_path: str = r"C:\Users\kevin\.agentmemory\standalone.json"):
        self.db_path = db_path

    def is_configured(self) -> bool:
        return os.path.isfile(self.db_path)

    def search(self, query: str) -> List[Dict[str, Any]]:
        if not self.is_configured():
            print(f"{Colors.YELLOW}[AgentMemory] Local DB at {self.db_path} not found.{Colors.END}")
            return []
        try:
            with open(self.db_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            # The structure is {"mem:memories": { "id_1": {...}, "id_2": {...} }}
            memories_dict = data.get("mem:memories", {})
            results = []
            
            query_clean = query.lower()
            for mem_id, mem in memories_dict.items():
                content = mem.get("content", "")
                title = mem.get("title", "")
                concepts = mem.get("concepts", [])
                
                # Check if query matches content, title, or any concept
                if (query_clean in content.lower() or 
                    query_clean in title.lower() or 
                    any(query_clean in concept.lower() for concept in concepts)):
                    
                    results.append({
                        "id": mem.get("id"),
                        "type": mem.get("type", "fact"),
                        "title": title,
                        "content": content,
                        "concepts": concepts,
                        "strength": mem.get("strength", 7),
                        "updatedAt": mem.get("updatedAt", "")
                    })
            
            # Sort results by strength descending
            results.sort(key=lambda x: x.get("strength", 0), reverse=True)
            return results
        except Exception as e:
            print(f"{Colors.RED}[AgentMemory Error] Failed to read database: {e}{Colors.END}")
        return []

    def save(self, content: str, title: str = "", concepts: List[str] = [], mem_type: str = "fact") -> bool:
        if not self.is_configured():
            os.makedirs(os.path.dirname(self.db_path), exist_ok=True)
            data = {"mem:memories": {}}
        else:
            try:
                with open(self.db_path, 'r', encoding='utf-8') as f:
                    data = json.load(f)
            except Exception:
                data = {"mem:memories": {}}
        
        try:
            memories_dict = data.setdefault("mem:memories", {})
            mem_id = f"mem_manual_{int(time.time())}_{os.getpid()}"
            
            new_mem = {
                "id": mem_id,
                "type": mem_type,
                "title": title or f"Manual Log {datetime.now().strftime('%Y-%m-%d')}",
                "content": content,
                "concepts": concepts or ["manual-entry", "conductor-log"],
                "files": [],
                "createdAt": datetime.now().isoformat() + "Z",
                "updatedAt": datetime.now().isoformat() + "Z",
                "strength": 7,
                "version": 1,
                "isLatest": True,
                "sessionIds": []
            }
            
            memories_dict[mem_id] = new_mem
            
            with open(self.db_path, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=2)
            return True
        except Exception as e:
            print(f"{Colors.RED}[AgentMemory Error] Save failed: {e}{Colors.END}")
        return False

agentmemory_client = AgentMemoryClient()

# --- Kanban File Parser & Manager ---
class KanbanManager:
    def __init__(self, path: str):
        self.path = path

    def read_kanban(self) -> Tuple[List[str], List[str], List[str], List[str]]:
        if not os.path.isfile(self.path):
            print(f"{Colors.RED}[Kanban Error] Kanban board not found at {self.path}{Colors.END}")
            return [], [], [], []

        not_started = []
        in_progress = []
        done = []
        activity_log = []
        
        current_section = None

        with open(self.path, 'r', encoding='utf-8') as f:
            for line in f:
                line_stripped = line.strip()
                if line_stripped.startswith("## Not Started"):
                    current_section = "not_started"
                    continue
                elif line_stripped.startswith("## In Progress"):
                    current_section = "in_progress"
                    continue
                elif line_stripped.startswith("## Done"):
                    current_section = "done"
                    continue
                elif line_stripped.startswith("## Activity Log"):
                    current_section = "activity"
                    continue
                elif line_stripped.startswith("##") or line_stripped.startswith("---"):
                    current_section = None
                    continue

                if current_section == "not_started" and line_stripped.startswith("- [ ]"):
                    not_started.append(line_stripped[5:].strip())
                elif current_section == "in_progress" and line_stripped.startswith("- [/]"):
                    in_progress.append(line_stripped[5:].strip())
                elif current_section == "in_progress" and line_stripped.startswith("- [ ]"):
                    in_progress.append(line_stripped[5:].strip())
                elif current_section == "done" and line_stripped.startswith("- [x]"):
                    done.append(line_stripped[5:].strip())
                elif current_section == "activity" and line_stripped.startswith("-"):
                    activity_log.append(line_stripped[1:].strip())

        return not_started, in_progress, done, activity_log

    def write_kanban(self, not_started: List[str], in_progress: List[str], done: List[str], activity_log: List[str]):
        if not os.path.isfile(self.path):
            return

        with open(self.path, 'r', encoding='utf-8') as f:
            content = f.read()

        # Split metadata
        meta_match = re.match(r"^---\n.*?\n---\n", content, re.DOTALL)
        metadata = meta_match.group(0) if meta_match else ""

        new_content = metadata
        if not metadata:
            new_content = "---\ntags:\n  - tasks\n  - kanban\ncreated: 2026-03-31\nupdated: 2026-03-31\n---\n\n"
        
        new_content += "# Kanban — Good AI Tasks\n\n"
        
        new_content += "## Not Started\n"
        for t in not_started:
            new_content += f"- [ ] {t}\n"
        new_content += "\n"

        new_content += "## In Progress\n"
        for t in in_progress:
            new_content += f"- [/] {t}\n"
        new_content += "\n"

        new_content += "## Done\n"
        for t in done:
            new_content += f"- [x] {t}\n"
        new_content += "\n"

        new_content += "## Activity Log\n"
        for log in activity_log:
            new_content += f"- {log}\n"
        
        with open(self.path, 'w', encoding='utf-8') as f:
            f.write(new_content)

kanban_manager = KanbanManager(KANBAN_PATH)

# --- Global Orchestration State ---
class SystemConductor:
    def __init__(self):
        self.config = get_config()
        self.indexer = StateIndexer()
        self.agentmemory = agentmemory_client
        self.agent_id = "Antigravity-v3"
        
        # Load system base Anchors
        initial_anchors = [
            Anchor("agent_id", self.agent_id),
            Anchor("max_active_lanes", self.config["execution"].get("max_active_lanes", 4)),
            Anchor("workspace", os.path.dirname(os.path.abspath(__file__)))
        ]
        self.indexer.transition_domain(
            target_domain="System-Root",
            new_anchors={a.name: a.value for a in initial_anchors},
            tags={"#SYS", "#ROOT"},
            context="Base system orchestrator initialized."
        )
        
        # Run SOTA start-up archiving protocol
        self.archive_previous_state()

    def archive_previous_state(self):
        """
        Start-up protocol: Archives the old state database and snapshot files.
        Directory / File format: MMDDYYYY-ModelID-REASONING/score_10-DOMAIN-<timestamp>.json
        """
        backup_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "backups")
        db_path = r"C:\Users\kevin\.agentmemory\standalone.json"
        
        if not os.path.isfile(db_path):
            return
            
        try:
            # Format directory and filename components
            date_str = datetime.now().strftime("%m%d%Y")
            model_id = "Gemini3.5Flash"
            reasoning_score = "9" # Reasoning level out of 10
            
            # Create subfolder: backups/MMDDYYYY-ModelID-REASONING
            reasoning_folder = f"{date_str}-{model_id}-REASONING"
            archive_subdir = os.path.join(backup_dir, reasoning_folder)
            os.makedirs(archive_subdir, exist_ok=True)
            
            domain_name = self.indexer.active_token.domain_name if self.indexer.active_token else "System-Root"
            domain_clean = domain_name.replace(" ", "-").replace("/", "_")
            time_suffix = datetime.now().strftime("%H%M%S")
            
            # File name: score_10-DOMAIN-timestamp.json
            archive_name = f"{reasoning_score}_10-{domain_clean}-{time_suffix}.json"
            archive_path = os.path.join(archive_subdir, archive_name)
            
            # Copy database file to backups subfolder
            import shutil
            shutil.copy2(db_path, archive_path)
            print(f"  {Colors.GREEN}[Archive Protocol] Successfully archived state to: {reasoning_folder}/{archive_name}{Colors.END}")
        except Exception as e:
            print(f"  {Colors.RED}[Archive Protocol Error] Failed to archive previous state: {e}{Colors.END}")

    def print_status(self):
        print_header("System Conductor Status")
        active = self.indexer.active_token
        print(f"  {Colors.BOLD}Agent ID:{Colors.END} {Colors.CYAN}{self.agent_id}{Colors.END}")
        print(f"  {Colors.BOLD}Active Domain:{Colors.END} {Colors.GREEN}{active.domain_name if active else 'None'}{Colors.END}")
        if active:
            print(f"  {Colors.BOLD}Active Tags:{Colors.END} {', '.join(active.semantic_tags)}")
            print(f"  {Colors.BOLD}Active Anchors:{Colors.END} {list(active.state_anchors.keys())}")
            print(f"  {Colors.BOLD}Domain Context:{Colors.END} \"{active.conversation_context}\"")
        print(f"  {Colors.BOLD}Snapshots in Store:{Colors.END} {len(self.indexer.snapshot_store.snapshots)}")
        print(f"  {Colors.BOLD}AgentMemory Integration:{Colors.END} {'ACTIVE' if self.agentmemory.is_configured() else 'DISABLED'}")
        
        # Lane Count
        ns, ip, dn, _ = kanban_manager.read_kanban()
        print(f"  {Colors.BOLD}Active Lanes (In Progress):{Colors.END} {len(ip)} / {self.config['execution'].get('max_active_lanes', 4)}")

    def sign_in(self, task_query: str):
        ns, ip, dn, logs = kanban_manager.read_kanban()
        
        # Check active lanes limit
        limit = self.config["execution"].get("max_active_lanes", 4)
        if len(ip) >= limit:
            print(f"{Colors.RED}[Lane Limit Violated] Max active lanes ({limit}) reached. Cannot sign in.{Colors.END}")
            print(f"  Active lanes: {ip}")
            return

        # Find matching task in Not Started
        matched_task = None
        for t in ns:
            if task_query.lower() in t.lower():
                matched_task = t
                break
        
        if not matched_task:
            print(f"{Colors.RED}[Task Not Found] No task matching '{task_query}' in 'Not Started'.{Colors.END}")
            print(f"  Not Started tasks: {ns}")
            return

        # Remove from Not Started, Add to In Progress
        ns.remove(matched_task)
        ip.append(matched_task)
        
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M")
        log_entry = f"{self.agent_id} - {timestamp} - SIGN IN (Task: {matched_task})"
        logs.append(log_entry)
        
        # Save Kanban
        kanban_manager.write_kanban(ns, ip, dn, logs)
        
        # Cognitive SCCD decision for signing in:
        # Option 1: complete process (Kanban sign-in -> agent memory log -> domain transition)
        # Option 2: minimal process (Kanban sign-in -> domain transition)
        print(f"\n  {Colors.BOLD}[Cognitive Conductor] Evaluating task sign-in trajectories...{Colors.END}")
        trajectories = [
            ["sign_in_kanban", "log_agent_memory", "transition_domain"],
            ["sign_in_kanban", "transition_domain"]
        ]
        chosen = self.run_cognitive_decision(
            problem_statement=f"Operational Selection: Task Sign-In for '{matched_task}'",
            trajectories=trajectories
        )
        print(f"  {Colors.GREEN}[Cognitive Conductor] Collapsed onto trajectory: {' -> '.join(chosen)}{Colors.END}")
        
        print(f"\n{Colors.GREEN}[Success] Signed into task: '{matched_task}'{Colors.END}")
        
        # Log to AgentMemory
        mem_str = f"Agent {self.agent_id} signed in to task: '{matched_task}' at {timestamp}. Workspace context active."
        self.agentmemory.save(
            content=mem_str,
            title=f"Conductor Task Sign-In: {matched_task[:30]}",
            concepts=["task-signin", "kanban", matched_task[:15].lower().replace(" ", "-")]
        )
        print(f"  {Colors.CYAN}--> Start state logged to AgentMemory.{Colors.END}")

        # Transition operational domain
        domain_name = f"Task-{matched_task[:25].replace(' ', '-')}"
        self.indexer.transition_domain(
            target_domain=domain_name,
            new_anchors={"task_name": matched_task, "sign_in_time": timestamp},
            tags={"#TASK", f"#{matched_task[:15].replace(' ', '')}"},
            context=f"Actively executing: {matched_task}"
        )
        print(f"  {Colors.CYAN}--> Domain transitioned to {domain_name}. State preserved.{Colors.END}")

    def sign_out(self, task_query: str):
        ns, ip, dn, logs = kanban_manager.read_kanban()

        # Find matching task in In Progress
        matched_task = None
        for t in ip:
            if task_query.lower() in t.lower():
                matched_task = t
                break
        
        if not matched_task:
            print(f"{Colors.RED}[Task Not Found] No task matching '{task_query}' in 'In Progress'.{Colors.END}")
            print(f"  In Progress tasks: {ip}")
            return

        # Remove from In Progress, Add to Done
        ip.remove(matched_task)
        
        # Check if already in Done to avoid duplicates, clean list
        timestamp_day = datetime.now().strftime("%Y-%m-%d")
        done_entry = f"{matched_task} ({timestamp_day})"
        if done_entry not in dn:
            dn.append(done_entry)
        
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M")
        log_entry = f"{self.agent_id} - {timestamp} - SIGN OUT (Task: {matched_task} — COMPLETE)"
        logs.append(log_entry)
        
        # Save Kanban
        kanban_manager.write_kanban(ns, ip, dn, logs)
        
        # Cognitive SCCD decision for signing out:
        # Option 1: complete process (Kanban sign-out -> agent memory log -> restore domain)
        # Option 2: minimal process (Kanban sign-out -> restore domain)
        print(f"\n  {Colors.BOLD}[Cognitive Conductor] Evaluating task sign-out trajectories...{Colors.END}")
        trajectories = [
            ["sign_out_kanban", "log_agent_memory", "restore_domain"],
            ["sign_out_kanban", "restore_domain"]
        ]
        chosen = self.run_cognitive_decision(
            problem_statement=f"Operational Selection: Task Sign-Out for '{matched_task}'",
            trajectories=trajectories
        )
        print(f"  {Colors.GREEN}[Cognitive Conductor] Collapsed onto trajectory: {' -> '.join(chosen)}{Colors.END}")
        
        print(f"\n{Colors.GREEN}[Success] Signed out of task: '{matched_task}' — Completed!{Colors.END}")
        
        # Log to AgentMemory
        mem_str = f"Agent {self.agent_id} signed out of task: '{matched_task}' at {timestamp}. Status: COMPLETE."
        self.agentmemory.save(
            content=mem_str,
            title=f"Conductor Task Sign-Out: {matched_task[:30]}",
            concepts=["task-signout", "kanban", "complete", matched_task[:15].lower().replace(" ", "-")]
        )
        print(f"  {Colors.CYAN}--> Completion state logged to AgentMemory.{Colors.END}")

        # Transition back to root domain
        self.indexer.transition_domain(
            target_domain="System-Root",
            new_anchors={"agent_id": self.agent_id},
            tags={"#SYS", "#ROOT"},
            context="Task finished. System context restored to root."
        )
        print(f"  {Colors.CYAN}--> Domain restored to root. Task anchors snapshotted.{Colors.END}")

    def recall(self, query: str):
        print(f"\n{Colors.BOLD}Querying AgentMemory database for: '{query}'...{Colors.END}")
        results = self.agentmemory.search(query)
        if not results:
            print(f"  {Colors.YELLOW}No matching records found in standalone.json.{Colors.END}")
            return
        
        print_header("Recalled AgentMemory Insights")
        for i, res in enumerate(results):
            content = res.get("content", "")
            title = res.get("title", "")
            concepts = res.get("concepts", [])
            strength = res.get("strength", 7)
            print(f"  {Colors.GREEN}[Strength {strength}/10]{Colors.END} {Colors.BOLD}{title}{Colors.END}")
            print(f"     Observation: {content}")
            print(f"     Concepts: {', '.join(concepts)}")
            print("-" * 50)

    def save_memory(self, content: str):
        print(f"\n{Colors.BOLD}Saving fact to AgentMemory...{Colors.END}")
        success = self.agentmemory.save(
            content=content,
            title=f"Manual Fact: {content[:30]}",
            concepts=["manual-fact", "observation"]
        )
        if success:
            print(f"  {Colors.GREEN}[Success] Fact saved to AgentMemory standalone database.{Colors.END}")
        else:
            print(f"  {Colors.RED}[Failed] Could not save fact.{Colors.END}")

    def log_reasoning_pattern(self, problem_statement: str, action_pool: List[List[str]], simulations: List[Dict[str, Any]], choice_collapse: Dict[str, Any], decision_execution: Dict[str, Any]):
        """
        Logs complete cognitive trace to the local BoT dataset file (bot_dataset.jsonl).
        """
        dataset_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "bot_dataset.jsonl")
        
        try:
            entry = {
                "timestamp": datetime.now().isoformat(),
                "agent_id": self.agent_id,
                "active_domain": self.indexer.active_token.domain_name if self.indexer.active_token else "System-Root",
                "problem_statement": problem_statement,
                "state_anchors": self.indexer.active_token.state_anchors if self.indexer.active_token else {},
                "consciousness_simulation": {
                    "action_pool": action_pool,
                    "simulations": simulations
                },
                "choice_collapse": choice_collapse,
                "decision_execution": decision_execution
            }
            
            with open(dataset_path, "a", encoding="utf-8") as f:
                f.write(json.dumps(entry) + "\n")
            print(f"  {Colors.GREEN}[BoT Collector] Successfully appended reasoning trace to bot_dataset.jsonl{Colors.END}")
        except Exception as e:
            print(f"  {Colors.RED}[BoT Collector Error] Failed to log reasoning pattern: {e}{Colors.END}")

    def run_cognitive_decision(self, problem_statement: str, trajectories: List[List[str]]) -> List[str]:
        """
        Runs an internal SCCD choice collapse over the given trajectories,
        logs the cognitive trace to bot_dataset.jsonl, and returns the chosen trajectory.
        """
        ai_self = Self([Anchor(k, v) for k, v in self.indexer.active_token.state_anchors.items()])
        consciousness_engine = Consciousness(ai_self)
        
        env_state = {"system_load": 0.20, "network_latency_ms": 10.0}
        simulations = consciousness_engine.generate_simulations(trajectories, env_state)
        
        pruner = Choice(lambda_coef=1.2)
        collapsed_trajectory, start_entropy, probs, scores, winning_score = pruner.collapse(simulations)
        
        decision_engine = Decision(collapsed_trajectory)
        outcome = decision_engine.execute()
        
        choice_collapse_data = {
            "initial_shannon_entropy": start_entropy,
            "softmax_probabilities": probs,
            "selected_trajectory": collapsed_trajectory["trajectory"],
            "score": winning_score
        }
        
        self.log_reasoning_pattern(
            problem_statement=problem_statement,
            action_pool=trajectories,
            simulations=simulations,
            choice_collapse=choice_collapse_data,
            decision_execution=outcome
        )
        return collapsed_trajectory["trajectory"]

    def create_self(self, domain_name: str):
        """
        Creates and transitions into a specialized operational 'Self' container
        tailored directly to the target domain, preserving the previous state.
        """
        domain_clean = domain_name.strip().lower()
        
        # Define specialized domain registry
        domain_registry = {
            "kismet-finance": {
                "anchors": {
                    "notion_crm_db": "726bf4c7-4ce9-49f1-9b84-adaffa3769e3",
                    "dq_notion_db": "0761ca2fe7bf4613822a57d96625863c",
                    "3cx_endpoint": "test.pstn.twilio.com",
                    "voice_persona": "Gwilym Mc'Agentmouth"
                },
                "tags": {"#KISMET", "#CRM", "#3CX-VOIP", "#TASK"},
                "context": "Kismet Finance Group CRM and VoIP voice agent operational domain."
            },
            "gws-cli": {
                "anchors": {
                    "cli_version": "v0.22.3",
                    "workspace_dir": "C:\\Users\\kevin\\projects\\google-workspace-cli",
                    "auth_flow": "Device-flow OAuth"
                },
                "tags": {"#GWS-CLI", "#RUST", "#AUTOMATION", "#TASK"},
                "context": "Google Workspace API CLI development domain."
            },
            "goodai-voice": {
                "anchors": {
                    "brand_palette": "Midnight Signal",
                    "framework": "Next.js",
                    "voice_persona": "Gwilym Mc'Agentmouth"
                },
                "tags": {"#VOICE", "#NEXTJS", "#UI", "#TASK"},
                "context": "GoodAI Voice assistant and web product domain."
            }
        }
        
        if domain_clean in domain_registry:
            spec = domain_registry[domain_clean]
            target_domain = domain_name
            new_anchors = spec["anchors"]
            tags = spec["tags"]
            context = spec["context"]
        else:
            # Dynamic domain generation
            target_domain = f"Dynamic-Self-{domain_name}"
            new_anchors = {"agent_id": self.agent_id, "dynamic": True, "created_at": time.time()}
            tags = {f"#{domain_name.upper().replace(' ', '-')}", "#DYNAMIC"}
            context = f"Dynamic custom 'Self' container created for domain: {domain_name}."
            
        print(f"\n{Colors.BOLD}{Colors.GREEN}[Mind Palace] Spawning new specialized 'Self' for domain: {target_domain}...{Colors.END}")
        
        # Transition indexer domain
        self.indexer.transition_domain(
            target_domain=target_domain,
            new_anchors=new_anchors,
            tags=tags,
            context=context
        )
        print(f"  {Colors.CYAN}--> Operational 'Self' bounded. Anchors active: {list(new_anchors.keys())}{Colors.END}")
        
        # Log to AgentMemory
        self.agentmemory.save(
            content=f"Spanned specialized domain container 'Self' for: {target_domain}. Anchors and tags active.",
            title=f"Spawned Self: {target_domain}",
            concepts=["spawn-self", domain_clean]
        )

    def ground_self(self):
        """
        Recursive Council Grounding Routine.
        Wipes active context bloat, retrieves the nearest stable domain token
        using 4-Signal Relevance, and syncs facts back to the standalone DB.
        """
        print(f"\n{Colors.BOLD}{Colors.RED}[Grounding Runtime] Coherence failure detected! Initiating grounding routine...{Colors.END}")
        
        # 1. Archive current drifting state if active
        active = self.indexer.active_token
        if active:
            print(f"  {Colors.YELLOW}➔ Snapshotting drifting state: {active.domain_name} (#DRIFTED){Colors.END}")
            active.semantic_tags.add("#DRIFTED")
            self.indexer.snapshot_store.save_snapshot(active)
            
        # 2. Reset active token to a minimal stable state (System-Root)
        print(f"  {Colors.CYAN}➔ Clearing active context bloat. Restoring base anchors...{Colors.END}")
        initial_anchors = {
            "agent_id": self.agent_id,
            "workspace": os.path.dirname(os.path.abspath(__file__))
        }
        
        # 3. Pull nearest stable token via 4-Signal Relevance
        stable_token = self.indexer.snapshot_store.pull_memory("System-Root")
        if stable_token:
            print(f"  {Colors.GREEN}➔ Reconstituting nearest stable state: {stable_token.domain_name}{Colors.END}")
            self.indexer.restore_token(stable_token)
        else:
            print(f"  {Colors.YELLOW}➔ No historical stable snapshot found. Spawning base System-Root...{Colors.END}")
            self.indexer.active_token = SelfToken(
                domain_name="System-Root",
                state_anchors=initial_anchors,
                semantic_tags={"#SYS", "#ROOT", "#GROUNDED"},
                conversation_context="System grounded. Context bloat cleared."
            )
            
        # 4. Sync facts to AgentMemory standalone DB
        self.agentmemory.save(
            content="Conductor ran Grounding Runtime to resolve context drift and restore state coherence.",
            title="System Grounded",
            concepts=["grounding", "coherence-restored"]
        )
        print(f"  {Colors.GREEN}[Success] Grounding complete. Coherence restored!{Colors.END}")

    def run_sccd(self, trajectories_raw: List[str], problem_statement: str = "Manual SCCD command execution"):
        """
        Runs a mock sccd Consciousness predictive trajectory simulation, negentropic choice collapse, 
        and prints decision outcome.
        """
        print_header("SCCD Negentropic Collapse Run")
        # Instantiate SCCD engine
        ai_self = Self([Anchor(k, v) for k, v in self.indexer.active_token.state_anchors.items()])
        consciousness_engine = Consciousness(ai_self)
        
        # Turn inputs into paths
        action_pool = [t.strip().split("->") for t in trajectories_raw]
        print(f"  {Colors.BOLD}Simulating {len(action_pool)} action trajectories...{Colors.END}")
        
        env_state = {"system_load": 0.20, "network_latency_ms": 10.0}
        simulations = consciousness_engine.generate_simulations(action_pool, env_state)
        
        print("\n  Simulated Outcomes:")
        for idx, sim in enumerate(simulations):
            path_str = " -> ".join(sim['trajectory'])
            print(f"    Path {idx+1}: {Colors.CYAN}{path_str}{Colors.END}")
            print(f"      Information Decay Loss: {sim['simulated_loss']:.4f}")
            print(f"      Average Context Retention: {Colors.BOLD}{sim['average_retention']:.4f}{Colors.END}")

        pruner = Choice(lambda_coef=1.2)
        collapsed_trajectory, start_entropy, probs, scores, winning_score = pruner.collapse(simulations)
        
        print(f"\n  {Colors.BOLD}Negentropic Choice Collapse Phase:{Colors.END}")
        print(f"    Initial Choice Shannon Entropy: {start_entropy:.4f}")
        print(f"    Dirac Delta Selection Collapsed State: {Colors.GREEN}{collapsed_trajectory['trajectory']}{Colors.END}")
        print(f"    Average Path Retention: {collapsed_trajectory['average_retention']:.4f}")
        
        decision_engine = Decision(collapsed_trajectory)
        outcome = decision_engine.execute()
        print(f"\n  {Colors.BOLD}Decision Execution Matrix:{Colors.END}")
        print(f"    Status: {Colors.GREEN}{outcome['status'].upper()}{Colors.END}")
        print(f"    Executed Trajectory: {Colors.CYAN}{' -> '.join(outcome['target_trajectory'])}{Colors.END}")
        print(f"    Retention Level Achieved: {outcome['achieved_retention']:.4f}")

        # Capture choice and decision telemetry for BoT logging
        choice_collapse_data = {
            "initial_shannon_entropy": start_entropy,
            "softmax_probabilities": probs,
            "selected_trajectory": collapsed_trajectory["trajectory"],
            "score": winning_score
        }
        
        self.log_reasoning_pattern(
            problem_statement=problem_statement,
            action_pool=action_pool,
            simulations=simulations,
            choice_collapse=choice_collapse_data,
            decision_execution=outcome
        )

# --- Interactive Terminal Conductor ---
def interactive_shell():
    conductor = SystemConductor()
    print_header("Straw Hat & SCCD Conductor v3")
    print(f"Type '{Colors.BOLD}help{Colors.END}' to list active controls. Running in wave environment.")
    
    while True:
        try:
            cmd_line = input(f"\n{Colors.BOLD}{Colors.CYAN}Antigravity-v3 > {Colors.END}").strip()
            if not cmd_line:
                continue
            
            # Support both "cmd arg" and "cmd(arg)" syntaxes (like pull:memory(tag))
            match = re.match(r"^([a-zA-Z0-9_:-]+)\((.*)\)$", cmd_line)
            if match:
                cmd = match.group(1).lower()
                args = match.group(2).strip()
            else:
                parts = cmd_line.split(" ", 1)
                cmd = parts[0].lower()
                args = parts[1] if len(parts) > 1 else ""
                
            if cmd in ("exit", "quit", "q"):
                print(f"{Colors.GREEN}Preserving snapshots. Logging exit to system core. Goodbye.{Colors.END}")
                break
                
            elif cmd == "help":
                print(f"  {Colors.BOLD}status{Colors.END}                 - Displays current agent tags, anchors, and lane occupancy.")
                print(f"  {Colors.BOLD}tasks{Colors.END}                  - Lists all tasks from your KANBAN.md file.")
                print(f"  {Colors.BOLD}signin <query>{Colors.END}         - Signs in to a task, transitions isolation domain, and logs start to Mem0.")
                print(f"  {Colors.BOLD}signout <query>{Colors.END}        - Signs out of a task, updates Kanban to Done, and logs completion to Mem0.")
                print(f"  {Colors.BOLD}recall <text>{Colors.END}          - Conducts semantic memory queries across the Mem0 database.")
                print(f"  {Colors.BOLD}save <fact>{Colors.END}            - Manually saves a new observation or fact to Mem0 database.")
                print(f"  {Colors.BOLD}sccd <paths>{Colors.END}           - Executes negentropic collapse over actions (e.g. 'read->write, read->verify->write').")
                print(f"  {Colors.BOLD}transition <name>{Colors.END}      - Manually transitions state isolation domain boundaries.")
                print(f"  {Colors.BOLD}restore <kw>{Colors.END}           - Restores historical state via keywords.")
                print(f"  {Colors.BOLD}clear{Colors.END}                  - Clears the terminal output screen.")
                
            elif cmd == "status":
                conductor.print_status()
                
            elif cmd == "tasks":
                ns, ip, dn, _ = kanban_manager.read_kanban()
                print_header("Good AI KANBAN Board")
                print(f"{Colors.BOLD}{Colors.YELLOW} [NOT STARTED]{Colors.END}")
                for t in ns:
                    print(f"   [ ] {t}")
                print(f"\n{Colors.BOLD}{Colors.CYAN} [IN PROGRESS]{Colors.END}")
                for t in ip:
                    print(f"   [/] {t}")
                print(f"\n{Colors.BOLD}{Colors.GREEN} [DONE]{Colors.END}")
                for t in dn:
                    print(f"   [x] {t}")
                    
            elif cmd == "signin":
                if not args:
                    print(f"{Colors.RED}Specify task search query, e.g.: signin n8n{Colors.END}")
                else:
                    conductor.sign_in(args)
                    
            elif cmd == "signout":
                if not args:
                    print(f"{Colors.RED}Specify task search query, e.g.: signout n8n{Colors.END}")
                else:
                    conductor.sign_out(args)
                    
            elif cmd == "recall":
                if not args:
                    print(f"{Colors.RED}Specify query search string.{Colors.END}")
                else:
                    conductor.recall(args)
                    
            elif cmd == "save":
                if not args:
                    print(f"{Colors.RED}Specify text observation content to save.{Colors.END}")
                else:
                    conductor.save_memory(args)
                    
            elif cmd == "sccd":
                if not args:
                    print(f"{Colors.RED}Specify comma-separated execution paths (e.g. sccd path1->path2, path3->path4->path5){Colors.END}")
                else:
                    paths = args.split(",")
                    conductor.run_sccd(paths)
                    
            elif cmd == "transition":
                if not args:
                    print(f"{Colors.RED}Specify target domain name.{Colors.END}")
                else:
                    conductor.indexer.transition_domain(
                        target_domain=args,
                        new_anchors={"manual": True},
                        tags={"#MANUAL"},
                        context="Manual domain boundary transition."
                    )
                    
            elif cmd == "ground:self":
                conductor.ground_self()
                
            elif cmd == "create:self":
                if not args:
                    print(f"{Colors.RED}Specify domain name, e.g. create:self(gws-cli){Colors.END}")
                else:
                    conductor.create_self(args)
                    
            elif cmd in ("pull:memory", "restore"):
                if not args:
                    print(f"{Colors.RED}Specify tag or keyword to pull memory, e.g. pull:memory(tag){Colors.END}")
                else:
                    token = conductor.indexer.snapshot_store.pull_memory(args, conductor.indexer.active_token)
                    if token:
                        conductor.indexer.restore_token(token)
                    else:
                        print(f"{Colors.YELLOW}No state snapshot matched the tag '{args}' in the mind palace.{Colors.END}")
                        
            elif cmd == "create:flag":
                if not args:
                    print(f"{Colors.RED}Specify flag name, e.g. create:flag(flag_name){Colors.END}")
                else:
                    flag = args if args.startswith("#") else f"#{args}"
                    if conductor.indexer.active_token:
                        conductor.indexer.active_token.semantic_tags.add(flag)
                        print(f"  {Colors.GREEN}[Mind Palace] Active state successfully flagged with: {Colors.BOLD}{flag}{Colors.END}")
                        # Also log to AgentMemory
                        conductor.agentmemory.save(
                            content=f"Active state flagged with: {flag} under domain: {conductor.indexer.active_token.domain_name}",
                            title=f"State Flag: {flag}",
                            concepts=["state-flag", flag.strip("#").lower()]
                        )
                    else:
                        print(f"{Colors.RED}No active token to flag.{Colors.END}")

            elif cmd == "consolidate:flags":
                print_header("Recursive Council Flag Consolidation")
                active = conductor.indexer.active_token
                if not active:
                    print(f"{Colors.RED}No active token to consolidate.{Colors.END}")
                else:
                    # Scan through active tags and historical snapshot tags to find semantic overlaps
                    all_snapshots = conductor.indexer.snapshot_store.snapshots
                    active_tags = active.semantic_tags
                    
                    print(f"  {Colors.BOLD}Active Flags in Focus:{Colors.END} {active_tags}")
                    if len(active_tags) <= 1:
                        print(f"  {Colors.YELLOW}[Consolidation] Flags are already compact. No consolidation required.{Colors.END}")
                    else:
                        # Simple consolidation: merge overlapping or similar tags to prevent state drift
                        tag_list = list(active_tags)
                        consolidated = set()
                        pruned = []
                        for tag in tag_list:
                            # If a similar prefix/suffix tag exists, consolidate them
                            clean_tag = tag.strip("#").lower()
                            matched = False
                            for existing in consolidated:
                                if clean_tag in existing.lower() or existing.lower() in clean_tag:
                                    pruned.append(tag)
                                    matched = True
                                    break
                            if not matched:
                                consolidated.add(tag)
                        
                        active.semantic_tags = consolidated
                        print(f"  {Colors.GREEN}➔ Consolidating tags:{Colors.END} {tag_list} ➔ {Colors.BOLD}{consolidated}{Colors.END}")
                        print(f"  {Colors.CYAN}➔ Pruned tags (removed drift):{Colors.END} {pruned}")
                        
                        # Log to AgentMemory
                        conductor.agentmemory.save(
                            content=f"Recursive Council consolidated active flags to: {consolidated}. Pruned: {pruned}",
                            title="Flags Consolidated",
                            concepts=["flags-consolidation", "recursive-council"]
                        )
                        
            elif cmd == "lexicon":
                print_header("Cognitive Lexicon: Active Symbols")
                active = conductor.indexer.active_token
                if not active:
                    print(f"{Colors.RED}No active state exists. Lexicon empty.{Colors.END}")
                else:
                    # Renders active cognitive symbols and state-dependent retrieval cues
                    print(f"  {Colors.BOLD}Active Domain Key:{Colors.END} {Colors.GREEN}{active.domain_name}{Colors.END}")
                    print(f"  {Colors.BOLD}State-Dependent Tags:{Colors.END} {Colors.CYAN}{', '.join(active.semantic_tags)}{Colors.END}")
                    print(f"  {Colors.BOLD}Active Retrieval Anchors:{Colors.END}")
                    for k, v in active.state_anchors.items():
                        print(f"    - {k} ➔ {v}")
                    print(f"  {Colors.BOLD}Attention Payload (Context):{Colors.END} \"{active.conversation_context}\"")
                    
                    # Graph-thinking community density stats
                    print(f"\n  {Colors.BOLD}[Cohesion Index]{Colors.END}")
                    tag_count = len(active.semantic_tags)
                    anchor_count = len(active.state_anchors)
                    cohesion_score = (tag_count * 0.4) + (anchor_count * 0.3)
                    print(f"    - Topology Cohesion: {cohesion_score:.2f} (Density: {'HIGH' if cohesion_score > 2.0 else 'OPTIMAL'})")
                        
            elif cmd == "inspect:state":
                print_header("Inspect Mind Palace State")
                active = conductor.indexer.active_token
                print(f"  {Colors.BOLD}Active Domain:{Colors.END} {Colors.GREEN}{active.domain_name if active else 'None'}{Colors.END}")
                if active:
                    print(f"  {Colors.BOLD}Active Tags:{Colors.END} {Colors.CYAN}{', '.join(active.semantic_tags)}{Colors.END}")
                    print(f"  {Colors.BOLD}Active Anchors (State Matrix):{Colors.END}")
                    for k, v in active.state_anchors.items():
                        print(f"    - {Colors.YELLOW}{k}{Colors.END}: {v}")
                    print(f"  {Colors.BOLD}Domain Context:{Colors.END} \"{active.conversation_context}\"")
                
                print(f"\n  {Colors.BOLD}Time-Travel Snapshot Store ({len(conductor.indexer.snapshot_store.snapshots)} in memory):{Colors.END}")
                for idx, snap in enumerate(conductor.indexer.snapshot_store.snapshots):
                    print(f"    [{idx}] {Colors.CYAN}{snap.domain_name}{Colors.END} (Tags: {snap.semantic_tags})")
                
                print(f"\n  {Colors.BOLD}Operational Transitions Count:{Colors.END} {len(conductor.indexer.transition_history)}")
                    
            elif cmd == "clear":
                os.system('cls' if os.name == 'nt' else 'clear')
                
            else:
                print(f"{Colors.RED}Unknown command '{cmd}'. Type 'help' to see controls.{Colors.END}")
                
        except KeyboardInterrupt:
            print("\nInterrupt caught. Preserving snapshot state. Type exit or q to leave.")
        except Exception as e:
            print(f"{Colors.RED}[Conductor Panic] Error during execution loop: {e}{Colors.END}")

if __name__ == "__main__":
    if len(sys.argv) > 1:
        # CLI direct run
        args = sys.argv[1:]
        cmd = args[0].lower()
        
        conductor = SystemConductor()
        if cmd == "status":
            conductor.print_status()
        elif cmd == "tasks":
            ns, ip, dn, _ = kanban_manager.read_kanban()
            for t in ns:
                print(f"[ ] {t}")
            for t in ip:
                print(f"[/] {t}")
            for t in dn:
                print(f"[x] {t}")
        elif cmd == "signin" and len(args) > 1:
            conductor.sign_in(" ".join(args[1:]))
        elif cmd == "signout" and len(args) > 1:
            conductor.sign_out(" ".join(args[1:]))
        elif cmd == "recall" and len(args) > 1:
            conductor.recall(" ".join(args[1:]))
        elif cmd == "save" and len(args) > 1:
            conductor.save_memory(" ".join(args[1:]))
        elif cmd == "sccd" and len(args) > 1:
            conductor.run_sccd(args[1].split(","))
        elif cmd == "ground:self":
            conductor.ground_self()
        elif cmd == "create:self" and len(args) > 1:
            conductor.create_self(" ".join(args[1:]))
        elif cmd in ("pull:memory", "restore") and len(args) > 1:
            token = conductor.indexer.snapshot_store.pull_memory(" ".join(args[1:]), conductor.indexer.active_token)
            if token:
                conductor.indexer.restore_token(token)
            else:
                print(f"No matching state found for query: {' '.join(args[1:])}")
        elif cmd == "create:flag" and len(args) > 1:
            flag = args[1]
            flag = flag if flag.startswith("#") else f"#{flag}"
            if conductor.indexer.active_token:
                conductor.indexer.active_token.semantic_tags.add(flag)
                print(f"[Mind Palace] Active state successfully flagged with: {flag}")
            else:
                print("No active token to flag.")
        elif cmd == "consolidate:flags":
            if conductor.indexer.active_token:
                tag_list = list(conductor.indexer.active_token.semantic_tags)
                consolidated = set()
                pruned = []
                for tag in tag_list:
                    clean_tag = tag.strip("#").lower()
                    matched = False
                    for existing in consolidated:
                        if clean_tag in existing.lower() or existing.lower() in clean_tag:
                            pruned.append(tag)
                            matched = True
                            break
                    if not matched:
                        consolidated.add(tag)
                conductor.indexer.active_token.semantic_tags = consolidated
                print(f"[Consolidation Complete] Active Flags: {consolidated}")
                print(f"Pruned Drift: {pruned}")
            else:
                print("No active token to consolidate.")
        elif cmd == "lexicon":
            if conductor.indexer.active_token:
                print(f"Domain Key: {conductor.indexer.active_token.domain_name}")
                print(f"Active Tags: {', '.join(conductor.indexer.active_token.semantic_tags)}")
                print(f"Active Anchors: {list(conductor.indexer.active_token.state_anchors.keys())}")
            else:
                print("No active state. Lexicon empty.")
        elif cmd == "inspect:state":
            print(f"Active Domain: {conductor.indexer.active_token.domain_name if conductor.indexer.active_token else 'None'}")
            if conductor.indexer.active_token:
                print(f"Active Tags: {', '.join(conductor.indexer.active_token.semantic_tags)}")
                print(f"Active Anchors: {list(conductor.indexer.active_token.state_anchors.keys())}")
                print(f"Context: \"{conductor.indexer.active_token.conversation_context}\"")
        else:
            print(f"Unknown arguments or missing query. Usage: python conductor.py [status|tasks|signin|signout|recall|save|sccd|pull:memory|create:flag|create:self|consolidate:flags|lexicon|inspect:state] <query>")
    else:
        interactive_shell()
