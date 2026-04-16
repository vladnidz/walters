# Навык: Создание Django миграции

## Когда использовать
Когда нужно добавить новую таблицу, изменить поля или добавить начальные данные.

## Алгоритм

### Новая таблица
```bash
# 1. Обновить models.py в нужном app
# 2. Создать миграцию
docker-compose exec backend python manage.py makemigrations {app_name}
# 3. Проверить сгенерированный файл миграции
# 4. Применить
docker-compose exec backend python manage.py migrate
```

### Data migration (начальные данные)
```python
# migrations/0002_initial_tables.py
from django.db import migrations

def create_tables(apps, schema_editor):
    Table = apps.get_model('orders', 'Table')
    for i in range(1, 11):
        Table.objects.get_or_create(table_number=i, defaults={'status': 'free'})

class Migration(migrations.Migration):
    dependencies = [('orders', '0001_initial')]
    operations = [migrations.RunPython(create_tables, migrations.RunPython.noop)]
```

### Проверка после миграции
```bash
docker-compose exec backend python manage.py showmigrations
docker-compose exec backend python manage.py dbshell
# \dt — список таблиц
# \d orders_order — структура таблицы
```

## Запрещено
- Редактировать уже применённые миграции
- Squash без явной необходимости
- RunSQL для изменений которые можно сделать через модели
