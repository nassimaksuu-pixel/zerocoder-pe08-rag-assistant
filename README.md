# PEr08 «Практика: ассистент по документации» — результаты домашнего задания

Курс Zerocoder «Промпт-инжиниринг 3.0», Модуль 5, урок PEr08. RAG-ассистент по документации (15 чанков `data/docs.txt`): ChromaDB + SQLite-кеш ответов + OpenAI-совместимый API (модель `gpt-4o-mini`, эмбеддинги `text-embedding-3-small`, шлюз ProxyAPI).

Код — проект урока 5-8-final (автор MrGAN12009) с небольшими правками для запуска через OpenAI-совместимый API; правки описаны в `docs/patches.md`.

## Что внутри

| Папка | Содержимое |
|---|---|
| `src/assistant_api/` | Рабочая ветка на OpenAI API: `app.py`, `cache.py`, `vector_store.py`, `rag_pipeline.py`, `evaluate_ragas.py`, `data/docs.txt`, `data/ground_truths.json`, `ragas_results.csv` |
| `src/assistant_giga/` | Ветка GigaChat из урока (код не изменялся; не запускалась — нужны ключи Сбера) |
| `src/` | `requirements.txt`, `requirements-runtime.txt` (пакеты, нужные для запуска), `env.example` |
| `docs/` | `patches.md` — diff правок относительно кода урока; `python-3.11-install.txt` — инструкция автора |
| `results/` | Транскрипты терминала (`run_*.txt`), времена ответов (`run_app_times.json`), `ragas_results.csv`, схема архитектуры |
| `results/shots/` | Скриншоты из отчёта |
| `report/` | Отчёт DOCX/PDF и текст ответа на GetCourse |
| `tools/` | Скрипты запуска сессий (`pty_generic.py`), рендера скриншотов (`render_shot.py`, `build_shots.sh`), генерации отчёта (`make_report8.py`) |

## Архитектура

![Архитектура](results/shots/fig_arch_v.png)

Порядок обработки: нормализация вопроса → sha256 → проверка кеша (SQLite) → при промахе поиск top-3 в ChromaDB → промпт «контекст + вопрос» → gpt-4o-mini (temperature 0.3, max_tokens 500) → сохранение в кеш → ответ с источниками.

## Результаты

Окружение: Python 3.12.3, chromadb 1.5.9, openai 3.73.0, ragas 0.4.4, langchain-openai 1.8.11, python-dotenv. Замеры сделаны на чистой копии проекта: база ChromaDB и кеш автора не использовались.

### Самопроверки модулей

| Модуль | Что показала проверка |
|---|---|
| `cache.py` | Запись сохраняется и читается: `from_cache: True`, в кеше 1 запись |
| `vector_store.py` | 15 чанков загружены в ChromaDB; top-3 для тестового запроса: расстояния 0,260 / 0,495 / 0,604 |
| `rag_pipeline.py` | 3 вопроса — промахи кеша (поиск + генерация + сохранение); повтор первого вопроса — `Из кеша: True`; в кеше 3 записи |

### Консольный ассистент `app.py`

| № | Вопрос | Источник | Время |
|---|---|---|---|
| 1 | Что ты знаешь? | OpenAI API (gpt-4o-mini) | 6,77 с |
| 2 | Что такое RAG? | OpenAI API (gpt-4o-mini) | 4,76 с |
| 3 | Что такое кэширование в AI системах? | OpenAI API (gpt-4o-mini) | 4,06 с |
| 4 | Что ты знаешь? (повтор) | КЕШ | 0,02 с |

Кеш на повторе даёт выигрыш примерно в 200–340 раз. Статистика после сессии: 15 документов в коллекции, 3 записи в кеше.

### RAGAS (Faithfulness, Context Precision)

| № | Вопрос | Faithfulness | Context Precision |
|---|---|---|---|
| 1 | Что такое машинное обучение? | 1,0000 | 1,0000 |
| 2 | Какие основные типы машинного обучения существуют? | 1,0000 | 1,0000 |
| 3 | Что такое нейронная сеть? | 1,0000 | 1,0000 |
| 4 | Как работают трансформеры в NLP? | 1,0000 | 1,0000 |
| 5 | Что такое RAG и как он работает? | 1,0000 | 1,0000 |
| | **Среднее** | **1,0000** | **1,0000** |

Метрики измерены на небольшом наборе (5 вопросов, 15 чанков), ответы модели почти дословно повторяют документы, поэтому 1,0 — ожидаемый результат. Для честной оценки на реальном корпусе нужны 30–50 вопросов, Answer Relevancy и ручная проверка (подробнее в отчёте, раздел 7).

## Отклонения от задания

- Python 3.12.3 вместо рекомендованного 3.11 (в рабочей среде нет интерпретатора 3.11); RAGAS 0.4.4 работает.
- LLM и эмбеддинги через OpenAI-совместимый API ProxyAPI: `OpenAI(base_url=os.getenv("OPENAI_BASE_URL"))`, `load_dotenv(override=True)`.
- RAGAS-судья получает LLM явно: `LangchainLLMWrapper(ChatOpenAI(base_url=...))`, иначе RAGAS обращался бы к `api.openai.com`.
- Эталонные ответы (`data/ground_truths.json`) написаны вручную по `data/docs.txt`; прежний режим `answer[:100]` сохранён как запасной.
- Ветка GigaChat (`src/assistant_giga/`) не запускалась: нет ключей Сбера `GIGACHAT_AUTH_KEY` и `GIGACHAT_RQUID`.
- Установлен минимум пакетов (`requirements-runtime.txt`), полный `requirements.txt` сохранён.

## Запуск

```bash
cd src
python -m venv venv
venv/bin/pip install -r requirements-runtime.txt
cp env.example .env          # заполнить OPENAI_API_KEY и, при необходимости, OPENAI_BASE_URL
cd assistant_api
../venv/bin/python app.py            # интерактивный ассистент (exit — выход, stats — статистика, clear — очистка кеша)
../venv/bin/python evaluate_ragas.py # оценка RAGAS (сохраняет ragas_results.csv)
```

Ключи API в репозиторий не попадают (`.env` исключён в `.gitignore`). Отчёт: `report/PEr08_homework_report.docx` (и PDF).
