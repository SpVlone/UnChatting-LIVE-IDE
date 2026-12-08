# ✦ UnChatting LIVE IDE
**UnChatting** — локальная AI IDE, объединяющая голосовое взаимодействие с искусственным интеллектом, управление проектами, работу с файлами, выполнение команд и браузерные инструменты в едином интерфейсе.
Работайте с AI в реальном времени прямо из браузера. Без тяжёлых IDE и сложной настройки окружения.

---
## Возможности

### AI Live Interaction
- Подключение к Google Gemini Live API.
- Голосовое взаимодействие с AI в реальном времени.
- Распознавание входящей речи и транскрипция ответов.
- Настраиваемые системные инструкции.
- Выбор модели и голоса.

### Project Workspace
- Отдельные проекты и обычные чаты.
- Уникальные UUID для чатов и проектов.
- Подключение локальных директорий.
- Просмотр структуры проекта.
- Чтение и редактирование файлов.
- Контекст проекта через `PROJECT.md`.

### Terminal Integration
- Выполнение команд непосредственно в рабочей директории проекта.
- Потоковый вывод результатов команд.
- Возможность остановить выполняющуюся команду.
- Отображение ошибок и результатов выполнения.

### Browser Integration
- Поиск информации в интернете.
- Открытие веб-страниц.
- Чтение содержимого страниц.
- Взаимодействие со ссылками.
- Поддержка HTTP и SOCKS5 прокси.

### Interface
- Тёмный минималистичный интерфейс.
- Работа через браузер.
- Разделение проектов и чатов.
- Отображение статуса Live-сессии.
- Поддержка Markdown и подсветки кода.

---
## Technology Stack

| Technology | Purpose |
|---|---|
| HTML5 | Application structure |
| CSS3 | Interface styling |
| JavaScript | Frontend logic |
| Python | Local backend |
| WebSocket | Live AI communication |
| Server-Sent Events | Streaming terminal output |
| Playwright | Browser automation |
| Requests | HTTP and proxy requests |

---
## Installation

### Requirements

- Windows 10 / 11
- Python 3
- Internet connection
- Google Gemini API Key

### 1. Clone repository

```bash
git clone https://github.com/SpVlone/UnChatting-LIVE-IDE.git
```

### 2. Open project directory

```bash
cd UnChatting-LIVE-IDE
```

### 3. Install dependencies

```bash
python -m pip install requests playwright
```

### 4. Install Chromium

```bash
python -m playwright install chromium
```

### 5. Launch

Run:

```text
Start_UnChatting.bat
```

Alternatively:

```bash
python UnChatting_Server.py
```

The application will open automatically in your browser:

```text
http://localhost:8000
```

---
## API Configuration

**[EN]**

UnChatting currently uses Google Gemini Live API.

1. Obtain an API key from [Google AI Studio](https://aistudio.google.com/apikey).
2. Launch UnChatting.
3. In the settings, enter your received API key.
4. Specify the supported Live model ID (Example: gemini-4-live).
5. Start your Live session.

**Important:** API keys are confidential. Never publish them in your repository or share them publicly.

**[RU]**

UnChatting использует Google Gemini Live Апи ключи

1. Получите Апи ключ от сюда [Google AI Studio](https://aistudio.google.com/apikey).
2. Запустите UnChatting.
3. В настройках введите свой полученный Апи ключ.
4. Укажите поддерживаемую Live модель (Пример: gemini-4-live).
5. Начните Live сессию.

**Важно:** Ключи API являются конфиденциальными. Никогда не публикуйте их в своём репозитории и не делитесь ими публично.

---
## 📁 Project Structure

```text
UnChatting-LIVE-IDE/
│
├── ASSETS/
│   └── Application resources
│
├── UnChatting_Chat.html
│   └── Main application interface
│
├── UnChatting_Server.py
│   └── Local Python backend
│
├── browser.py
│   └── AI Internet access browser
│
├── Start_UnChatting.bat
│   └── Windows launcher
│
├── UPDATE_LOG.md
│   └── Version history
│
├── .gitignore
│
└── README.md
```

---
## 🔒 Security
UnChatting runs its local server on `127.0.0.1:8000`.
The project includes URL validation for browser navigation and directory-boundary checks for project file operations.
**Warning:** Terminal commands execute with the permissions of the current Windows user. Only connect AI models and use commands you trust. Do not expose the local server to public networks without additional security measures.

---
## 📋 Version
**Current version:** `v0.36`
See [UPDATE_LOG.md](UPDATE_LOG.md) for changes and updates.

---
## 👨‍💻 Developer
**SpVlone**
GitHub: [@SpVlone](https://github.com/SpVlone)
Project: [UnChatting LIVE IDE](https://github.com/SpVlone/UnChatting-LIVE-IDE)

---
© 2026 SpVlone. All rights reserved.
