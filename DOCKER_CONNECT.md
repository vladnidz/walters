# Подключение к Docker (локально и удалённо)

Короткая инструкция и скрипты для быстрого подключения к удалённому Docker через SSH (рекомендуется) или TCP.

Файлы:
- [scripts/connect_docker.ps1](scripts/connect_docker.ps1) — PowerShell-скрипт для Windows/PowerShell.
- [scripts/connect_docker.sh](scripts/connect_docker.sh) — Bash-скрипт для Linux/macOS/WSL.

Примеры использования

PowerShell (Windows):
```powershell
# Проверка локального Docker
.
docker version

# Подключиться к remote-host как user (создаст context 'remote' и переключится на него)
.
.
.
powershell -File .\scripts\connect_docker.ps1 -Host "user@remote.example.com" -ContextName "myremote"
```

Bash (Linux/macOS/WSL):
```bash
# Проверка локального Docker
docker version

# Запуск скрипта: host [context] [ssh_key]
./scripts/connect_docker.sh user@remote.example.com myremote ~/.ssh/id_rsa
```

VS Code
- Установите расширение `Docker` и (опционально) `Remote - SSH`.
- После создания контекста (`docker context create ...`) расширение автоматически покажет контейнеры/образы для активного контекста.

О безопасном подключении
- SSH: безопасный и простой вариант (используйте SSH-ключи и агент).
- TCP: можно включить на хосте, но обязательно настраивайте TLS или пробрасывайте порт через SSH-туннель. Открытый 2375 без TLS — риск.

Советы
- Если требуется использовать конкретный SSH-ключ — добавьте запись в `~/.ssh/config`:
```
Host myremote
    HostName remote.example.com
    User user
    IdentityFile ~/.ssh/id_rsa
```
- После этого используйте `ssh myremote` и `docker context create myremote --docker "host=ssh://myremote"`.

Если хотите — напишите `user@host`, я могу подставить пример точной команды для вас.
