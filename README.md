# Meridian AI Procurement Platform

Welcome to the Meridian project repository. Meridian is an AI-powered procurement analyst platform utilizing the "One Brain" architecture (Postgres monolith, pgvector, and unified risk signals).

## 🚀 Team Setup & Workflow

This project is built by a 4-member team. To prevent merge conflicts and maintain a clean history, we use a **Fork and Pull Request** workflow.

### 1. Setup Your Local Environment
1. **Fork the repository**: Click the "Fork" button at the top right of this repository to create a copy in your own GitHub account.
2. **Clone your fork**:
   ```bash
   git clone https://github.com/YOUR_USERNAME/Meridian.git
   cd Meridian
   ```
3. **Add the upstream remote** (so you can sync with the main repo):
   ```bash
   git remote add upstream https://github.com/ORIGINAL_OWNER/Meridian.git
   ```

### 2. Development Workflow
1. **Sync your fork** with the latest upstream `dev` branch before starting new work:
   ```bash
   git checkout dev
   git fetch upstream
   git merge upstream/dev
   ```
2. **Commit your changes** directly to your fork's `dev` branch using [Conventional Commits](https://www.conventionalcommits.org/) (e.g., `feat: setup users table`).
3. **Push to your fork**:
   ```bash
   git push origin dev
   ```
4. **Open a Pull Request (PR)** from your fork's `dev` branch to the upstream repository's `dev` branch. Ensure the PR title is descriptive and links to the relevant ticket. Do NOT PR directly to `master`.

> ⚠️ **CRITICAL RULES FOR TEAM MEMBERS:**
> - **NO FORCE PUSHING:** Never run `git push -f` or `git push --force`. If you have merge conflicts, resolve them locally by pulling `upstream/dev` and merging manually.
> - **MANUAL PUSH & PR ONLY:** Do not use AI coding agents to automatically push code to GitHub or create PRs on your behalf. You must manually review your code, push to your respective fork, and open the Pull Request yourself.

---

## 📅 Project Phases & Execution Plan

We are executing this project in a strict 3-week timeline, organized into the following phases. Ensure your tickets align with the current phase before starting.

*See [`docs/01_dependency_graph_and_phases.md`](docs/01_dependency_graph_and_phases.md) for full details.*

### Week 1: Foundation & Risk Scoring
- **Phase 1a: Pipeline Foundation (Days 1–3)**
  - Postgres schema with pgvector.
  - Document upload and extraction pipeline.
  - Clause segmentation.
- **Phase 1b: Risk Scoring + Knowledge Store (Days 4–5)**
  - LLM risk classification of clauses (Gemini 2.5 Flash).
  - Populating `risk_signals` and clause embeddings.

### Week 2: Engines & Voice Foundation
- **Phase 2a: Core Engines (Days 6–8)**
  - Ghost PO Engine (rule-weighted PO scoring).
  - Vendor Scoring Engine (LLM grading).
- **Phase 2b: Counterfactuals + Voice Foundation (Days 9–10)**
  - Counterfactual computing ("what changes the ranking?").
  - Voice pipeline core (Google STT/TTS integration).

### Week 3: Demo Assembly & Hardening
- **Phase 3a: Demo Features + Polish (Days 11–14)**
  - Negotiation Simulator.
  - Dashboard voice briefing.
  - Collusion graph and audit trails.
  - `demo_reset.py` automation.
- **Phase 3b: Hardening + Rehearsal (Days 15–17)**
  - Bug fixes, demo caching, UX polish.
  - Full timed walkthroughs.

---

## 📚 Engineering Handbook
The complete set of design and engineering documents are located in the `docs/` folder. Treat these as the single source of truth.

- [01 Dependency Graph + Phase Plan](docs/01_dependency_graph_and_phases.md)
- [02 Ticket Breakdown](docs/02_ticket_breakdown.md)
- [03 Rehearsal Schedule + Cut-Lines](docs/03_rehearsal_cutlines_flags.md)
- [04 System Architecture](docs/04_system_architecture.md)
- [05 Database Design](docs/05_database_design.md)
- [06 API Specification](docs/06_api_specification.md)
- [07 UI/UX Design](docs/07_ui_ux_design.md)
- [08 Design System](docs/08_design_system.md)
- [09 Voice Experience](docs/09_voice_experience.md)
- [10 Prompt Library](docs/10_prompt_library.md)
- [11 Datasets](docs/11_datasets.md)
- [12 Repo Structure](docs/12_repo_structure.md)
- [13 Testing Strategy](docs/13_testing_strategy.md)
- [14 Deployment and Review](docs/14_deployment_and_review.md)
- [Meridian Blueprint](docs/meridian-blueprint.md)
