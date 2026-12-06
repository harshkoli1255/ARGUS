# Customer Value Summary — ARGUS

## 1. Target Customer & Operational Problem
- **Target Customer:** MEP project engineers, commissioning managers, and field superintendents on commercial/data-center/healthcare construction projects (e.g., Kaya AI Amber ecosystem users).
- **Problem:** Project records (specs, IFC drawings, POs, schedules) live in digital systems while physical equipment arrives and gets staged/installed across complex multi-floor sites. Disconnected records lead to wrong-zone placement, outdated revision usage, or out-of-sequence installation.

## 2. How ARGUS Delivers Practical Value
1. **Pre-Installation Discrepancy Detection:** Catches model, voltage/unit, location, delivery-quantity, and unapproved-revision discrepancies *before* physical bolting/energizing.
2. **Adaptive Evidence Acquisition:** Instead of guessing on blurry or partial photos, ARGUS requests the exact missing attribute or QR marker (`AWAITING_EVIDENCE`) and resumes seamlessly once captured.
3. **Schedule Dependency Exposure:** Traverses the CPM DAG (`NetworkX`) to show directly and transitively exposed downstream activities (`ACT-*`).
4. **Measured Execution Speed:** Local deterministic inspection executes in **`176.88 ms – 480.91 ms`** (`0.158 ms – 0.919 ms` reasoning alone); full hybrid Gemini Vision + agent orchestration runs in **`3.54 s – 16.19 s`**.

> *Note: No external customer study, financial savings, or manual timing benchmark has been conducted; business impact statements beyond measured latencies and benchmark accuracy are hypothetical.*
