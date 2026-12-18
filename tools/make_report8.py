# -*- coding: utf-8 -*-
"""Отчёт по домашнему заданию PEr08 «Практика: ассистент по документации» (DOCX)."""
import json, csv

from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

D = "/home/ubuntu/hw8/deliverables"
S = D + "/shots"
OUT = D + "/PEr08_homework_report.docx"
REPO_URL = "https://github.com/nassimaksuu-pixel/zerocoder-pe08-rag-assistant"

doc = Document()
sec = doc.sections[0]
sec.page_width, sec.page_height = Cm(21), Cm(29.7)
sec.left_margin = sec.right_margin = Cm(2)
sec.top_margin = sec.bottom_margin = Cm(1.8)

st = doc.styles["Normal"]
st.font.name = "Calibri"
st.font.size = Pt(11)
st.element.rPr.rFonts.set(qn("w:eastAsia"), "Calibri")
st.paragraph_format.space_after = Pt(6)
st.paragraph_format.line_spacing = 1.15
for name, size, color in (("Heading 1", 15, "1F4E79"), ("Heading 2", 12.5, "2E75B6")):
    h = doc.styles[name]
    h.font.name = "Calibri"
    h.element.rPr.rFonts.set(qn("w:eastAsia"), "Calibri")
    h.font.size = Pt(size)
    h.font.bold = True
    h.font.color.rgb = RGBColor.from_string(color)
    h.paragraph_format.space_before = Pt(14 if name == "Heading 1" else 10)
    h.paragraph_format.space_after = Pt(6)


def para(text="", bold=False, italic=False, size=None, align=None, after=None):
    p = doc.add_paragraph()
    r = p.add_run(text)
    r.bold = bold
    r.italic = italic
    if size:
        r.font.size = Pt(size)
    if align is not None:
        p.alignment = align
    if after is not None:
        p.paragraph_format.space_after = Pt(after)
    return p


def rich(parts, after=None):
    p = doc.add_paragraph()
    for t, b in parts:
        r = p.add_run(t)
        r.bold = b
    if after is not None:
        p.paragraph_format.space_after = Pt(after)
    return p


def shade(cell, hex_color):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), hex_color)
    tcPr.append(shd)


def set_widths(t, widths):
    t.autofit = False
    tblPr = t._tbl.tblPr
    lay = OxmlElement("w:tblLayout")
    lay.set(qn("w:type"), "fixed")
    tblPr.append(lay)
    for el in tblPr.findall(qn("w:tblW")):
        tblPr.remove(el)
    tw = OxmlElement("w:tblW")
    tw.set(qn("w:w"), str(int(sum(widths) * 567)))
    tw.set(qn("w:type"), "dxa")
    tblPr.append(tw)
    grid = t._tbl.tblGrid
    for i, gc in enumerate(grid.findall(qn("w:gridCol"))):
        gc.set(qn("w:w"), str(int(widths[i] * 567)))
    for row in t.rows:
        for i, w in enumerate(widths):
            row.cells[i].width = Cm(w)


def table(headers, rows, widths=None, header_fill="DCE6F1", size=9.5, keep=True):
    t = doc.add_table(rows=1, cols=len(headers))
    t.style = "Table Grid"
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    for i, h in enumerate(headers):
        c = t.rows[0].cells[i]
        c.text = ""
        r = c.paragraphs[0].add_run(h)
        r.bold = True
        r.font.size = Pt(size)
        shade(c, header_fill)
    for row in rows:
        cells = t.add_row().cells
        for i, v in enumerate(row):
            cells[i].text = ""
            r = cells[i].paragraphs[0].add_run(str(v))
            r.font.size = Pt(size)
    for row in t.rows:
        trPr = row._tr.get_or_add_trPr()
        trPr.append(OxmlElement("w:cantSplit"))
    t.rows[0]._tr.get_or_add_trPr().append(OxmlElement("w:tblHeader"))
    if widths:
        set_widths(t, widths)
    if keep and len(t.rows) <= 12:
        for row in t.rows[:-1]:
            for c in row.cells:
                for pp in c.paragraphs:
                    pp.paragraph_format.keep_with_next = True
    doc.add_paragraph().paragraph_format.space_after = Pt(2)
    return t


def picture(path, caption, width_cm=16, page_break=False):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(2)
    p.paragraph_format.space_after = Pt(2)
    p.paragraph_format.keep_with_next = True
    if page_break:
        p.paragraph_format.page_break_before = True
    p.add_run().add_picture(path, width=Cm(width_cm))
    para(caption, italic=True, size=9.5, align=WD_ALIGN_PARAGRAPH.CENTER, after=10)


def f(x, nd=2):
    return f"{x:.{nd}f}".replace(".", ",")

# ---------- данные ----------
times = json.load(open(f"{D}/run_app_times.json", encoding="utf-8"))
rows = list(csv.DictReader(open("/home/ubuntu/hw8/proj/assistant_api/ragas_results.csv", encoding="utf-8")))
gt = json.load(open("/home/ubuntu/hw8/proj/assistant_api/data/ground_truths.json", encoding="utf-8"))
q_times = [t for t in times if t["question"] != "stats"]

# ==================== содержание ====================
para("Домашнее задание по уроку PEr08", bold=True, size=18, align=WD_ALIGN_PARAGRAPH.CENTER, after=2)
para("«Практика: ассистент по документации»", bold=True, size=15, align=WD_ALIGN_PARAGRAPH.CENTER, after=2)
para("Студент: Александр Макаров · 18.12.2026 · проект урока 5-8-final (RAG-ассистент: ChromaDB + кеш + OpenAI API)",
     size=10.5, align=WD_ALIGN_PARAGRAPH.CENTER, after=12)

doc.add_heading("1. Краткие итоги", level=1)
rich([("Задание выполнено: RAG-ассистент по документации собран и подключён к OpenAI-совместимому API. ", True),
      ("Проект из урока (5-8-final) развёрнут на чистой копии, база и кеш автора не использовались. Векторное хранилище "
       "ChromaDB проиндексировало 15 чанков из data/docs.txt, кеш ответов хранится в SQLite (api_rag_cache.db), "
       "генерация ответов идёт через OpenAI-совместимый API ProxyAPI (модель gpt-4o-mini), эмбеддинги — "
       "text-embedding-3-small. Консольный ассистент app.py ответил на три вопроса за 4,06–6,77 с, повторный вопрос "
       "отдан из кеша за 0,02 с (в ~200–340 раз быстрее). Оценка RAGAS (Faithfulness и Context Precision, 5 вопросов "
       "с ручными эталонными ответами) — 1,0000 по обеим метрикам, средний балл 1,0000.", False)])
rich([("Ссылка на проект (GitHub): ", True), (REPO_URL, False)])
rich([("Одно честное замечание к оценке: ", True), ("единицы по RAGAS получены на маленьком наборе из 5 вопросов и "
      "корпусе из 15 чанков, а ответы модели почти дословно повторяют документы. Это ожидаемо для такого набора, "
      "но не равно доказательству «продакшен-качества» на реальном корпусе (подробнее в разделе 7).", False)])

doc.add_heading("2. Задание урока и что сделано", level=1)
para("Формулировка задания из урока: «На базе предыдущих занятий и домашних заданий модуля необходимо создать готового "
     "RAG-ассистента, а также подключить его к OpenAI API или GigaChat (на твоё усмотрение). В ответном сообщении "
     "прикрепи ссылку на свой проект.» Выбран вариант «OpenAI API» (через OpenAI-совместимый шлюз ProxyAPI).")
table(["Этап", "Что сделано", "Результат"], [
    ["1", "Изучение теории урока: архитектура RAG, параметры, типичные ошибки, сборка ассистента (assistant_api и "
          "assistant_giga), оценка RAGAS, требования к Python 3.11", "Понимание того, что проверять: кеш, поиск, пайплайн, RAGAS"],
    ["2", "Проект 5-8-final развёрнут в чистую папку, создано venv, установлены зависимости, .env с ключом и base_url "
          "OpenAI-совместимого API", "Система стартует, ChromaDB создаёт коллекцию, кеш инициализируется"],
    ["3", "Самопроверки модулей: cache.py, vector_store.py, rag_pipeline.py", "Кеш: 1 запись, get вернул from_cache=True. Поиск: 15 чанков, top-3. Пайплайн: 3 промаха, повтор — из кеша"],
    ["4", "Интерактивный ассистент app.py: 3 вопроса + повтор первого + команда stats", "4,06–6,77 с по RAG, повтор — 0,02 с из кеша; 3 записи в кеше, 15 документов в коллекции"],
    ["5", "Оценка RAGAS 0.4.4 (Faithfulness, Context Precision, 5 вопросов, реальные эталоны)", "1,0000 / 1,0000, средний 1,0000; подробности в ragas_results.csv"],
    ["6", "Оформление: скриншоты, отчёт, публичный репозиторий с кодом и результатами", "Ссылка на проект для ответа в GetCourse"],
], widths=[1.2, 8.2, 7.6])

doc.add_heading("3. Архитектура решения", level=1)
para("Схема работы ассистента (рис. 1). Запрос пользователя попадает в RAGPipeline. Сначала он нормализуется и хешируется "
     "(sha256) для проверки кеша; при попадании ответ отдаётся из SQLite без обращений к API. При промахе выполняется "
     "классический RAG: эмбеддинг вопроса → поиск трёх ближайших чанков в ChromaDB (косинусная близость) → промпт "
     "«контекст + вопрос» → генерация ответа моделью gpt-4o-mini (temperature 0.3, max_tokens 500) → ответ сохраняется "
     "в кеш и выдаётся пользователю вместе с источниками. Тот же RAGPipeline использует evaluate_ragas.py, который "
     "сравнивает ответы и контексты с эталонными ответами (data/ground_truths.json).")
picture(f"{S}/fig_arch_v.png", "Рис. 1. Архитектура RAG-ассистента по документации: кеш, векторное хранилище, генерация, оценка", 14.5)
para("Документы грузятся из data/docs.txt при первом запуске: текст делится на абзацы, длинные абзацы — на предложения, "
     "чанк до 500 символов с перекрытием 100 символов, фрагменты короче 50 символов отбрасываются. Получилось 15 чанков. "
     "Кеш ключуется sha256 от нормализованного вопроса (нижний регистр, схлопывание пробелов), хранит вопрос, ответ, "
     "контекст и время создания; есть команды stats и clear.")

doc.add_heading("4. Окружение и отклонения от задания", level=1)
para("Окружение: Python 3.12.3, виртуальное окружение в папке проекта; ragas 0.4.4, langchain-openai 1.8.11, "
     "langchain-core 1.9.5, openai 3.73.0, chromadb 1.5.9, pandas 3.1.2, datasets 5.2.0, numpy 2.5.5, python-dotenv. "
     "Модель gpt-4o-mini, эмбеддинги text-embedding-3-small, адрес API — https://api.proxyapi.ru/openai/v1. Ключ лежит в .env, "
     "в репозиторий не попадает.")
para("Отклонения от кода урока и их причины:", bold=True, after=3)
table(["Что изменено", "Как было в уроке", "Как сделано и почему"], [
    ["Версия Python", "Python 3.11 (3.11.9) — урок предупреждает о конфликтах RAGAS на 3.13",
     "Python 3.12.3: в рабочей среде нет интерпретатора 3.11. RAGAS 0.4.4 на 3.12.3 работает: оценка отработала без ошибок"],
    ["Провайдер LLM", "OpenAI API (gpt-4o-mini), ключ OpenAI",
     "ProxyAPI — OpenAI-совместимый шлюз: OpenAI(base_url=os.getenv(\"OPENAI_BASE_URL\")). В .env задан ключ ProxyAPI; "
     "прямого ключа OpenAI у меня нет"],
    ["Метрики RAGAS", "RAGAS вызывает модель сам, по умолчанию api.openai.com",
     "LLM-судья передаётся явно: LangchainLLMWrapper(ChatOpenAI(base_url=...)). Иначе RAGAS пытался бы обратиться "
     "к api.openai.com без ключа"],
    ["Эталонные ответы", "answer[:100] — первые 100 символов ответа модели (ground truth «по кругу»)",
     "data/ground_truths.json: 5 эталонных ответов, написанных вручную по data/docs.txt. Режим answer[:100] сохранён "
     "как запасной, если файла нет"],
    ["Выбор ветки GigaChat", "В проекте есть assistant_giga (кастомный клиент GigaChat)",
     "Запущена ветка OpenAI API (по заданию «OpenAI API или GigaChat»). assistant_giga требует GIGACHAT_AUTH_KEY и "
     "GIGACHAT_RQUID от Сбера, которых у меня нет; код оставлен в репозитории как есть"],
    ["Пакеты", "requirements.txt включает sentence-transformers, tiktoken, pysbd",
     "Установлен минимум, нужный для запуска (requirements-runtime.txt): лишние пакеты код не импортирует, "
     "а sentence-transformers тяжёл. Полный requirements.txt сохранён"],
    ["Answer Relevancy", "Отключена в коде урока из-за несовместимости embeddings API", "Оставлено как есть; оцениваются Faithfulness и Context Precision"],
], widths=[2.9, 5.2, 8.9])

doc.add_heading("5. Проверка компонентов", level=1)
doc.add_heading("5.1. Кеш ответов (cache.py)", level=2)
para("Самопроверка модуля: ответ сохраняется в SQLite и сразу читается обратно. В выводе from_cache=True, статистика "
     "показывает одну запись и размер базы 0,012 МБ; тестовая база после проверки удалена, чтобы не мешать основным замерам.")
picture(f"{S}/fig1_cache.png", "Рис. 2. Самопроверка cache.py: запись сохранена и прочитана из кеша (from_cache=True)", 15.5)

doc.add_heading("5.2. Векторное хранилище (vector_store.py)", level=2)
para("Модуль загрузил 15 чанков data/docs.txt в ChromaDB и выполнил поиск. Три ближайших чанка для тестового вопроса — "
     "расстояния 0,260, 0,495 и 0,604 (косинусная близость: чем меньше расстояние, тем ближе текст). Первым идёт чанк "
     "про машинное обучение, следующим — про обучение с учителем и нейронные сети, то есть поиск работает по смыслу, а не по словам.")
picture(f"{S}/fig2_vector.png", "Рис. 3. Самопроверка vector_store.py: 15 чанков загружены, поиск top-3 по смысловой близости", 15.5)

doc.add_heading("5.3. RAG-пайплайн (rag_pipeline.py)", level=2)
para("Пайплайн получил три вопроса («Что такое машинное обучение?», «Что такое RAG?», «Как работают трансформеры?»). "
     "Каждый раз в выводе «Ответ не найден в кеше» → поиск 3 документов → генерация ответа → «Сохранено в кеш». "
     "Повторный запрос первого вопроса вернул «Ответ найден в кеше», from_cache=True. Итоговая статистика: "
     "15 документов в коллекции, 3 записи в кеше, размер базы кеша 0,035 МБ.")
picture(f"{S}/fig3_pipeline.png", "Рис. 4. Пайплайн: первый вопрос — промах кеша, поиск, генерация, сохранение в кеш", 15.5)
picture(f"{S}/fig4_pipeline_cache.png", "Рис. 5. Повтор первого вопроса: ответ из кеша; статистика 15 документов и 3 записи кеша", 15.5)

doc.add_heading("5.4. Консольный ассистент (app.py)", level=2)
para("Интерактивная сессия ассистента: три вопроса, повтор первого и команда stats. Время замерено от отправки "
     "вопроса до конца блока ответа; в первой сессии кеш был пуст, база ChromaDB создана с нуля.")
table(["№", "Вопрос", "Источник ответа", "Время", "Документов в контексте"], [
    ["1", "Что ты знаешь?", "OpenAI API (gpt-4o-mini)", f(times[0]["seconds"]) + " с", "3"],
    ["2", "Что такое RAG?", "OpenAI API (gpt-4o-mini)", f(times[1]["seconds"]) + " с", "3"],
    ["3", "Что такое кэширование в AI системах?", "OpenAI API (gpt-4o-mini)", f(times[2]["seconds"]) + " с", "3"],
    ["4", "Что ты знаешь? (повтор)", "КЕШ", f(times[3]["seconds"]) + " с", "—"],
], widths=[0.8, 6.3, 5.0, 2.2, 2.7])
para("Первый вопрос («Что ты знаешь?») — открытый: система находит три чанка по семантике и собирает из них связный "
     "ответ о том, что есть в документации (NLP, трансформеры, векторные базы, нейронные сети). Вопросы про RAG и "
     "кэширование дают ответ по существу: RAG — подход, который комбинирует извлечение документов и генерацию; "
     "кэширование — сохранение результатов для повторного использования, стратегии LRU, TTL и семантический кеш.")
picture(f"{S}/fig5_app_q1.png", "Рис. 6. Консоль: вопрос «Что ты знаешь?» — промах кеша, RAG-ответ (3 чанка), сохранение в кеш", 15.5)
picture(f"{S}/fig6_app_q2q3.png", "Рис. 7. Консоль: вопросы «Что такое RAG?» и «Что такое кэширование в AI системах?» — оба ответа по документам", 15.5)
rich([("Кеш на повторе. ", True), ("Повторный вопрос «Что ты знаешь?» после трёх промахов отдан из кеша: "
      f"{f(times[3]['seconds'])} с против {f(times[0]['seconds'])} с, то есть примерно в {times[0]['seconds'] / times[3]['seconds']:.0f} раз "
      "быстрее (по сравнению с быстрым вопросом — примерно в 200 раз). В статистике — 15 документов в коллекции "
      "api_rag_collection, 3 записи в кеше, размер базы 0,04 МБ, модель gpt-4o-mini, режим API.", False)])
picture(f"{S}/fig7_app_cache.png", "Рис. 8. Повтор вопроса «Что ты знаешь?»: источник «КЕШ», 0,02 с; команда stats", 15.5)
picture(f"{S}/fig0_times.png", "Рис. 9. Время ответа в консольном ассистенте: RAG-ответы против кеша (логарифмическая шкала)", 16.5)

doc.add_heading("6. Оценка качества RAGAS", level=1)
para("Скрипт evaluate_ragas.py запускает RAGPipeline на пяти тестовых вопросах, сохраняет ответы и найденные контексты "
     "и сравнивает их с эталонными ответами (data/ground_truths.json, написаны вручную по data/docs.txt). Метрики: "
     "Faithfulness — насколько ответ опирается на найденный контекст, без выдуманных фактов; Context Precision — "
     "сколько полезной информации содержит найденный контекст для ответа. Обе оцениваются LLM-судьёй (gpt-4o-mini) "
     "по шкале 0–1. Итоги по вопросам сохранены в ragas_results.csv.")
picture(f"{S}/fig8_ragas_run.png", "Рис. 10. Запуск evaluate_ragas.py: 5 вопросов, эталонные ответы из data/ground_truths.json", 15.5)
rrows = [[str(i + 1), r["user_input"], f(float(r["faithfulness"])), f(float(r["context_precision"]))] for i, r in enumerate(rows)]
table(["№", "Тестовый вопрос", "Faithfulness", "Context Precision"], rrows, widths=[0.9, 10.3, 2.9, 2.9])
table(["Метрика", "Среднее", "Как в уроке (пример автора)"], [
    ["Faithfulness (точность ответа)", "1,0000", "≈ 0,85"],
    ["Context Precision (точность контекста)", "1,0000", "≈ 0,95"],
    ["Средний балл", "1,0000", "≈ 0,91–0,97"],
], widths=[7.0, 3.2, 6.8])
picture(f"{S}/fig9_ragas_avg.png", "Рис. 11. Средние значения и средний балл: 1,0000 по обеим метрикам, оценка «Отличное качество»", 15.5)
picture(f"{S}/fig10_ragas_detail.png", "Рис. 12. Детальные результаты по пяти вопросам: Faithfulness 1,0 и Context Precision 1,0 у каждого", 15.5)
para("Пояснение к эталонным ответам: в коде урока ground truth вычислялся как первые 100 символов ответа модели "
     "(answer[:100]), и метрики сравнивали модель с самой собой. Я написал пять эталонных ответов вручную по текстам "
     "data/docs.txt — например, для «Что такое машинное обучение?»: «Машинное обучение — это раздел искусственного "
     "интеллекта, который позволяет компьютерам обучаться на данных без явного программирования». Поэтому оценка "
     "проверяет соответствие ответа документации, а не совпадение ответа с другим ответом той же модели.")

doc.add_heading("7. Обсуждение результатов и ограничения", level=1)
rich([("Почему 1,0 и почему это не «гарантия качества». ", True), ("Документация в docs.txt — короткие определения (машинное "
      "обучение, нейронные сети, NLP, RAG, кеширование и т. д.), вопросы из evaluate_ragas.py взяты из урока и напрямую "
      "соответствуют абзацам, а ответы gpt-4o-mini почти дословно повторяют найденный чанк. Для Faithfulness это "
      "идеальный случай: каждое утверждение ответа есть в контексте. Context Precision тоже высока: в топ-3 попадают "
      "нужные чанки, а лишние с низкой релевантностью не мешают судье. Поэтому 1,0 согласуется с тем, что система "
      "работает правильно, но не говорит, как она поведёт себя на реальной корпоративной документации: там абзацы "
      "длиннее, вопросы пользователей — свободнее, а найденные чанки часто содержат частичный ответ. Пример из урока "
      "(~0,85 / ~0,95) ближе к реальности именно потому, что эталоны и вопросы там менее «идеально подогнаны».", False)])
rich([("Что улучшить для честной оценки. ", True), ("(1) Включить Answer Relevancy (в уроке отключена из-за несовместимости "
      "embeddings API; при вызове через LLM-судью её можно вернуть с настройкой embeddings через ProxyAPI). "
      "(2) Расширить набор до 30–50 вопросов, добавить вопросы, ответа на которые в документах нет (проверка на "
      "отказ от выдумок) и вопросы с перефразировками. (3) Прогнать вручную выборочную проверку ответов человеком.", False)])
rich([("Кеш. ", True), (f"Выигрыш на повторе — {f(times[3]['seconds'])} с против {f(times[2]['seconds'])}–{f(times[0]['seconds'])} с, "
      "но ключ привязан к точной формулировке: «Что такое RAG?» и «Объясни RAG» дадут разные ключи. Нет TTL и проверки "
      "актуальности документов: если docs.txt обновится, устаревшие ответы останутся в кеше, пока его не очистить (команда clear). "
      "Для небольшой базы это приемлемо; в проде нужен TTL или семантический кеш.", False)])
rich([("Гибкость архитектуры. ", True), ("Логика поиска, кеширования и пайплайна не зависит от провайдера: в assistant_giga "
      "тот же RAGPipeline работает с другим клиентом (gigachat_client.py). Это и есть заявленная в уроке идея — "
      "меняется только модуль клиента модели. Для запуска GigaChat-версии нужны ключи Сбера (GIGACHAT_AUTH_KEY, GIGACHAT_RQUID).", False)])

doc.add_heading("8. Выводы", level=1)
rich([("1. Готовый RAG-ассистент собран и работает. ", True), ("Пользователь задаёт вопрос, система находит три релевантных "
      "чанка в ChromaDB, генерирует ответ по контексту и выдаёт его с указанием источников; повторный вопрос отдаётся из кеша.", False)])
rich([("2. Связка «векторный поиск + кеш» даёт предсказуемое поведение. ", True), ("RAG-ответ — 4–7 с, кеш — 0,02 с; кеш "
      "переживает перезапуск (SQLite), ведёт статистику и поддерживает очистку.", False)])
rich([("3. RAGAS подтверждает соответствие ответов документам (1,0 по обеим метрикам), ", True), ("но метрики измерены на "
      "небольшом наборе из 5 вопросов; для оценки на реальном корпусе нужно больше вопросов, Answer Relevancy и ручная проверка.", False)])
rich([("4. Архитектура переносима между провайдерами: ", True), ("замена OpenAI API на GigaChat сводится к замене клиента "
      "модели, остальная логика остаётся той же.", False)])

doc.add_heading("9. Проект на GitHub и состав репозитория", level=1)
rich([("Репозиторий: ", True), (REPO_URL + " (публичный).", False)])
table(["Папка", "Содержимое"], [
    ["src/", "Код проекта: assistant_api (app.py, cache.py, vector_store.py, rag_pipeline.py, evaluate_ragas.py, data/docs.txt, data/ground_truths.json), assistant_giga, requirements"],
    ["docs/", "patches.md — diff правок относительно кода урока"],
    ["results/", "Транскрипты терминала (run_cache.txt, run_vector_store.txt, run_rag_pipeline.txt, run_app.txt, run_ragas.txt), времена ответов, ragas_results.csv"],
    ["results/shots/", "Скриншоты из отчёта"],
    ["report/", "Отчёт DOCX/PDF и текст ответа на GetCourse"],
    ["tools/", "Скрипты запуска сессий, рендера скриншотов и генерации отчёта"],
], widths=[3.0, 14.0])
para("Ключи API в репозиторий не попадают: .env исключён в .gitignore, перед публикацией выполнен поиск секретов по файлам. "
     "Тот же отчёт приложен к ответу на GetCourse файлом DOCX.", size=10.5)

doc.save(OUT)
print("saved", OUT)
