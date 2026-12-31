"""One command for everything that needs the real model: written answers, then tools and planted text.

Run: .venv\\Scripts\\python evaluation\\measure.py
Needs Ollama running and reachable from this Python, with the model pulled (ollama pull qwen3:4b).
It starts nothing and changes no system settings. Afterwards, the written answers still have to be
judged by hand (see README.md in this folder) before there is a "right" number for them.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import run_prompts  # noqa: E402
import run_tools  # noqa: E402

if __name__ == "__main__":
    run_prompts.ask_all()  # stops with a message if the model cannot be reached
    run_tools.main()
