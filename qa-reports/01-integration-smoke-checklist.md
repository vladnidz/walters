# Integration Smoke Checklist

## Scope
- Auth flow and role redirect
- Table assignment and order placement
- Kitchen and waiter websocket updates
- Delivery to invoice generation path
- Invoice payment and table release

## Manual Run Steps
1. Register customer and login via `/login`.
2. Create/assign table from waiter dashboard.
3. Place customer order from `/order`.
4. Move order status in kitchen: `pending -> preparing -> ready`.
5. Deliver order in waiter dashboard (`ready -> delivered`).
6. Open tracking and pay invoice.

## Expected Results
- Login stores token and redirects by role.
- Order status updates appear via websocket in kitchen/waiter/customer tracking screens.
- Invoice appears once order delivered.
- Payment marks invoice as paid.
- Table is released (`free`) after payment.
