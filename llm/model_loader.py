import json
from urllib.request import Request, urlopen


class ModelLoader:
    def __init__(self, base_url="http://127.0.0.1:8080", timeout=600):
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout

    def generate(self, prompt):
        if not isinstance(prompt, dict):
            raise TypeError("Prompt must be a dictionary")

        system_prompt = prompt.get("system_prompt")
        user_prompt = prompt.get("user_prompt")

        if not system_prompt or not user_prompt:
            raise ValueError("System and user prompts are required")

        payload = {
            "messages": [
                {
                    "role": "system",
                    "content": system_prompt
                    + "\n\nRespond directly in natural English. "
                    + "Do not include internal reasoning in your response."
                },
                {"role": "user", "content": user_prompt}
            ],
            "temperature": 0.7,
            "max_tokens": 384,
            "chat_template_kwargs": {
                "enable_thinking": False
            }
        }

        request = Request(
            self.base_url + "/v1/chat/completions",
            data=json.dumps(
                payload,
                ensure_ascii=False,
                separators=(",", ":")
            ).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST"
        )

        with urlopen(request, timeout=self.timeout) as response:
            result = json.loads(response.read().decode("utf-8"))

        choice = result["choices"][0]
        message = choice["message"]

        text = (message.get("content") or "").strip()

        if not text:
            text = (message.get("reasoning_content") or "").strip()

        return {
            "ok": bool(text),
            "text": text,
            "model": result.get("model"),
            "finish_reason": choice.get("finish_reason"),
            "error": None if text else "Model returned empty content"
        }
