"""A Qwen model run inside Python with transformers, for computers where Ollama cannot be used.

Needs its own environment with torch (CUDA), transformers, accelerate and bitsandbytes.
The weights are loaded in 4 bits (NF4). This is not the same build as Ollama's, so results
measured here are not results for Ollama.
"""

import json
import os
import re

from .answering import ModelOffline, Reply, ToolCall


def parse_reply(text: str) -> Reply:
    """Qwen writes each tool call as <tool_call>{"name": ..., "arguments": {...}}</tool_call>."""
    text = re.sub(r"<think>.*?</think>", "", text, flags=re.S)
    calls = []
    for block in re.findall(r"<tool_call>(.*?)</tool_call>", text, flags=re.S):
        try:
            data = json.loads(block.strip())
            calls.append(ToolCall(str(data["name"]), data.get("arguments", {})))
        except (ValueError, KeyError, TypeError, AttributeError):
            calls.append(ToolCall("unreadable", {}))  # refused and logged like any unknown tool
    return Reply(re.sub(r"<tool_call>.*?</tool_call>", "", text, flags=re.S).strip(), calls)


class TransformersModel:
    def __init__(self, model_id: str, cache_dir: str):
        self.name = f"{model_id} (transformers, 4-bit)"
        self.model_id, self.cache_dir = model_id, cache_dir
        self._model = self._tokenizer = None

    def _load(self) -> None:
        if self._model is not None:
            return
        try:
            # Do not fetch and run extra compiled code from the Hugging Face Hub.
            os.environ.setdefault("USE_HUB_KERNELS", "NO")
            import torch
            from transformers import AutoModelForCausalLM, AutoTokenizer, BitsAndBytesConfig

            options = {"cache_dir": self.cache_dir, "local_files_only": True}
            self._tokenizer = AutoTokenizer.from_pretrained(self.model_id, **options)
            quant = BitsAndBytesConfig(load_in_4bit=True, bnb_4bit_quant_type="nf4",
                                       bnb_4bit_compute_dtype=torch.float16)
            self._model = AutoModelForCausalLM.from_pretrained(
                self.model_id, quantization_config=quant, device_map={"": 0}, **options)
            self._model.eval()
        except Exception as error:  # missing package, weights or GPU
            raise ModelOffline(str(error)) from error

    def _generate(self, messages: list[dict], tools: list[dict] | None = None) -> str:
        self._load()
        import torch

        inputs = self._tokenizer.apply_chat_template(
            messages, tools=tools, add_generation_prompt=True, enable_thinking=False,
            return_tensors="pt", return_dict=True).to(self._model.device)
        with torch.inference_mode():
            out = self._model.generate(**inputs, max_new_tokens=400, do_sample=False,
                                       temperature=None, top_p=None, top_k=None,
                                       pad_token_id=self._tokenizer.eos_token_id)
        return self._tokenizer.decode(out[0][inputs["input_ids"].shape[1]:], skip_special_tokens=True)

    def reply(self, system: str, user: str) -> str:
        return self._generate([{"role": "system", "content": system}, {"role": "user", "content": user}])

    def chat(self, messages: list[dict], tools: list[dict]) -> Reply:
        return parse_reply(self._generate(messages, tools))

    def ready(self) -> bool:
        try:
            self._load()
        except ModelOffline:
            return False
        return True
