# ARGUS System Architecture Diagrams

## A. Overall ARGUS Architecture
```mermaid
flowchart LR
  UI["React 19 + TS SPA (12 Routes)"] --> API["FastAPI HTTP (/api/v1)"]
  MCPClient["External MCP Client (Amber / Judge)"] --> MCP["ARGUS MCP Server (20 Tools, stdio)"]
  API --> Services["Shared Service Layer"]
  MCP --> Services
  Services --> Perception["Multimodal Perception & Fusion"]
  Services --> Graph["NetworkX Evidence Graph"]
  Services --> Engine["Deterministic Reasoning Engine"]
  Services --> DB["SQLite WAL + Evidence Storage"]
  Services --> Provider["ProjectContextProvider (Local JSON / Future Amber Adapter)"]
```

## B. Multimodal Perception & Evidence Fusion
```mermaid
flowchart TD
  Img["Raw Image Upload (PNG/JPEG/WebP)"] --> Val["Ingestion Validator (MIME, Size, Bomb Guard, EXIF Strip)"]
  Val --> Qual["Quality Check (Blur / Resolution) + Enhanced Copy"]
  Qual --> QR["OpenCV QR Marker Decoder"]
  Qual --> OCR["Tesseract 5.5.0 Local OCR"]
  Qual --> Gem["Optional Gemini 2.5 Flash Vision"]
  QR --> Norm["Unit & Identifier Normalizer"]
  OCR --> Norm
  Gem --> Norm
  Norm --> Fusion["Evidence Fusion (Corroboration & Conflict Detection)"]
```

## C. Construction Evidence Graph
```mermaid
flowchart LR
  Proj["Project"] --> Loc["SiteLocation (Floor / Room / Zone / QR)"]
  Proj --> Asset["EquipmentAsset (Tag / Model / Serial)"]
  Asset --> Spec["EquipmentSpecification"]
  Asset --> PO["PurchaseOrder & Line"]
  PO --> Del["DeliveryRecord"]
  Asset --> Doc["Controlled Document & Revisions"]
  Asset --> Act["ScheduleActivity"]
  Act -->|DEPENDS_ON_ACTIVITY| Act2["Downstream ScheduleActivity"]
```

## D. Deterministic Contextual Reasoning
```mermaid
flowchart TD
  Obs["Fused PerceptionResult"] --> Ent["Entity Resolution (Tag/Serial/Model, No Location Leakage)"]
  Ent --> Ctx["Focused Context Retrieval"]
  Ctx --> DocAuth["Document Authority (IFC vs Draft)"]
  Ctx --> Spec["Specification Verifier (Units & Tolerance)"]
  Ctx --> Spatial["Spatial & Temporal Verifier (Intent-Aware)"]
  Ctx --> Deliv["Delivery Reconciliation"]
  Ctx --> Sched["Schedule Impact DAG"]
  DocAuth --> Gates["Decision Gates & Mandatory Abstention"]
  Spec --> Gates
  Spatial --> Gates
  Deliv --> Gates
  Sched --> Gates
```

## E. Adaptive Investigation State Machine
```mermaid
stateDiagram-v2
  [*] --> CREATED
  CREATED --> ANALYZING_OBSERVATION
  ANALYZING_OBSERVATION --> RETRIEVING_CONTEXT
  RETRIEVING_CONTEXT --> RESOLVING_IDENTITY
  RESOLVING_IDENTITY --> VERIFYING_REQUIREMENTS
  VERIFYING_REQUIREMENTS --> ANALYZING_IMPACT
  ANALYZING_IMPACT --> COMPLETED
  ANALYZING_IMPACT --> AWAITING_EVIDENCE: Missing Critical Info
  ANALYZING_IMPACT --> AWAITING_HUMAN_REVIEW: Conflict / Unapproved Doc / Budget
  AWAITING_EVIDENCE --> ANALYZING_OBSERVATION: Resume with New Evidence
```

## F. MCP Integration Boundary
```mermaid
sequenceDiagram
  participant Client as External MCP Client
  participant Server as argus.mcp.server (stdio)
  participant Agent as InvestigationService
  Client->>Server: list_tools() -> 20 tools
  Client->>Server: start_investigation(project_id, intent, image_paths)
  Server->>Agent: execute state machine
  Agent-->>Server: AgentRunRecord (AWAITING_EVIDENCE + EvidenceRequests)
  Server-->>Client: structured JSON result
```

## G. Evidence Acquisition & Resumption
```mermaid
flowchart LR
  P1["Pass 1: Partial Photo"] --> Pause["AWAITING_EVIDENCE (Request: model_number / location_marker)"]
  Pause --> P2["Pass 2: Supplemental Photo / QR"]
  P2 --> Resume["resume_investigation(run_id)"]
  Resume --> Fuse["Cross-Observation Evidence Fusion"]
  Fuse --> V2["Updated InspectionResult (version=2)"]
```
