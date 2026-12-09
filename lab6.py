import time
import chromadb
from groq import Groq

GROQ_API_KEY = "GROQ_API_KEY" 
client = Groq(api_key=GROQ_API_KEY)
available_groq = [
    m.id for m in client.models.list().data
    if not any(skip in m.id.lower() for skip in ("whisper", "guard", "tts", "embed"))
]
print("Доступні моделі Groq:", available_groq)
LLM_MODEL = next(
    (m for m in available_groq if "llama" in m.lower() or "qwen" in m.lower()),
    available_groq[0],
)
print("Обрана модель:", LLM_MODEL)


def ask_llm(prompt: str, temperature: float = 0.0) -> str:
    try:
        time.sleep(0.5)
        chat_completion = client.chat.completions.create(
            messages=[{"role": "user", "content": prompt}],
            model=LLM_MODEL,
            temperature=temperature,
        )
        return chat_completion.choices[0].message.content.strip().lower().rstrip(".")
    except Exception as e:
        return f"[помилка]: {str(e)}"

# ЗАВДАННЯ 1. Вибір задачі та тестовий набір даних
# Категорії: акустика, теорія музики, звукозапис, зведення
test_dataset = [
    ("Частота коливань звукової хвилі вимірюється в герцах і визначає висоту тону.", "акустика"),
    ("Мажорний тризвук складається з великої та малої терції.", "теорія музики"),
    ("Для запису вокалу в студії використовують конденсаторний мікрофон із живленням +48 В.", "звукозапис"),
    ("Компресор зменшує динамічний діапазон сигналу за допомогою параметрів Threshold і Ratio.", "зведення"),
    ("Для зняття звуку з гітарного кабінету ставлять динамічний SM57 під кутом до дифузора.", "звукозапис"),
    ("Щоб бочка не конфліктувала з басом у міксі, вирізають резонанси на 60 Гц.", "зведення"),
]

# ЗАВДАННЯ 2. Prompt Engineering (Zero-shot інструкція)
def classify_prompt_engineering(text: str) -> str:
    prompt = f"""Визнач категорію наведеного музичного тексту.
Можливі категорії: акустика, теорія музики, звукозапис, зведення.
Поверни ЛИШЕ одну точну назву категорії з переліку без пояснень та розділових знаків.

Текст: {text}"""
    return ask_llm(prompt)

# ЗАВДАННЯ 3. RAG (Локальна ChromaDB без зовнішніх API)
print("Ініціалізація локальної векторної бази знань для RAG...")

kb_documents = [
    {
        "id": "kb_1",
        "category": "акустика",
        "text": "Категорія: акустика. Опис: фізичні властивості звуку, частота хвилі в герцах (Гц), висота тону, гучність у децибелах, тембр, обертони, гармоніки, резонанс.",
    },
    {
        "id": "kb_2",
        "category": "теорія музики",
        "text": "Категорія: теорія музики. Опис: музичні інтервали, півтони, чиста квінта, побудова акордів, мажорний та мінорний тризвуки, пауер-акорди, гами та лади.",
    },
    {
        "id": "kb_3",
        "category": "звукозапис",
        "text": "Категорія: звукозапис. Опис: студійні мікрофони, конденсаторні та динамічні моделі (зокрема Shure SM57), фантомне живлення +48 В, поп-фільтр, запис вокалу та гітарних кабінетів.",
    },
    {
        "id": "kb_4",
        "category": "зведення",
        "text": "Категорія: зведення. Опис: мікшування треків, еквалайзер (EQ), усунення частотних конфліктів між бочкою та басом, компресор, параметри Threshold, Ratio, Attack та Release.",
    },
]

chroma_client = chromadb.Client()
collection = chroma_client.create_collection(name="lab6_classification_kb")

collection.add(
    ids=[doc["id"] for doc in kb_documents],
    documents=[doc["text"] for doc in kb_documents],
    metadatas=[{"category": doc["category"]} for doc in kb_documents],
)


def classify_rag(text: str) -> str:
    results = collection.query(query_texts=[text], n_results=1)
    retrieved_context = results["documents"][0][0]

    prompt = f"""На основі довідкового контексту з бази знань визнач категорію тексту.
Можливі категорії: акустика, теорія музики, звукозапис, зведення.
Поверни ЛИШЕ назву категорії без пояснень.

Довідковий контекст:
{retrieved_context}

Текст для класифікації: {text}"""
    return ask_llm(prompt)

# ЗАВДАННЯ 4. Імітація Fine-tuning (Few-shot навчання на прикладах)
def classify_few_shot(text: str) -> str:
    prompt = f"""Ти — класифікатор музичних текстів. Вивчи приклади нижче та визнач категорію для останнього тексту. Поверни лише назву категорії.

Текст: Стандартний камертон налаштований на ноту Ля з частотою 440 Гц.
Категорія: акустика

Текст: Велика терція містить чотири півтони.
Категорія: теорія музики

Текст: Поп-фільтр захищає мембрану від вибухових приголосних під час запису.
Категорія: звукозапис

Текст: Еквалайзер дозволяє послабити небажані частоти в міксі.
Категорія: зведення

Текст: {text}
Категорія:"""
    return ask_llm(prompt)


# ЗАВДАННЯ 5. Порівняння
print("- Порівняння (Prompt Engineering vs RAG vs Імітація Fine-tuning) -")

correct_counts = {"prompt": 0, "rag": 0, "finetune": 0}
total = len(test_dataset)

for idx, (sample, expected) in enumerate(test_dataset, start=1):
    res_prompt = classify_prompt_engineering(sample)
    res_rag = classify_rag(sample)
    res_ft = classify_few_shot(sample)

    if res_prompt == expected:
        correct_counts["prompt"] += 1
    if res_rag == expected:
        correct_counts["rag"] += 1
    if res_ft == expected:
        correct_counts["finetune"] += 1

    print(f"\n[{idx}] Текст: {sample}")
    print(f"    Очікувана категорія : {expected}")
    print(f"    1. Prompt Eng.      : {res_prompt} {'(+)' if res_prompt == expected else '(-)'}")
    print(f"    2. RAG              : {res_rag} {'(+)' if res_rag == expected else '(-)'}")
    print(f"    3. Імітація FT      : {res_ft} {'(+)' if res_ft == expected else '(-)'}")

acc_prompt = (correct_counts["prompt"] / total) * 100
acc_rag = (correct_counts["rag"] / total) * 100
acc_ft = (correct_counts["finetune"] / total) * 100

print("\n\nПІДСУМКИ ТОЧНОСТІ (ACCURACY):")
print(f"1. Prompt Engineering  : {correct_counts['prompt']}/{total} ({acc_prompt:.1f}%)")
print(f"2. RAG                 : {correct_counts['rag']}/{total} ({acc_rag:.1f}%)")
print(f"3. Імітація Fine-tuning: {correct_counts['finetune']}/{total} ({acc_ft:.1f}%)")
