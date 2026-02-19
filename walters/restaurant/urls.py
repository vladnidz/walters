from django.urls import path

from . import views

app_name = "restaurant"

urlpatterns = [
    # Dashboard redirect (role-based)
    path("dashboard/", views.dashboard_redirect, name="dashboard"),
    # ── API ──────────────────────────────────────────────────────────────────
    path("api/tables/", views.tables_api, name="tables_api"),
    # ── Customer ─────────────────────────────────────────────────────────────
    path("menu/", views.customer_menu, name="customer_menu"),
    path("menu/order/", views.place_order, name="place_order"),
    path("menu/order/<int:pk>/status/", views.order_status, name="order_status"),
    path("menu/bill/<int:table_id>/", views.customer_bill, name="customer_bill"),
    path("menu/bill/<int:invoice_id>/pay/", views.pay_bill, name="pay_bill"),
    path("api/recommendations/", views.ai_recommendations_ajax, name="ai_recommendations"),
    # ── Kitchen ──────────────────────────────────────────────────────────────
    path("kitchen/", views.kitchen_display, name="kitchen_display"),
    path("kitchen/order/<int:pk>/update/", views.kitchen_update_status, name="kitchen_update_status"),
    # ── Waiter ───────────────────────────────────────────────────────────────
    path("waiter/", views.waiter_dashboard, name="waiter_dashboard"),
    path("waiter/order/<int:pk>/deliver/", views.waiter_deliver_order, name="waiter_deliver_order"),
    path("waiter/table/assign/", views.waiter_assign_table, name="waiter_assign_table"),
    # ── Manager ──────────────────────────────────────────────────────────────
    path("manager/", views.manager_dashboard, name="manager_dashboard"),
    path("manager/menu/", views.manager_menu_list, name="manager_menu_list"),
    path("manager/menu/add/", views.manager_menu_create, name="manager_menu_create"),
    path("manager/menu/<int:pk>/edit/", views.manager_menu_edit, name="manager_menu_edit"),
    path("manager/menu/<int:pk>/delete/", views.manager_menu_delete, name="manager_menu_delete"),
    path("manager/staff/", views.manager_staff_list, name="manager_staff_list"),
    path("manager/staff/add/", views.manager_staff_create, name="manager_staff_create"),
    path("manager/orders/", views.manager_orders, name="manager_orders"),
    path("manager/pricing/", views.manager_pricing, name="manager_pricing"),
    path("manager/pricing/<int:pk>/delete/", views.manager_pricing_delete, name="manager_pricing_delete"),
    path("manager/pricing/run/", views.manager_run_pricing, name="manager_run_pricing"),
    path("manager/invoice/table/<int:table_id>/generate/", views.manager_generate_invoice, name="manager_generate_invoice"),
]
