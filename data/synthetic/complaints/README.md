# Synthetic Complaints Directory

This directory is reserved strictly for **explicitly labeled synthetic complaint records** (e.g., simulated English / Hindi / Marathi / Hinglish Pune civic complaint texts for unit testing or NLP robustness).

## Rules
- Every record MUST include `"is_synthetic": true` (or `is_synthetic=true` in CSV).
- Synthetic records MUST NEVER be mixed into `data/custom/complaints/` or reported as real-world citizen reports.
- Keep synthetic data clearly separated during evaluation so test metrics reflect real-world performance.
