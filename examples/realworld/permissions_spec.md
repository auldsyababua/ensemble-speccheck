# Permissions Logic

`can_access(user, resource, action)` decides read/write/delete access.

- Disabled or missing users cannot access anything.
- Users in `denied_user_ids` are denied.
- Admins can perform any action unless disabled or explicitly denied.
- Public resources allow reads.
- Owners may read and write their own resources.
- Other users are denied.

Underspecified edge cases: deny-list precedence over admin, missing user ids,
unknown actions, type coercion between string and integer ids, and whether
owners can delete their own resources.
