# Правила для backend Django кода

Применяется к: `backend/**/*.py`

## Обязательные правила

### DRF
- Используй `APIView` или `ViewSet` — никогда Django `View` или `TemplateView`
- Сериализаторы валидируют данные — никогда не доверяй request.data без serializer.is_valid()
- Pagination для list-эндпоинтов с большими данными: `PageNumberPagination`

### Авторизация
- Каждый view должен иметь `authentication_classes = [TokenAuthentication]`
- Каждый view должен иметь `permission_classes` — никогда `AllowAny` для бизнес-данных
- Проверка роли через кастомный IsRole permission, не через if внутри view

### Модели
- Денежные поля: `DecimalField(max_digits=10, decimal_places=2)` — никогда FloatField
- Временные метки: `auto_now_add=True` для created_at, `auto_now=True` для updated_at
- Status-поля: через `TextChoices`, не сырые строки

### WebSocket
- После каждого изменения статуса заказа — `channel_layer.group_send`
- Группы: `order_{id}`, `kitchen`, `waiter`
- Consumer всегда проверяет аутентификацию в `connect()`

### Ollama
- Всегда `try/except` вокруг httpx вызова
- Timeout: `timeout=30`
- Fallback: топ-3 блюда по популярности из `order_items`

### Запрещено
- `print()` — используй `logging`
- Хардкод URL Ollama — только через `settings.OLLAMA_URL`
- `except Exception: pass` — всегда логируй ошибку
