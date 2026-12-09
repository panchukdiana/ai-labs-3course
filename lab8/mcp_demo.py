import json
from groq import Groq

GROQ_API_KEY = "GROQ_API_KEY"  # Встав свій робочий ключ Groq API
client = Groq(api_key=GROQ_API_KEY)

available_groq = [
    m.id for m in client.models.list().data
    if not any(skip in m.id.lower() for skip in ("whisper", "guard", "tts", "embed"))
]
LLM_MODEL = next(
    (m for m in available_groq if "llama" in m.lower() or "qwen" in m.lower()),
    available_groq[0],
)

# MCP SERVER: Надає зовнішні Tools та Resources за стандартом MCP (JSON-RPC)
class MusicStudioMCPServer:
    def __init__(self):
        self.resources = {
            "studio://equipment/microphones": (
                "Студійний парк мікрофонів: Shure SM57 (динамічний, для гітарних кабінетів), "
                "Neumann U87 (конденсаторний, вимагає +48В фантомного живлення, для вокалу)."
            )
        }

    def handle_request(self, rpc_request: dict) -> dict:
        """Обробляє стандартні MCP JSON-RPC запити: tools/list, tools/call, resources/read."""
        method = rpc_request.get("method")
        params = rpc_request.get("params", {})
        req_id = rpc_request.get("id", 1)

        if method == "tools/list":
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "tools": [
                        {
                            "name": "calc_wavelength",
                            "description": "Обчислює довжину звукової хвилі (м) у повітрі за частотою (Гц).",
                            "inputSchema": {"type": "object", "properties": {"freq_hz": {"type": "number"}}},
                        },
                        {
                            "name": "db_gain_ratio",
                            "description": "Переводить підсилення в децибелах (дБ) у кратність зміни амплітуди.",
                            "inputSchema": {"type": "object", "properties": {"db": {"type": "number"}}},
                        },
                    ]
                },
            }

        elif method == "tools/call":
            tool_name = params.get("name")
            args = params.get("arguments", {})
            if tool_name == "calc_wavelength":
                f = float(args["freq_hz"])
                output = f"Довжина хвилі для {f} Гц становить {343.0 / f:.3f} м."
            elif tool_name == "db_gain_ratio":
                db = float(args["db"])
                ratio = 10 ** (db / 20.0)
                output = f"Підсилення {db} дБ відповідає зміні амплітуди сигналу у {ratio:.2f} раза."
            else:
                output = "Невідомий інструмент"

            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {"content": [{"type": "text", "text": output}]},
            }

        elif method == "resources/read":
            uri = params.get("uri")
            text = self.resources.get(uri, "Ресурс не знайдено")
            return {"jsonrpc": "2.0", "id": req_id, "result": {"contents": [{"uri": uri, "text": text}]}}


# MCP CLIENT + AI MODEL: Взаємодія користувача з MCP Server через LLM
mcp_server = MusicStudioMCPServer()

# 1. Клієнт отримує перелік інструментів та ресурс від MCP-сервера
tools_manifest = mcp_server.handle_request({"jsonrpc": "2.0", "id": 1, "method": "tools/list"})
studio_resource = mcp_server.handle_request({
    "jsonrpc": "2.0", "id": 2, "method": "resources/read",
    "params": {"uri": "studio://equipment/microphones"}
})

user_question = "Яка довжина звукової хвилі для ноти Ля 440 Гц і який мікрофон зі студійного ресурсу взяти для вокалу?"

# 2. LLM аналізує запит, читає маніфест MCP-інструментів і формує JSON-виклик інструмента
planner_prompt = f"""Доступні MCP-інструменти: {json.dumps(tools_manifest['result']['tools'], ensure_ascii=False)}
Доступний MCP-ресурс: {studio_resource['result']['contents'][0]['text']}

Запит користувача: {user_question}
Поверни JSON для виклику потрібного MCP-інструмента: {{"name": "...", "arguments": {{...}}}}"""

tool_call_raw = client.chat.completions.create(
    model=LLM_MODEL,
    messages=[{"role": "user", "content": planner_prompt}],
    response_format={"type": "json_object"},
    temperature=0.0,
).choices[0].message.content

tool_call_data = json.loads(tool_call_raw)

# 3. MCP Client відправляє стандартизований запит tools/call на MCP Server
mcp_response = mcp_server.handle_request({
    "jsonrpc": "2.0",
    "id": 3,
    "method": "tools/call",
    "params": tool_call_data,
})
tool_result_text = mcp_response["result"]["content"][0]["text"]

# 4. Фінальна відповідь AI-моделі користувачу
final_answer = client.chat.completions.create(
    model=LLM_MODEL,
    messages=[{
        "role": "user",
        "content": (
            f"Запит: {user_question}\n"
            f"Дані з MCP-ресурсу: {studio_resource['result']['contents'][0]['text']}\n"
            f"Результат MCP-інструмента: {tool_result_text}\n"
            "Сформуй чітку фінальну відповідь українською мовою."
        ),
    }],
    temperature=0.2,
).choices[0].message.content.strip()

print("=== ДЕМОНСТРАЦІЯ РОБОТИ MCP ===")
print("1. MCP Manifest (tools/list) ->", [t["name"] for t in tools_manifest["result"]["tools"]])
print("2. Виклик від AI (tools/call) ->", tool_call_data)
print("3. Відповідь MCP Server       ->", tool_result_text)
print("4. Фінальна відповідь моделі  ->\n", final_answer)