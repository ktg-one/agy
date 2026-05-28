import time
from typing import List, Dict, Any, Set

class SelfToken:
    """
    An ephemeral boundary token defining the active operational domain.
    When a domain transition occurs, the old SelfToken is dropped, clearing
    all non-transferable anchors to maintain minimal context weight.
    """
    def __init__(self, domain_name: str, state_anchors: Dict[str, Any], semantic_tags: Set[str], conversation_context: str):
        self.domain_name = domain_name
        self.state_anchors = state_anchors
        self.semantic_tags = semantic_tags
        self.conversation_context = conversation_context  # The semantic memory payload
        self.created_at = time.time()

    def __repr__(self) -> str:
        return f"SelfToken(domain={self.domain_name}, tags={self.semantic_tags}, anchors={list(self.state_anchors.keys())})"


class StateSnapshotStore:
    """
    The Time-Travel Debugger & State Restorer.
    Stores lightweight, compressed domain snapshots and reconstitutes the
    exact historical SelfToken upon receiving a semantic keyword or tag query.
    """
    def __init__(self):
        self.snapshots: List[SelfToken] = []

    def save_snapshot(self, token: SelfToken):
        """
        Compresses and registers the active SelfToken before it is dropped.
        """
        self.snapshots.append(token)

    def pull_memory(self, query_keyword: str, active_token: SelfToken = None) -> SelfToken:
        """
        Uses the SOTA 4-Signal Relevance Model to score and rank historical SelfTokens.
        Relevance Score = (Direct Link * 3.0) + (Tag Overlap * 4.0) + (Common Neighbors * 1.5) + (Type Affinity * 1.0)
        """
        query_clean = query_keyword.lower()
        scored_snapshots = []
        
        # Precompute tag frequency across all snapshots for Adamic-Adar calculation
        tag_degrees = {}
        for token in self.snapshots:
            for tag in token.semantic_tags:
                tag_degrees[tag] = tag_degrees.get(tag, 0) + 1
        
        for token in self.snapshots:
            score = 0.0
            
            # --- 1. Direct Link Signal (x3.0) ---
            # If the query is an exact match for the domain name or tag
            if query_clean == token.domain_name.lower():
                score += 3.0 * 3.0
            elif any(query_clean == tag.lower().strip("#") for tag in token.semantic_tags):
                score += 3.0 * 2.0
            elif query_clean in token.domain_name.lower() or query_clean in token.conversation_context.lower():
                score += 3.0 * 1.0
                
            # --- 2. Source / Tag Overlap Signal (x4.0) ---
            if active_token:
                shared_tags = token.semantic_tags.intersection(active_token.semantic_tags)
                score += len(shared_tags) * 4.0
                
            # --- 3. Adamic-Adar Common Neighbor Signal (x1.5) ---
            if active_token:
                shared_tags = token.semantic_tags.intersection(active_token.semantic_tags)
                for tag in shared_tags:
                    degree = tag_degrees.get(tag, 1)
                    import math
                    # Avoid log(1) division by zero by using log(1 + degree)
                    score += (1.5 / math.log(1 + degree))
                    
            # --- 4. Type Affinity Signal (x1.0) ---
            if active_token:
                # Bonus if both are tasks or both are system-level
                is_active_task = any(tag.lower() == "#task" for tag in active_token.semantic_tags)
                is_token_task = any(tag.lower() == "#task" for tag in token.semantic_tags)
                if is_active_task == is_token_task:
                    score += 1.0
                    
            if score > 0:
                scored_snapshots.append((token, score))
                
        if not scored_snapshots:
            return None
            
        # Sort by score descending and return the top matching SelfToken
        scored_snapshots.sort(key=lambda x: x[1], reverse=True)
        print(f"  [4-Signal Mind Palace] Top match: {scored_snapshots[0][0].domain_name} (Relevance Score: {scored_snapshots[0][1]:.2f})")
        return scored_snapshots[0][0]


class StateIndexer:
    """
    State manager executing domain transitions and managing the Snapshot Store.
    """
    def __init__(self):
        self.active_token: SelfToken = None
        self.snapshot_store = StateSnapshotStore()
        self.transition_history: List[str] = []

    def transition_domain(self, target_domain: str, new_anchors: Dict[str, Any], tags: Set[str], context: str) -> SelfToken:
        """
        Saves a snapshot of the current SelfToken, drops it, and instantiates
        a new isolated SelfToken for the target domain.
        """
        if self.active_token:
            print(f"  --> [State Preservation] Saving snapshot of: {self.active_token.domain_name}")
            self.snapshot_store.save_snapshot(self.active_token)
            old_domain = self.active_token.domain_name
        else:
            old_domain = "NONE"

        self.active_token = SelfToken(target_domain, new_anchors, tags, context)
        self.transition_history.append(f"{old_domain} -> {target_domain}")
        return self.active_token

    def restore_token(self, historical_token: SelfToken):
        """
        Hot-reloads a historical SelfToken, wiping the active state and 
        reconstituting the operational environment of that specific epoch.
        """
        if not historical_token:
            print("  [Error] No matching historical state found.")
            return

        print(f"\n[RECONSTITUTION EVENT] Hot-reloading state snapshot for: {historical_token.domain_name}")
        
        # Preserve active token if exists
        if self.active_token:
            self.snapshot_store.save_snapshot(self.active_token)

        self.active_token = historical_token
        self.transition_history.append(f"RESTORED -> {historical_token.domain_name}")


# --- Running Demonstrative Simulation ---
if __name__ == "__main__":
    print("--- SCCD State Reconstitution & Memory Pull Demonstration ---")
    
    # AI State Registry
    GLOBAL_STATE_REGISTRY = {
        "#FINANCE-AP": {
            "drive_parent_folder_id": "drv_finance_998",
            "sheet_log_id": "sht_ledger_001",
            "required_api_scopes": ["gmail.readonly", "drive.file", "sheets"]
        },
        "#DEV-COMPILATION": {
            "workspace_dir": "C:\\Users\\kevin\\projects\\google-workspace-cli",
            "compiler_flags": ["--all-targets"],
            "keyring_backend": "file"
        }
    }

    indexer = StateIndexer()

    # --- Epoch 1: Finance Run ---
    print("\n[Epoch 1] Initializing Finance Domain")
    finance_anchors = GLOBAL_STATE_REGISTRY["#FINANCE-AP"]
    indexer.transition_domain(
        target_domain="Finance-Accounts-Payable",
        new_anchors=finance_anchors,
        tags={"#FINANCE-AP", "#PerthSME", "#Bookkeeping"},
        context="Discussing Perth SME invoice uploads, handling standard Base64url safe attachment decoding, and updating sheets."
    )
    print(f"  Active Token: {indexer.active_token}")

    # --- Epoch 2: Code Compilation Run (Dropping Epoch 1) ---
    print("\n[Epoch 2] Transitioning to Dev Compilation")
    dev_anchors = GLOBAL_STATE_REGISTRY["#DEV-COMPILATION"]
    indexer.transition_domain(
        target_domain="Developer-Cargo-Build",
        new_anchors=dev_anchors,
        tags={"#DEV-COMPILATION", "#Rust", "#KeyringFix"},
        context="Fixing Windows keyring issues and resolving test failures in auth.rs for adc_well_known_path."
    )
    print(f"  Active Token: {indexer.active_token}")

    # --- Epoch 3: The State Reconstitution (Memory Pull) ---
    # The human doesn't remember the exact domain or context parameters, 
    # but remembers a random keyword: "Base64url".
    query = "Base64url"
    print(f"\n[Epoch 3] Human triggers memory pull: pull:memory('{query}')")
    
    matched_state = indexer.snapshot_store.pull_memory(query, indexer.active_token)
    
    if matched_state:
        print(f"  --> Found Match: {matched_state}")
        # Hot-reload the state!
        indexer.restore_token(matched_state)
        print(f"  Reconstituted Anchors in Context: {indexer.active_token.state_anchors}")
        print(f"  Reconstituted Conversation Context: \"{indexer.active_token.conversation_context}\"")
    else:
        print("  No state matched.")

    # Print Full Transition Path
    print("\nOperational State History:")
    for step, route in enumerate(indexer.transition_history):
        print(f"  Step {step + 1}: {route}")
