# Правила для Django миграций и моделей

Применяется к: `backend/**/models.py`, `backend/**/migrations/*.py`

## Обязательные правила

### Модели
- Кастомный User наследует от `AbstractUser` с добавлением поля `role`
- `role` поле: `CharField(max_length=20, choices=Role.choices, default='customer')`
- Все денежные поля: `DecimalField(max_digits=10, decimal_places=2)` — никогда FloatField
- `price_at_order` в `OrderItem` — отдельное DecimalField, не FK на menu_item.price
- Soft delete для `MenuItem`: поле `available=BooleanField(default=True)`, не удалять из БД

### Индексы (обязательные)
```python
class Meta:
    indexes = [
        models.Index(fields=['status']),       # orders, tables
        models.Index(fields=['customer_id']),   # orders  
        models.Index(fields=['order_id']),      # order_items
        models.Index(fields=['applied_at']),    # pricing_history
    ]
```

### Миграции
- Всегда создавать через `python manage.py makemigrations`
- Начальные данные (10 столиков) — через data migration, не фикстуры
- Никогда не редактировать применённые миграции

### FK политики
- `orders.table_id` → `PROTECT` (нельзя удалить стол с заказами)
- `orders.customer_id` → `SET_NULL` (если пользователь удалён — заказы сохраняются)
- `order_items.order_id` → `CASCADE` (удаление заказа удаляет items)
- `invoices.order_id` → `PROTECT` (нельзя удалить оплаченный заказ)

### Запрещено
- Сырые SQL запросы без явной необходимости
- FloatField для денег
- Удаление данных вместо soft delete для menu_items
- Null=True на полях которые всегда должны быть заполнены
