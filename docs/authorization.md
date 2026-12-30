# Authorization

Authorization is separated into two scopes:

- Platform permissions control platform operations and aggregate data.
- Business permissions control records and operations inside one business.

Business access requires an authenticated active user, an active membership, and a business role containing the required code. The implementation also rejects suspended or removed memberships and verifies that roles belong to the current business.

## Permission families

Business permissions include `business.*`, `member.*`, `role.*`, and reserved `product.*`, `category.*`, `inventory.*`, `order.*`, and `promotion.*` definitions. Future modules must register and check these codes explicitly.

Platform examples include `platform.business.approve`, `platform.business.reject`, `platform.user.view_limited`, `platform.audit.view`, and `platform.metrics.view`. Platform roles do not grant tenant resources automatically.

Django superusers are operational identities and are not automatically members of platform or business roles.
