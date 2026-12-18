#!/bin/bash
set -e
cd /home/ubuntu/hw8
PY=/usr/bin/python3
D=/home/ubuntu/hw8/deliverables
S=$D/shots
r() { $PY render_shot.py "$1" "$2" "$3" "$4" "$5" "$S/$6.html" "$S/$6.png" 1500 "$7"; }
r "Модуль кеша: самопроверка (SQLite)" "python cache.py" $D/run_cache.txt 1 0 fig1_cache "cache.py · тест"
r "Векторное хранилище: индексация документов и поиск (ChromaDB)" "python vector_store.py" $D/run_vector_store.txt 1 0 fig2_vector "15 чанков · поиск top-3"
r "RAG pipeline: первый запрос (кеш пуст)" "python rag_pipeline.py" $D/run_rag_pipeline.txt 1 30 fig3_pipeline "кеш: промах · ответ по 3 чанкам"
r "RAG pipeline: повторный запрос из кеша и статистика" "python rag_pipeline.py" $D/run_rag_pipeline.txt 60 81 fig4_pipeline_cache "повтор: из кеша"
r "Консольный ассистент: вопрос 1 (RAG, 3 чанка)" "python app.py" $D/run_app.txt 22 58 fig5_app_q1 "Ответ 1: 6,77 с · кеш: промах"
r "Консольный ассистент: вопрос 2 и 3 (RAG)" "python app.py" $D/run_app.txt 59 119 fig6_app_q2q3 "Ответы 2-3: 4,76 с / 4,06 с · промахи"
r "Консольный ассистент: повтор вопроса (кеш) и статистика" "python app.py" $D/run_app.txt 120 163 fig7_app_cache "Повтор: 0,02 с · источник КЕШ"
echo ALL SHOTS DONE
