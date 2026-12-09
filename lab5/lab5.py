import os
import time
import chromadb
from google import genai
from google.genai import types

API_KEY = "API_KEY"

client = genai.Client(
    api_key=API_KEY,
    http_options={"timeout": 15000},
)

client = genai.Client(api_key=API_KEY)
LLM_MODEL = "gemini-3.0-flash"
EMBEDDING_MODEL = "gemini-embedding-001"

def get_embedding(text: str) -> list[float]:
    try:
        time.sleep(0.5)
        result = client.models.embed_content(
            model=EMBEDDING_MODEL,
            contents=text,
        )
        return result.embeddings[0].values
    except Exception as e:
        print(f"[Помилка embedding]: {e}")
        raise

available_models = [
    m.name.replace("models/", "")
    for m in client.models.list()
    if "generateContent" in getattr(m, "supported_actions", [])
]
print("Доступні моделі для твого ключа:", available_models)

preferred = ["gemini-3.8-flash", "gemini-3.5-flash", "gemini-3.0-flash"]
FALLBACK_MODELS = [m for m in preferred if m in available_models] + [
    m for m in available_models
    if m not in preferred and any(k in m for k in ("flash", "pro", "gemma"))
]
print("Порядок використання моделей:", FALLBACK_MODELS)


def ask_llm(prompt: str, temperature: float = 0.2) -> str:
    for model_name in FALLBACK_MODELS:
        try:
            time.sleep(2)
            response = client.models.generate_content(
                model=model_name,
                contents=prompt,
                config=types.GenerateContentConfig(temperature=temperature),
            )
            return response.text.strip()
        except Exception as e:
            err_msg = str(e)
            print(f"   [{model_name} -> помилка: {err_msg[:90]}]")
            # Якщо це 503 (тимчасове перевантаження), чекаємо 5 сек і пробуємо наступну модель
            if "503" in err_msg:
                time.sleep(5)
            continue
    return "[Помилка]: Жодна з доступних моделей не відповіла."

# ЗАВДАННЯ 2. Завантаження документів із папки docs/ та розбиття на chunks
print("\n- Завантаження документів та розбиття на фрагменти (Chunks) -")

if not os.path.exists("docs") or not os.listdir("docs"):
    raise FileNotFoundError("Папка 'docs' порожня або не існує! Спочатку запустіть create_docs.py")

chunks = []
chunk_counter = 1

for filename in sorted(os.listdir("docs")):
    if filename.endswith(".txt"):
        filepath = os.path.join("docs", filename)
        with open(filepath, "r", encoding="utf-8") as f:
            text = f.read()

        paragraphs = [p.strip() for p in text.split("\n") if p.strip()]
        title = paragraphs[0]
        for body_part in paragraphs[1:]:
            chunk_id = f"chunk_{chunk_counter:02d}"
            chunk_text = f"{title} {body_part}"
            chunks.append({
                "id": chunk_id,
                "text": chunk_text,
                "source": filename,
            })
            print(f"{chunk_id} -> {filename} | Довжина: {len(chunk_text)} символів")
            chunk_counter += 1

# ЗАВДАННЯ 3 та 4. Створення Embeddings та збереження у Vector Store (ChromaDB)
print("\n\n- Генерація Embeddings та збереження у ChromaDB -")

chroma_client = chromadb.Client()
collection = chroma_client.create_collection(name="music_knowledge_base")

for item in chunks:
    emb = get_embedding(item["text"])
    collection.add(
        ids=[item["id"]],
        embeddings=[emb],
        documents=[item["text"]],
        metadatas=[{"source": item["source"]}],
    )
    if item["id"] == "chunk_01":
        print(f"Приклад вектора для {item['id']} (перші 5 значень): {emb[:5]}... (розмірність: {len(emb)})")

print(f"Успішно збережено {collection.count()} векторних фрагментів у ChromaDB.")


def retrieve_chunks(query: str, top_k: int = 2):
    query_emb = get_embedding(query)
    results = collection.query(
        query_embeddings=[query_emb],
        n_results=top_k,
    )
    retrieved = []
    for doc, meta, dist in zip(
        results["documents"][0],
        results["metadatas"][0],
        results["distances"][0],
    ):
        retrieved.append({
            "text": doc,
            "source": meta["source"],
            "distance": round(dist, 4),
        })
    return retrieved


# ЗАВДАННЯ 5. Перевірка пошуку (Retrieval) на 5 різних запитах
print("\n\n- Перевірка векторного пошуку (Retrieval) -")

test_queries = [
    "Яка частота стандартного камертона для ноти Ля?",
    "Скільки півтонів містить чиста квінта і як будується мінорний тризвук?",
    "Який мікрофон краще взяти для запису вокалу в студії і яке живлення йому потрібне?",
    "Для чого при зведенні використовують еквалайзер?",
    "Які основні параметри має компресор?",
]
"""
for idx, q in enumerate(test_queries, start=1):
    found = retrieve_chunks(q, top_k=1)
    best = found[0]
    print(f"\n[Пошук {idx}] Запит: {q}")
    print(f" -> Джерело: {best['source']} (відстань: {best['distance']})")
    print(f" -> Знайдений фрагмент: {best['text']}")
"""
    
# ЗАВДАННЯ 6 та 7. Повний RAG-ланцюжок на 5 запитаннях
print("\n\n- Формування відповідей LLM за допомогою RAG -")


def rag_answer(question: str) -> tuple[list[dict], str]:
    retrieved_items = retrieve_chunks(question, top_k=2)
    retrieved_context = "\n\n".join(
        [f"[Джерело: {item['source']}]: {item['text']}" for item in retrieved_items]
    )

    rag_prompt = f"""Використовуючи виключно наведений нижче контекст, дай чітку та точну відповідь на запитання користувача.
Не використовуй сторонні знання. Якщо відповіді на запитання немає в контексті, прямо повідом про це.

Контекст:
{retrieved_context}

Запитання:
{question}"""

    answer = ask_llm(rag_prompt, temperature=0.1)
    return retrieved_items, answer


for idx, q in enumerate(test_queries, start=1):
    items, answer = rag_answer(q)
    sources_str = ", ".join(sorted(set(i["source"] for i in items)))
    print(f"\n--- Запитання №{idx}: {q}")
    print(f"Знайдене джерело: {sources_str}")
    print(f"Головний фрагмент: {items[0]['text'][:110]}...")
    print(f"Відповідь LLM (RAG): {answer}")


print("\n\n- Перевірка запиту, відповіді на який НЕМАЄ в базі -")

out_of_scope_question = "Хто винайшов перший цифровий синтезатор Yamaha DX7 і в якому році?"
items_oos, answer_oos = rag_answer(out_of_scope_question)

print(f"Запит: {out_of_scope_question}")
print(f"Найближчий знайдений фрагмент ({items_oos[0]['source']}): {items_oos[0]['text'][:100]}...")
print(f"Відповідь RAG-системи: {answer_oos}")


# ДОДАТКОВЕ ЗАВДАННЯ: Порівняння LLM БЕЗ RAG та LLM З RAG
print("\n\n- Порівняння відповідей LLM без RAG та з RAG -")

comparison_question = "Який мікрофон у нашій базі рекомендується для гітарних підсилювачів і навіщо потрібен поп-фільтр?"

no_rag_answer = ask_llm(comparison_question, temperature=0.3)
_, with_rag_answer = rag_answer(comparison_question)

print(f"Запитання: {comparison_question}\n")
print(f"[1. Відповідь LLM БЕЗ RAG]:\n{no_rag_answer}\n")
print(f"[2. Відповідь LLM З RAG]:\n{with_rag_answer}\n")