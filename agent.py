import json
from llm import chat_completion
from tools import TOOL_FUNCTIONS, TOOLS_SCHEMA
from prompts import AGENT_SYSTEM_PROMPT

MAX_ITERATIONS = 10


class JobHunterAgent:
    """手写 ReAct Agent，通过 function calling 实现工具调用"""

    def __init__(self):
        self.system_prompt = AGENT_SYSTEM_PROMPT
        self.tools = TOOLS_SCHEMA
        self.tool_functions = TOOL_FUNCTIONS

    def run(self, user_input: str, jd_text: str | None = None) -> str:
        """执行 ReAct 循环，返回最终回复"""
        messages = [
            {"role": "system", "content": self.system_prompt},
            {"role": "user", "content": self._build_user_message(user_input, jd_text)},
        ]

        for i in range(MAX_ITERATIONS):
            result = chat_completion(messages, tools=self.tools)
            message = result["message"]

            # 没有工具调用 → 最终回复
            if not message.tool_calls:
                return message.content or "分析完成，但未生成回复内容。"

            # 有工具调用 → 逐个执行
            # 将 assistant 消息加入历史
            messages.append({
                "role": "assistant",
                "content": message.content or "",
                "tool_calls": [
                    {
                        "id": tc.id,
                        "type": "function",
                        "function": {
                            "name": tc.function.name,
                            "arguments": tc.function.arguments,
                        },
                    }
                    for tc in message.tool_calls
                ],
            })

            # 执行每个工具调用
            for tool_call in message.tool_calls:
                func_name = tool_call.function.name
                func_args = json.loads(tool_call.function.arguments)

                # 如果工具需要 jd_text 但参数里没有，自动注入
                if jd_text and "jd_text" in self._get_tool_params(func_name) and "jd_text" not in func_args:
                    func_args["jd_text"] = jd_text

                # 执行工具
                observation = self._execute_tool(func_name, func_args)

                # 工具结果作为 observation 追加
                messages.append({
                    "role": "tool",
                    "tool_call_id": tool_call.id,
                    "content": observation,
                })

        return "已达到最大执行轮次，请简化你的请求后重试。"

    def run_single_tool(self, tool_name: str, jd_text: str = "", **kwargs) -> str:
        """直接调用单个工具，不走 Agent 循环，UI 直接调用时用"""
        if tool_name not in self.tool_functions:
            return f"工具 {tool_name} 不存在"

        func = self.tool_functions[tool_name]
        if "jd_text" in self._get_tool_params(tool_name):
            kwargs["jd_text"] = jd_text
        return func(**kwargs)

    def _build_user_message(self, user_input: str, jd_text: str | None) -> str:
        """构造用户消息，自动附带 JD 内容"""
        if jd_text:
            return f"{user_input}\n\n---\n以下是 JD 内容：\n{jd_text}"
        return user_input

    def _execute_tool(self, func_name: str, func_args: dict) -> str:
        """安全执行工具函数"""
        if func_name not in self.tool_functions:
            return f"未知工具：{func_name}"
        try:
            func = self.tool_functions[func_name]
            result = func(**func_args)
            return result
        except Exception as e:
            return f"工具 {func_name} 执行出错：{str(e)}"

    def _get_tool_params(self, tool_name: str) -> list[str]:
        """获取工具的参数名列表"""
        for tool in self.tools:
            if tool["function"]["name"] == tool_name:
                return list(tool["function"]["parameters"].get("properties", {}).keys())
        return []