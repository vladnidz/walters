# Правила для frontend React кода

Применяется к: `frontend/src/**/*.jsx`, `frontend/src/**/*.js`

## Обязательные правила

### Компоненты
- Только functional components + hooks — никаких классов
- БЕЗ TypeScript — только .jsx и .js файлы
- Никогда `dangerouslySetInnerHTML` — XSS риск

### Формы
- Никогда HTML `<form>` тег — только div + onClick handlers
- Всегда показывать field-level ошибки из API response
- Кнопки submit: `disabled={loading}` во время запроса

### HTTP
- Все запросы через Axios (импорт из `../api/`)
- Токен только в `Authorization: Token {token}` header — никогда в URL
- Токен в localStorage, при старте приложения подставлять в `axios.defaults.headers`

### WebSocket
- Создавать в `useEffect`, закрывать в cleanup функции (`return () => ws.close()`)
- Auto-reconnect через `setTimeout` в `ws.onclose`
- При unmount — всегда закрывать соединение

### Состояния
- Каждый экран обязан иметь: loading state, error state, empty state
- Loading: skeleton или spinner, кнопки disabled
- Empty: информативное сообщение, не просто пустота
- Error: читаемое сообщение, не технические детали

### Запрещено
- TypeScript (.ts/.tsx файлы)
- Class components
- Внешние UI-библиотеки кроме recharts
- Прямые fetch() вместо Axios
- Хардкод базового URL API — только через `process.env.REACT_APP_API_URL`
