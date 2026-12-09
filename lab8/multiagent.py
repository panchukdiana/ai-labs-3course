import time
from groq import Groq

GROQ_API_KEY = "GROQ_API_KEY"  
client = Groq(api_key=GROQ_API_KEY)

available_groq = [
    m.id for m in client.models.list().data
    if not any(skip in m.id.lower() for skip in ("whisper", "guard", "tts", "embed", "orpheus"))
]
print("Доступні чат-моделі:", available_groq)

LLM_MODEL = next(
    (m for m in available_groq if any(k in m.lower() for k in ("llama", "qwen", "gpt", "gemma", "deepseek"))),
    available_groq[0],
)
print(f"Використовується модель: {LLM_MODEL}\n")  


def ask_agent(system_role: str, user_content: str, temperature: float = 0.2) -> str:
    for attempt in range(1, 4):
        try:
            time.sleep(3)  
            response = client.chat.completions.create(
                model=LLM_MODEL,
                messages=[
                    {"role": "system", "content": system_role},
                    {"role": "user", "content": user_content},
                ],
                temperature=temperature,
                max_tokens=450, 
            )
            return response.choices[0].message.content.strip()
        except Exception as e:
            if "429" in str(e) and attempt < 3:
                print("   [Ліміт токенів за хвилину, чекаю 25 секунд...]")
                time.sleep(25)
            else:
                raise

# ЗАВДАННЯ 2–4. Спеціалізовані агенти (Планувальник, Виконавець, Перевіряльник)
class PlannerAgent:
    """Агент 1: Розбиває складну навчальну задачу на послідовні підзадачі."""
    def run(self, topic: str) -> str:
        role = (
            "Ти — Агент-планувальник навчального курсу. Отримавши тему, склади чіткий "
            "структурований план із 3 підзадач для підготовки конспекту: "
            "1) Ключові терміни; 2) Теоретичне пояснення; 3) 2 контрольні запитання з відповідями. "
            "Виводь лише стислий нумерований план."
        )
        return ask_agent(role, f"Тема заняття: {topic}")


class ExecutorAgent:
    """Агент 2: Виконує підзадачі згідно з отриманим планом."""
    def run(self, topic: str, plan: str) -> str:
        role = (
            "Ти — Агент-виконавець (викладач музичної акустики та звукотехніки). "
            "Строго за наданим планом сформуй навчальний матеріал: визнач терміни, "
            "поясни принцип роботи та склади 2 тестові запитання з правильними відповідями. "
            "Пиши лаконічно, точно й українською мовою."
        )
        prompt = f"Тема: {topic}\n\nПлан від Планувальника:\n{plan}"
        return ask_agent(role, prompt)


class ReviewerAgent:
    """Агент 3: Перевіряє результат Виконавця на фактичні помилки та повноту."""
    def run(self, topic: str, plan: str, draft_material: str) -> tuple[str, str]:
        role = (
            "Ти — Агент-перевіряльник (науковий редактор). Перевір чернетку навчального матеріалу "
            "на відповідність плану, фізичну/музичну точність і зрозумілість. "
            "Спершу напиши блок 'ВЕРДИКТ ПЕРЕВІРКИ:' (1-2 речення про якість або виправлені неточності), "
            "а потім після рядка '---ФІНАЛ---' виведи відредагований остаточний навчальний матеріал."
        )
        prompt = f"Тема: {topic}\n\nПлан:\n{plan}\n\nЧернетка Виконавця:\n{draft_material}"
        full_reply = ask_agent(role, prompt)

        if "\t- ФІНАЛ -" in full_reply:
            verdict, final_text = full_reply.split("---ФІНАЛ---", 1)
            return verdict.strip(), final_text.strip()
        return "Перевірку пройдено без критичних зауважень.", full_reply


class MultiAgentSystem:
    def __init__(self):
        self.planner = PlannerAgent()
        self.executor = ExecutorAgent()
        self.reviewer = ReviewerAgent()

    def process(self, topic: str) -> dict:
        start_time = time.time()
        plan = self.planner.run(topic)
        draft = self.executor.run(topic, plan)
        review_verdict, final_output = self.reviewer.run(topic, plan, draft)
        elapsed = round(time.time() - start_time, 2)

        return {
            "topic": topic,
            "plan": plan,
            "draft": draft,
            "verdict": review_verdict,
            "final": final_output,
            "time": elapsed,
        }


# ЗАВДАННЯ 5. Тестування мультиагентної системи на 3 різних задачах
mas = MultiAgentSystem()
test_topics = [
    "Фізичні властивості звуку: частота, амплітуда та тембр",
    "Принцип роботи конденсаторного мікрофона та фантомне живлення +48 В",
    "Динамічна обробка сигналу: призначення та параметри компресора",
]

print("ЗАВДАННЯ 5: ТЕСТУВАННЯ МУЛЬТИАГЕНТНОЇ СИСТЕМИ (3 ЗАДАЧІ)")
print("-" * 85)

mas_results = []
for idx, topic in enumerate(test_topics, start=1):
    res = mas.process(topic)
    mas_results.append(res)
    print(f"\n>>> ЗАДАЧА №{idx}: {topic} (Час виконання: {res['time']} с)")
    print(f"[1. План Планувальника]:\n{res['plan']}\n")
    print(f"[2. Чернетка Виконавця (скорочено)]:\n{res['draft'][:220]}...\n")
    print(f"[3. Висновок Перевіряльника]:\n{res['verdict']}\n")
    print(f"[4. Фінальний результат]:\n{res['final']}")
    print("-" * 85)

# ЗАВДАННЯ 6. Порівняння одного агента та мультиагентної системи
print("\n" + "-" * 85)
print("ЗАВДАННЯ 6: ПОРІВНЯННЯ (ОДИН АГЕНТ vs МУЛЬТИАГЕНТНА СИСТЕМА)")
print("-" * 85)

compare_topic = test_topics[0]
t0 = time.time()
single_agent_result = ask_agent(
    "Ти — помічник викладача. Підготуй короткий конспект теми, пояснення та 2 тести з відповідями.",
    f"Тема: {compare_topic}",
)
single_time = round(time.time() - t0, 2)

print(f"Тема порівняння: {compare_topic}")
print(f"1. Один агент (1 виклик LLM)          -> Час: {single_time} с | Довжина тексту: {len(single_agent_result)} симв.")
print(f"2. Мультиагентна система (3 виклики)  -> Час: {mas_results[0]['time']} с | Довжина тексту: {len(mas_results[0]['final'])} симв.")