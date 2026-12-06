# Contextual Memory (`backend/argus/services/contextual_memory_service.py`)

Project-scoped chronological memory derived from persisted `observations` and `inspections` tables. Distinguishes historical `last_reported_location` from guaranteed current physical location, detects equipment movement across observations, and surfaces unresolved discrepancies.
