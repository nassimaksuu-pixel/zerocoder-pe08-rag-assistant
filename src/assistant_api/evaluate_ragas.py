"""
Оценка качества RAG системы через RAGAS для assistant_api.
RAG-система и метрики RAGAS используют OpenAI-совместимый API (ProxyAPI).

Изменения относительно кода урока:
- метрики RAGAS (Faithfulness, Context Precision) получают LLM через LangchainLLMWrapper
  с base_url из .env, иначе RAGAS ходил бы напрямую в api.openai.com;
- эталонные ответы (ground truth) читаются из data/ground_truths.json (написаны вручную
  по data/docs.txt); если файла нет, используется прежний режим answer[:100];
- результаты по вопросам сохраняются в ragas_results.csv.
"""

import os
import sys
import json
import warnings
from pathlib import Path
from dotenv import load_dotenv

warnings.filterwarnings("ignore", category=DeprecationWarning)

# Загрузка переменных окружения из .env файла
env_path = Path(__file__).parent.parent / '.env'
if env_path.exists():
    load_dotenv(env_path, override=True)
else:
    load_dotenv(override=True)

from datasets import Dataset
from ragas import evaluate
from ragas.llms import LangchainLLMWrapper
from ragas.metrics import Faithfulness, ContextPrecision
from langchain_openai import ChatOpenAI

from rag_pipeline import RAGPipeline


# Тестовые вопросы для оценки RAG системы (как в коде урока)
EVALUATION_QUESTIONS = [
    "Что такое машинное обучение?",
    "Какие основные типы машинного обучения существуют?",
    "Что такое нейронная сеть?",
    "Как работают трансформеры в NLP?",
    "Что такое RAG и как он работает?"
]

GT_PATH = Path(__file__).parent / "data" / "ground_truths.json"


def make_ragas_llm() -> LangchainLLMWrapper:
    """LLM для судьи RAGAS: та же модель, что и в RAG, но через base_url из .env."""
    model = os.getenv("LLM_MODEL", "gpt-4o-mini")
    chat = ChatOpenAI(
        model=model,
        base_url=os.getenv("OPENAI_BASE_URL") or None,
        api_key=os.getenv("OPENAI_API_KEY"),
        temperature=0,
    )
    return LangchainLLMWrapper(chat)


def load_ground_truths() -> dict:
    if GT_PATH.exists():
        data = json.loads(GT_PATH.read_text(encoding="utf-8"))
        return {q: a for q, a in data.items()}
    return {}


def prepare_dataset(pipeline: RAGPipeline, questions: list, gt: dict) -> Dataset:
    """Подготовка датасета для RAGAS: question, answer, contexts, ground_truth."""
    rows = {"question": [], "answer": [], "contexts": [], "ground_truth": []}

    print("[*] Получение ответов от RAG системы...\n")
    for i, question in enumerate(questions, 1):
        print(f"  {i}/{len(questions)}: {question}")
        result = pipeline.query(question, use_cache=False)

        rows["question"].append(question)
        rows["answer"].append(result["answer"])
        rows["contexts"].append([doc["text"] for doc in result["context_docs"]])
        # Реальный эталон из файла; иначе — прежний режим урока (первые 100 символов ответа)
        rows["ground_truth"].append(gt.get(question) or result["answer"][:100])
        print("     [+] Ответ получен от API")

    print()
    return Dataset.from_dict(rows)


def evaluate_rag_system():
    print("=" * 70)
    print("ОЦЕНКА КАЧЕСТВА RAG-СИСТЕМЫ (API MODE) ЧЕРЕЗ RAGAS")
    print("=" * 70)
    print()

    if not os.getenv("OPENAI_API_KEY"):
        print("[ОШИБКА] OPENAI_API_KEY не установлен")
        sys.exit(1)

    gt = load_ground_truths()
    mode = "реальные эталонные ответы (data/ground_truths.json)" if gt else "эталон = ответ[:100] (режим урока)"
    print(f"[*] Источник ground truth: {mode}\n")

    try:
        print("[*] Инициализация RAG системы (API mode)...\n")
        pipeline = RAGPipeline(
            collection_name="api_rag_collection",
            cache_db_path="api_rag_cache.db",
            data_file="data/docs.txt",
            model=os.getenv("LLM_MODEL", "gpt-4o-mini"),
        )
        print("\n[OK] RAG система готова к оценке\n")
    except Exception as e:
        print(f"[ОШИБКА] Ошибка инициализации RAG pipeline: {e}")
        sys.exit(1)

    print("=" * 70)
    dataset = prepare_dataset(pipeline, EVALUATION_QUESTIONS, gt)
    print("=" * 70)

    print("\n[*] Запуск оценки метрик RAGAS...")
    print("   Метрики: Faithfulness, Context Precision")
    print("   (Answer Relevancy отключена из-за несовместимости embeddings API)")
    print("   (оценка занимает 1-3 минуты: RAGAS вызывает LLM для каждого вопроса)\n")

    ragas_llm = make_ragas_llm()
    metrics_to_use = [Faithfulness(llm=ragas_llm), ContextPrecision(llm=ragas_llm)]

    try:
        result = evaluate(dataset=dataset, metrics=metrics_to_use, show_progress=True)
    except Exception as e:
        print(f"[ОШИБКА] Ошибка при оценке: {e}")
        sys.exit(1)

    # Сохранение результатов по вопросам
    df = result.to_pandas()
    out_csv = Path(__file__).parent / "ragas_results.csv"
    df.to_csv(out_csv, index=False, encoding="utf-8")
    print(f"\n[+] Результаты по вопросам сохранены: {out_csv}")

    print("\n" + "=" * 70)
    print("РЕЗУЛЬТАТЫ ОЦЕНКИ")
    print("=" * 70)

    import math

    def values(key):
        vals = []
        for v in result[key]:
            try:
                f = float(v)
                if not math.isnan(f):
                    vals.append(f)
            except (TypeError, ValueError):
                pass
        return vals

    f_vals, cp_vals = values("faithfulness"), values("context_precision")
    avg_f = sum(f_vals) / len(f_vals) if f_vals else 0
    avg_cp = sum(cp_vals) / len(cp_vals) if cp_vals else 0
    avg_score = (avg_f + avg_cp) / 2

    print()
    print("[МЕТРИКИ] Средние значения:")
    print(f"   Faithfulness (точность ответа):          {avg_f:.4f}")
    print(f"   Context Precision (точность контекста):  {avg_cp:.4f}")
    print(f"\n{'─' * 70}")
    print(f"[ИТОГО] Средний балл: {avg_score:.4f}")

    if avg_score >= 0.7:
        print("   Оценка: Отличное качество! [OK]")
    elif avg_score >= 0.5:
        print("   Оценка: Удовлетворительное качество [!]")
    else:
        print("   Оценка: Требует значительного улучшения [X]")

    print("\n" + "=" * 70)
    print("ДЕТАЛЬНЫЕ РЕЗУЛЬТАТЫ ПО ВОПРОСАМ")
    print("=" * 70)
    for i, question in enumerate(EVALUATION_QUESTIONS):
        f_v, cp_v = df["faithfulness"][i], df["context_precision"][i]
        print(f"\n{i + 1}. {question}")
        print(f"   Faithfulness:       {f_v:.4f}" if isinstance(f_v, float) else "   Faithfulness:       n/a")
        print(f"   Context Precision:  {cp_v:.4f}" if isinstance(cp_v, float) else "   Context Precision:  n/a")

    print("\n" + "=" * 70)
    print("[OK] Оценка завершена!")
    print("=" * 70 + "\n")


if __name__ == "__main__":
    evaluate_rag_system()
