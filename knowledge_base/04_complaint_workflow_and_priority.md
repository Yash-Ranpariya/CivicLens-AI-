# Complaint Submission Lifecycle & Priority Scoring

## End-to-End Submission Steps
1. **Register or Sign In:** Citizens authenticate via JWT (`/api/auth/register` or `/api/auth/login`) so submissions are securely linked to their account.
2. **Upload Evidence (Optional AI Preview):** Residents upload a photo on `/report` and can optionally run `POST /api/ai/detect` to inspect bounding boxes before filing.
3. **Confirm Category & Location:** Residents choose the confirmed category, enter title/description, and attach ward/address/GPS coordinates.
4. **Track Status Updates:** Every complaint progresses through four backend states in MongoDB:
   - `pending`: Logged and awaiting municipal department triage.
   - `in_progress`: Assigned to a municipal engineering/sanitation team (`resolution_note` may explain crew dispatch).
   - `resolved`: Closed after municipal confirmation in the database.
   - `rejected`: Closed or flagged as invalid/out-of-scope by an administrator.

## Priority Severity Tiers
Complaints receive one of four severity tiers (`Low`, `Medium`, `High`, `Critical`):
- Urgency cues such as safety hazards (`school`, `hospital`, `flood`, `accident`, `burst`, `emergency`), category baseline weights, and YOLOv11n detection count/confidence elevate the severity score (`0–100`).
- Only an administrator (`role = "admin"`) can change complaint status (`PATCH /api/complaints/{id}/status`) or delete a record (`DELETE /api/complaints/{id}`). Citizens automatically receive real-time alerts (`notifications` collection) whenever their complaint status changes.
