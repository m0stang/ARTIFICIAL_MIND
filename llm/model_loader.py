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
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ],
            "temperature": 0.7,
            "max_tokens": 256
        }

        request = Request(
            self.base_url + "/v1/chat/completions",
            data=json.dumps(payload, ensure_ascii=False, separators=(",", ":")).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST"
        )

        with urlopen(request, timeout=self.timeout) as response:
            result = json.loads(response.read().decode("utf-8"))

        text = result["choices"][0]["message"]["content"].strip()

        return {
            "ok": True,
            "text": text,
            "model": result.get("model")
        }
