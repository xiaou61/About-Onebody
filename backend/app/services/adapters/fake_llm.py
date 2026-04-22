class FakeLLM:
    def generate(self, *, system_prompt: str, user_message: str) -> str:
        if "海边" in system_prompt or "海边" in user_message:
            return f"我记得你提到过海边。你刚才说的是：{user_message}"
        return f"我收到了：{user_message}"
