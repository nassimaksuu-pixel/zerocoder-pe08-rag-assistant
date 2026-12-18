# Патчи относительно кода урока (diff -u orig new)

Проект урока: 5-8-final (архив из вложения урока). Оригиналы файлов сохранены как *.orig в рабочей папке;
ниже только содержательные правки (окончания строк CRLF не учитываются).

## assistant_api/app.py
```diff
--- /home/ubuntu/hw8/proj/assistant_api/app.py.orig	2026-12-18 15:25:24.093216543 +0000
+++ /home/ubuntu/hw8/proj/assistant_api/app.py	2026-12-18 15:25:24.118790826 +0000
@@ -12,10 +12,10 @@
 # Ищем .env в корне проекта (на уровень выше)
 env_path = Path(__file__).parent.parent / '.env'
 if env_path.exists():
-    load_dotenv(env_path)
+    load_dotenv(env_path, override=True)
 else:
     # Пытаемся загрузить из текущей директории
-    load_dotenv()
+    load_dotenv(override=True)
 
 
 def print_banner():
@@ -115,7 +115,7 @@
             collection_name="api_rag_collection",
             cache_db_path="api_rag_cache.db",
             data_file="data/docs.txt",
-            model="gpt-4o-mini"
+            model=os.getenv("LLM_MODEL", "gpt-4o-mini")
         )
         print("\n✅ Система готова к работе!\n")
         
```

## assistant_api/rag_pipeline.py
```diff
--- /home/ubuntu/hw8/proj/assistant_api/rag_pipeline.py.orig	2026-12-18 15:25:24.091682932 +0000
+++ /home/ubuntu/hw8/proj/assistant_api/rag_pipeline.py	2026-12-18 15:25:24.118346455 +0000
@@ -6,6 +6,8 @@
 from typing import Dict, Any, List
 import os
 from openai import OpenAI
+from dotenv import load_dotenv
+load_dotenv(override=True)  # .env перекрывает переменные окружения (ProxyAPI)
 
 from vector_store import VectorStore
 from cache import RAGCache
@@ -33,7 +35,7 @@
             raise ValueError("OPENAI_API_KEY не установлен")
         
         self.model = model
-        self.openai_client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
+        self.openai_client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"), base_url=os.getenv("OPENAI_BASE_URL") or None)
         
         # Инициализация компонентов
         print("Инициализация векторного хранилища...")
```

## assistant_api/vector_store.py
```diff
--- /home/ubuntu/hw8/proj/assistant_api/vector_store.py.orig	2026-12-18 15:25:24.088078221 +0000
+++ /home/ubuntu/hw8/proj/assistant_api/vector_store.py	2026-12-18 15:25:24.118140510 +0000
@@ -14,10 +14,10 @@
 
 env_path = Path(__file__).parent.parent / '.env'
 if env_path.exists():
-    load_dotenv(env_path)
+    load_dotenv(env_path, override=True)
 else:
     # Пытаемся загрузить из текущей директории
-    load_dotenv()
+    load_dotenv(override=True)
 
 
 class VectorStore:
@@ -49,7 +49,7 @@
             print(f"Создана новая коллекция '{collection_name}'")
         
         # OpenAI клиент для создания embeddings
-        self.openai_client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
+        self.openai_client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"), base_url=os.getenv("OPENAI_BASE_URL") or None)
     
     def _chunk_text(self, text: str, chunk_size: int = 500, overlap: int = 100) -> List[str]:
         """
@@ -267,7 +267,7 @@
         """
         response = self.openai_client.embeddings.create(
             input=text,
-            model="text-embedding-3-small"
+            model=os.getenv("EMBEDDING_MODEL", "text-embedding-3-small")
         )
         return response.data[0].embedding
     
```

## assistant_api/evaluate_ragas.py
```diff
--- /home/ubuntu/hw8/proj/assistant_api/evaluate_ragas.py.orig	2026-12-18 15:25:24.094646377 +0000
+++ /home/ubuntu/hw8/proj/assistant_api/evaluate_ragas.py	2026-12-18 15:25:47.814654853 +0000
@@ -1,42 +1,41 @@
 """
 Оценка качества RAG системы через RAGAS для assistant_api.
-Использует OpenAI API для RAG и для метрик RAGAS.
+RAG-система и метрики RAGAS используют OpenAI-совместимый API (ProxyAPI).
+
+Изменения относительно кода урока:
+- метрики RAGAS (Faithfulness, Context Precision) получают LLM через LangchainLLMWrapper
+  с base_url из .env, иначе RAGAS ходил бы напрямую в api.openai.com;
+- эталонные ответы (ground truth) читаются из data/ground_truths.json (написаны вручную
+  по data/docs.txt); если файла нет, используется прежний режим answer[:100];
+- результаты по вопросам сохраняются в ragas_results.csv.
 """
 
 import os
 import sys
+import json
+import warnings
 from pathlib import Path
 from dotenv import load_dotenv
 
+warnings.filterwarnings("ignore", category=DeprecationWarning)
+
 # Загрузка переменных окружения из .env файла
 env_path = Path(__file__).parent.parent / '.env'
 if env_path.exists():
-    load_dotenv(env_path)
+    load_dotenv(env_path, override=True)
 else:
-    load_dotenv()
+    load_dotenv(override=True)
 
 from datasets import Dataset
 from ragas import evaluate
-
-# Правильный импорт для RAGAS 0.4.x - используем классы метрик
-try:
-    # Новый способ импорта (RAGAS 0.4+)
-    from ragas.metrics._faithfulness import Faithfulness
-    from ragas.metrics._context_precision import ContextPrecision
-    faithfulness = Faithfulness
-    context_precision = ContextPrecision
-except ImportError:
-    try:
-        # Альтернативный импорт из collections
-        from ragas.metrics.collections import faithfulness, context_precision
-    except ImportError:
-        # Fallback на старый импорт
-        from ragas.metrics import faithfulness, context_precision
+from ragas.llms import LangchainLLMWrapper
+from ragas.metrics import Faithfulness, ContextPrecision
+from langchain_openai import ChatOpenAI
 
 from rag_pipeline import RAGPipeline
 
 
-# Тестовые вопросы для оценки RAG системы
+# Тестовые вопросы для оценки RAG системы (как в коде урока)
 EVALUATION_QUESTIONS = [
     "Что такое машинное обучение?",
     "Какие основные типы машинного обучения существуют?",
@@ -45,218 +44,148 @@
     "Что такое RAG и как он работает?"
 ]
 
+GT_PATH = Path(__file__).parent / "data" / "ground_truths.json"
+
+
+def make_ragas_llm() -> LangchainLLMWrapper:
+    """LLM для судьи RAGAS: та же модель, что и в RAG, но через base_url из .env."""
+    model = os.getenv("LLM_MODEL", "gpt-4o-mini")
+    chat = ChatOpenAI(
+        model=model,
+        base_url=os.getenv("OPENAI_BASE_URL") or None,
+        api_key=os.getenv("OPENAI_API_KEY"),
+        temperature=0,
+    )
+    return LangchainLLMWrapper(chat)
+
+
+def load_ground_truths() -> dict:
+    if GT_PATH.exists():
+        data = json.loads(GT_PATH.read_text(encoding="utf-8"))
+        return {q: a for q, a in data.items()}
+    return {}
+
+
+def prepare_dataset(pipeline: RAGPipeline, questions: list, gt: dict) -> Dataset:
+    """Подготовка датасета для RAGAS: question, answer, contexts, ground_truth."""
+    rows = {"question": [], "answer": [], "contexts": [], "ground_truth": []}
 
-def prepare_dataset(pipeline: RAGPipeline, questions: list) -> Dataset:
-    """
-    Подготовка датасета для RAGAS из вопросов.
-    
-    Args:
-        pipeline: RAG pipeline для получения ответов
-        questions: список вопросов для оценки
-    
-    Returns:
-        Dataset для RAGAS с полями: question, answer, contexts, ground_truth
-    """
-    questions_list = []
-    answers_list = []
-    contexts_list = []
-    ground_truths_list = []
-    
     print("[*] Получение ответов от RAG системы...\n")
-    
     for i, question in enumerate(questions, 1):
         print(f"  {i}/{len(questions)}: {question}")
-        
-        # Получаем ответ от RAG системы (без использования кеша)
         result = pipeline.query(question, use_cache=False)
-        
-        # Формируем данные для RAGAS
-        questions_list.append(question)
-        answers_list.append(result["answer"])
-        
-        # Контекст - список текстов из найденных документов
-        context_texts = [doc["text"] for doc in result["context_docs"]]
-        contexts_list.append(context_texts)
-        
-        # Ground truth - эталонный ответ (для демонстрации используем часть ответа)
-        # В реальном проекте здесь должны быть вручную подготовленные эталонные ответы
-        ground_truths_list.append(result["answer"][:100])
-        
-        print(f"     [+] Ответ получен от OpenAI API")
-    
+
+        rows["question"].append(question)
+        rows["answer"].append(result["answer"])
+        rows["contexts"].append([doc["text"] for doc in result["context_docs"]])
+        # Реальный эталон из файла; иначе — прежний режим урока (первые 100 символов ответа)
+        rows["ground_truth"].append(gt.get(question) or result["answer"][:100])
+        print("     [+] Ответ получен от API")
+
     print()
-    
-    # Создаём датасет для RAGAS
-    dataset_dict = {
-        "question": questions_list,
-        "answer": answers_list,
-        "contexts": contexts_list,
-        "ground_truth": ground_truths_list
-    }
-    
-    dataset = Dataset.from_dict(dataset_dict)
-    return dataset
+    return Dataset.from_dict(rows)
 
 
 def evaluate_rag_system():
-    """
-    Основная функция оценки RAG-системы через RAGAS.
-    
-    Процесс:
-    1. Инициализация RAG pipeline
-    2. Генерация ответов на тестовые вопросы
-    3. Подготовка датасета для RAGAS
-    4. Запуск оценки метрик
-    5. Вывод результатов
-    """
     print("=" * 70)
     print("ОЦЕНКА КАЧЕСТВА RAG-СИСТЕМЫ (API MODE) ЧЕРЕЗ RAGAS")
     print("=" * 70)
     print()
-    
-    # Проверка наличия API ключа
+
     if not os.getenv("OPENAI_API_KEY"):
         print("[ОШИБКА] OPENAI_API_KEY не установлен")
-        print("\nУстановите переменную окружения:")
-        print("  Windows (PowerShell): $env:OPENAI_API_KEY='your-key'")
-        print("  Windows (CMD): set OPENAI_API_KEY=your-key")
-        print("  Linux/Mac: export OPENAI_API_KEY='your-key'")
-        print("\nИли создайте файл .env в корне проекта с содержимым:")
-        print("  OPENAI_API_KEY=your-key-here")
         sys.exit(1)
-    
-    # Инициализация RAG pipeline
+
+    gt = load_ground_truths()
+    mode = "реальные эталонные ответы (data/ground_truths.json)" if gt else "эталон = ответ[:100] (режим урока)"
+    print(f"[*] Источник ground truth: {mode}\n")
+
     try:
         print("[*] Инициализация RAG системы (API mode)...\n")
         pipeline = RAGPipeline(
             collection_name="api_rag_collection",
             cache_db_path="api_rag_cache.db",
             data_file="data/docs.txt",
-            model="gpt-4o-mini"
+            model=os.getenv("LLM_MODEL", "gpt-4o-mini"),
         )
         print("\n[OK] RAG система готова к оценке\n")
     except Exception as e:
         print(f"[ОШИБКА] Ошибка инициализации RAG pipeline: {e}")
         sys.exit(1)
-    
-    # Подготовка датасета
+
     print("=" * 70)
-    dataset = prepare_dataset(pipeline, EVALUATION_QUESTIONS)
+    dataset = prepare_dataset(pipeline, EVALUATION_QUESTIONS, gt)
     print("=" * 70)
-    
+
     print("\n[*] Запуск оценки метрик RAGAS...")
     print("   Метрики: Faithfulness, Context Precision")
     print("   (Answer Relevancy отключена из-за несовместимости embeddings API)")
-    print("   (это займёт 1-2 минуты, так как RAGAS использует OpenAI для оценки)\n")
-    
-    # Используем только метрики, которые работают без проблем с embeddings
-    # ВАЖНО: инициализируем метрики как объекты (с круглыми скобками)
-    print("   [+] Используем базовые метрики RAGAS\n")
-    metrics_to_use = [faithfulness(), context_precision()]
-    
-    # Запускаем оценку RAGAS
+    print("   (оценка занимает 1-3 минуты: RAGAS вызывает LLM для каждого вопроса)\n")
+
+    ragas_llm = make_ragas_llm()
+    metrics_to_use = [Faithfulness(llm=ragas_llm), ContextPrecision(llm=ragas_llm)]
+
     try:
-        result = evaluate(
-            dataset=dataset,
-            metrics=metrics_to_use
-        )
+        result = evaluate(dataset=dataset, metrics=metrics_to_use, show_progress=True)
     except Exception as e:
         print(f"[ОШИБКА] Ошибка при оценке: {e}")
         sys.exit(1)
-    
-    # Обработка и вывод результатов
+
+    # Сохранение результатов по вопросам
+    df = result.to_pandas()
+    out_csv = Path(__file__).parent / "ragas_results.csv"
+    df.to_csv(out_csv, index=False, encoding="utf-8")
+    print(f"\n[+] Результаты по вопросам сохранены: {out_csv}")
+
     print("\n" + "=" * 70)
     print("РЕЗУЛЬТАТЫ ОЦЕНКИ")
     print("=" * 70)
-    
-    # Вычисляем средние значения метрик (игнорируя NaN)
+
     import math
-    
-    faithfulness_values = [
-        v for v in result['faithfulness'] 
-        if not (isinstance(v, float) and math.isnan(v))
-    ]
-    context_precision_values = [
-        v for v in result['context_precision'] 
-        if not (isinstance(v, float) and math.isnan(v))
-    ]
-    
-    avg_faithfulness = (
-        sum(faithfulness_values) / len(faithfulness_values) 
-        if faithfulness_values else 0
-    )
-    avg_context_precision = (
-        sum(context_precision_values) / len(context_precision_values) 
-        if context_precision_values else 0
-    )
-    
-    # Выводим общие метрики
+
+    def values(key):
+        vals = []
+        for v in result[key]:
+            try:
+                f = float(v)
+                if not math.isnan(f):
+                    vals.append(f)
+            except (TypeError, ValueError):
+                pass
+        return vals
+
+    f_vals, cp_vals = values("faithfulness"), values("context_precision")
+    avg_f = sum(f_vals) / len(f_vals) if f_vals else 0
+    avg_cp = sum(cp_vals) / len(cp_vals) if cp_vals else 0
+    avg_score = (avg_f + avg_cp) / 2
+
     print()
     print("[МЕТРИКИ] Средние значения:")
-    print(f"   Faithfulness (точность ответа):          {avg_faithfulness:.4f}")
-    print(f"   Context Precision (точность контекста):  {avg_context_precision:.4f}")
-    
-    # Вычисляем и выводим средний балл
-    avg_score = (avg_faithfulness + avg_context_precision) / 2
-    print(f"\n{'─'*70}")
+    print(f"   Faithfulness (точность ответа):          {avg_f:.4f}")
+    print(f"   Context Precision (точность контекста):  {avg_cp:.4f}")
+    print(f"\n{'─' * 70}")
     print(f"[ИТОГО] Средний балл: {avg_score:.4f}")
-    
-    # Оценка качества системы
+
     if avg_score >= 0.7:
         print("   Оценка: Отличное качество! [OK]")
-        print("   Система показывает высокую точность и релевантность ответов.")
     elif avg_score >= 0.5:
         print("   Оценка: Удовлетворительное качество [!]")
-        print("   Рекомендуется улучшить качество документов или промптов.")
     else:
         print("   Оценка: Требует значительного улучшения [X]")
-        print("   Необходимо пересмотреть стратегию chunking или качество данных.")
-    
-    # Выводим детали по каждому вопросу
+
     print("\n" + "=" * 70)
     print("ДЕТАЛЬНЫЕ РЕЗУЛЬТАТЫ ПО ВОПРОСАМ")
     print("=" * 70)
-    
     for i, question in enumerate(EVALUATION_QUESTIONS):
-        print(f"\n{i+1}. {question}")
-        
-        # Faithfulness
-        faith_val = result['faithfulness'][i]
-        if not (isinstance(faith_val, float) and math.isnan(faith_val)):
-            print(f"   Faithfulness:       {faith_val:.4f}")
-        else:
-            print(f"   Faithfulness:       не удалось вычислить")
-        
-        # Context Precision
-        cp_val = result['context_precision'][i]
-        if not (isinstance(cp_val, float) and math.isnan(cp_val)):
-            print(f"   Context Precision:  {cp_val:.4f}")
-        else:
-            print(f"   Context Precision:  не удалось вычислить")
-    
-    # Пояснения к метрикам
+        f_v, cp_v = df["faithfulness"][i], df["context_precision"][i]
+        print(f"\n{i + 1}. {question}")
+        print(f"   Faithfulness:       {f_v:.4f}" if isinstance(f_v, float) else "   Faithfulness:       n/a")
+        print(f"   Context Precision:  {cp_v:.4f}" if isinstance(cp_v, float) else "   Context Precision:  n/a")
+
     print("\n" + "=" * 70)
-    print("[INFO] ПОЯСНЕНИЯ К МЕТРИКАМ")
-    print("=" * 70)
-    print("""
-Faithfulness (Точность ответа):
-  Измеряет, насколько ответ соответствует предоставленному контексту.
-  Значения: 0.0 - 1.0 (1.0 = полное соответствие контексту)
-
-Context Precision (Точность контекста):
-  Измеряет качество извлечённого контекста для ответа на вопрос.
-  Значения: 0.0 - 1.0 (1.0 = идеальный контекст)
-
-ПРИМЕЧАНИЕ:
-  Answer Relevancy временно отключена из-за несовместимости embeddings API
-  в текущей версии RAGAS с langchain-openai.
-    """)
-    
-    print("=" * 70)
     print("[OK] Оценка завершена!")
     print("=" * 70 + "\n")
 
 
 if __name__ == "__main__":
     evaluate_rag_system()
-
```

## assistant_giga/
Код ветки GigaChat не изменялся (не запускался: нужны ключи Сбера GIGACHAT_AUTH_KEY и GIGACHAT_RQUID).

## Новые файлы (не входили в архив урока)
assistant_api/data/ground_truths.json — 5 эталонных ответов для RAGAS, написаны вручную по data/docs.txt.
