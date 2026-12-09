import json
import math
import time
from groq import Groq

GROQ_API_KEY = "GROQ_API_KEY" 
client = Groq(api_key=GROQ_API_KEY)

available_groq = [
    m.id for m in client.models.list().data
    if not any(skip in m.id.lower() for skip in ("whisper", "guard", "tts", "embed"))
]
LLM_MODEL = next(
    (m for m in available_groq if "llama" in m.lower() or "qwen" in m.lower()),
    available_groq[0],
)
print(f"Використовується модель: {LLM_MODEL}\n")

# ЗАВДАННЯ 2. Зовнішні інструменти (Tools)
# обчислення математичних виразів та результатів базових функції (sqrt, pow, round)
def tool_calculator(expression: str) -> str:
    try:
        allowed_names = {"sqrt": math.sqrt, "pow": pow, "round": round, "abs": abs}
        result = eval(expression, {"__builtins__": {}}, allowed_names)
        return str(round(result, 4) if isinstance(result, float) else result)
    except Exception as e:
        return f"Помилка обчислення ({expression}): {e}"

# за частотою звуку в Гц обчислює період коливань (мс) та довжину хвилі в повітрі (м)
def tool_acoustic_converter(freq_hz: str) -> str:
    try:
        f = float(str(freq_hz).replace(",", ".").strip())
        if f <= 0:
            return "Помилка: частота повинна бути більшою за 0 Гц."
        period_ms = (1.0 / f) * 1000.0  
        wavelength_m = 343.0 / f      
        return (
            f"Для частоти {f} Гц: період коливань T = {period_ms:.3f} мс, "
            f"довжина звукової хвилі λ = {wavelength_m:.3f} м."
        )
    except Exception as e:
        return f"Помилка конвертації частоти ({freq_hz}): {e}"

TOOLS_REGISTRY = {
    "Calculator": tool_calculator,
    "AcousticConverter": tool_acoustic_converter,
}


# ЗАВДАННЯ 3, 4 та 5. Клас АІ-агента з Плануванням, Інструментами та Memory
class StudentAssistantAgent:
    def __init__(self, model: str):
        self.model = model
        self.memory: list[dict[str, str]] = [] 

    def _call_llm(self, messages: list[dict], json_mode: bool = False) -> str:
        time.sleep(0.5)
        kwargs = {
            "model": self.model,
            "messages": messages,
            "temperature": 0.1,
        }
        if json_mode:
            kwargs["response_format"] = {"type": "json_object"}

        response = client.chat.completions.create(**kwargs)
        return response.choices[0].message.content.strip()
    
    # - Етап 1: аналіз запиту (з урахуванням Memory), формування плану та вибір інструмента
    def plan_and_decide(self, user_query: str) -> dict:
        system_prompt = """Ти — модуль планування АІ-агента «Помічник студента».
Твоє завдання — проаналізувати запит користувача (враховуючи історію попередніх повідомлень), скласти покроковий план дій та вирішити, чи потрібен зовнішній інструмент.

Доступні інструменти:
1. "Calculator" — для будь-яких арифметичних обчислень, середнього значення, відсотків, коренів.
   Параметр tool_input: чистий математичний вираз мовою Python (наприклад: "(12 + 18 + 25 + 30) / 4" або "sqrt(144)").
2. "AcousticConverter" — для розрахунку періоду коливань та довжини хвилі за заданою частотою звуку в герцах (Гц).
   Параметр tool_input: лише число частоти в Гц (наприклад: "440").
3. "None" — якщо інструмент не потрібен (теоретичне пояснення, поради, робота з текстом).

Поверни відповідь ВИКЛЮЧНО у форматі JSON з такими ключами:
{
  "plan": ["Крок 1...", "Крок 2...", "Крок 3..."],
  "tool": "Calculator" | "AcousticConverter" | "None",
  "tool_input": "аргумент для інструмента або порожній рядок"
}"""

        messages = [{"role": "system", "content": system_prompt}]
        messages.extend(self.memory[-6:])
        messages.append({"role": "user", "content": user_query})

        raw_plan = self._call_llm(messages, json_mode=True)
        try:
            return json.loads(raw_plan)
        except json.JSONDecodeError:
            return {
                "plan": ["1. Проаналізувати запит", "2. Сформувати текстову відповідь"],
                "tool": "None",
                "tool_input": "",
            }

    def run(self, user_query: str) -> dict:
        # 1. Планування та вибір інструмента
        decision = self.plan_and_decide(user_query)
        plan_steps = decision.get("plan", [])
        chosen_tool = decision.get("tool", "None")
        tool_input = str(decision.get("tool_input", "")).strip()

        # 2. Виконання інструмента (якщо потрібен)
        tool_output = "Інструмент не використовувався"
        if chosen_tool in TOOLS_REGISTRY and tool_input:
            tool_output = TOOLS_REGISTRY[chosen_tool](tool_input)

        # 3. Формування остаточної відповіді з урахуванням Memory та результату інструмента
        final_system = (
            "Ти — АІ-агент «Помічник студента». Відповідай чітко, зрозуміло та українською мовою. "
            "Обов'язково спирайся на історію діалогу та результат роботи інструмента (якщо він викликався)."
        )
        messages = [{"role": "system", "content": final_system}]
        messages.extend(self.memory[-6:])

        augmented_prompt = f"Запит користувача: {user_query}"
        if chosen_tool != "None":
            augmented_prompt += (
                f"\n\n[Системна інформація: викликано інструмент '{chosen_tool}' "
                f"із параметром '{tool_input}'. Результат: {tool_output}]"
            )

        messages.append({"role": "user", "content": augmented_prompt})
        final_answer = self._call_llm(messages, json_mode=False)

        # 4. Збереження взаємодії в Memory
        self.memory.append({"role": "user", "content": user_query})
        self.memory.append({"role": "assistant", "content": final_answer})

        return {
            "query": user_query,
            "plan": plan_steps,
            "tool": chosen_tool,
            "tool_input": tool_input,
            "tool_output": tool_output,
            "answer": final_answer,
        }

# ЗАВДАННЯ 5 і 6. Перевірка Memory (3 послідовні репліки) та 5 тестових сценаріїв
agent = StudentAssistantAgent(model=LLM_MODEL)

# для першого сценарію просте питання + меморі порожня;
# друге використовує інстумент + меморі;
# третє багатокрокове завдання + меморі;
# четверте запитання на основі попереднього контексту (меморі);
# п'яте перевірка обмежень (ділення на нуль / некоректні дані) + меморі.

test_scenarios = [
    ("1. Просте питання (без інструмента)", "Я зараз вивчаю тему «Звукові хвилі та частота». Поясни коротко, що таке частота звуку."),
    ("2. Задача з інструментом + Memory", "Обчисли період коливань і довжину хвилі для стандартного камертона 440 Гц."),
    ("3. Складне багатокрокове завдання", "Обчисли середнє арифметичне частот 110, 220, 440 і 880 Гц та поясни, чому кожна наступна частота вдвічі більша за попередню."),
    ("4. Запит на основі Memory (3-тє повідомлення)", "Склади 2 короткі тестові запитання для самоперевірки за темою, яку я назвав на початку нашої розмови."),
    ("5. Перевірка обмежень / помилки", "Обчисли вираз (250 + 50) / 0 за допомогою калькулятора та поясни результат."),
]

print("- ТЕСТУВАННЯ АІ-АГЕНТА «Помічник студента» -")

for title, query in test_scenarios:
    res = agent.run(query)
    print(f"\n>> {title}")
    print(f"Запит       : {res['query']}")
    print(f"План дій    : {' -> '.join(res['plan'])}")
    print(f"Інструмент  : {res['tool']} (вхід: '{res['tool_input']}')")
    print(f"Рез. інстр. : {res['tool_output']}")
    print(f"Відповідь   : {res['answer']}")
    print("-" * 85)