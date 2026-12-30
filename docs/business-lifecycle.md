# Business lifecycle

Registration creates a DRAFT business and an owner membership. A verified user may own multiple businesses.

The state sequence is:

- DRAFT to PENDING through submission
- PENDING to APPROVED or REJECTED
- APPROVED to SUSPENDED
- SUSPENDED to APPROVED through reinstatement

Approval and publication are independent. Publication requires APPROVED and is revoked for suspended businesses. The public queryset requires both APPROVED and PUBLISHED.

State transitions use database transactions and row locking. Reviewers, timestamps, reasons, and audit events are recorded.
