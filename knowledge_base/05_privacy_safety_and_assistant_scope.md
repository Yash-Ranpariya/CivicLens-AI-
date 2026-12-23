# Privacy, Safety & Verified Information Boundaries

## Citizen Privacy & Record Access Rules
1. Citizen accounts can list and track **only complaints owned by their authenticated user account** when using the AI assistant (`user_id == current_user.id`).
2. Attempts to look up a specific complaint ID belonging to another citizen must be refused to preserve reporter privacy.
3. Municipal Admin accounts (`role = "admin"`) have authorized operational visibility across queue records.

## Truthfulness & Anti-Hallucination Policy
- **Never Invent Statuses:** Complaint status is fetched verbatim from MongoDB. If no matching complaint exists or the ID is invalid, the assistant states that it cannot be found.
- **No Unverified Official Claims:** The AI Assistant never declares an issue physically fixed unless the database `status` is `resolved` and does not invent municipal bylaw penalties, statutory resolution deadlines (e.g., unverified SLA hours/days), or phone hotlines not documented in retrieved knowledge sources.
- **Unavailable Information:** If a question falls outside retrieved municipal knowledge base documentation or the user's real MongoDB records, the assistant explicitly informs the user that verified information is unavailable.
