import argparse
import json
import os
from pathlib import Path
import socket
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

DEFAULT_MODEL = "qwen2.5:1.5b-instruct-q4_K_M"
SYSTEM = (
    "Перетвори нотатку на одну флешкартку українською. "
    "Поверни JSON з двома рядками: question і answer. "
    "Склади конкретне питання до факту і коротку відповідь зі словами або числом із нотатки. "
    "Якщо факту немає, поверни «Недостатньо даних» в обох полях."
)
EXAMPLES = [
    {"role": "user", "content": "Бот надсилає звіт щопонеділка о 09:00."},
    {"role": "assistant", "content": '{"question":"Коли бот надсилає звіт?","answer":"Щопонеділка о 09:00."}'},
    {"role": "user", "content": "Тестову вибірку використовують для оцінки готової моделі."},
    {"role": "assistant", "content": '{"question":"Для чого використовують тестову вибірку?","answer":"Для оцінки готової моделі."}'},
]


class CardError(Exception):
    pass


def create_card(note, model, base_url):
    note = note.strip()
    if not note or len(note) > 2000:
        raise CardError("Введіть текст нотатки завдовжки від 1 до 2000 символів.")
    payload = {
        "model": model,
        "messages": [{"role": "system", "content": SYSTEM}, *EXAMPLES,
                     {"role": "user", "content": note}],
        "temperature": 0,
        "max_tokens": 140,
        "seed": 42,
        "response_format": {"type": "json_object"},
    }
    request = Request(base_url.rstrip("/") + "/chat/completions",
                      data=json.dumps(payload).encode("utf-8"),
                      headers={"Content-Type": "application/json"})
    try:
        with urlopen(request, timeout=90) as response:
            completion = json.load(response)
    except HTTPError as error:
        raise CardError(f"Сервер відповів HTTP {error.code}. Перевірте назву моделі й адресу API.") from error
    except (socket.timeout, TimeoutError) as error:
        raise CardError("Сервер не завершив генерацію за 90 секунд.") from error
    except URLError as error:
        raise CardError("Немає зв’язку з Ollama. Перевірте, чи запущений сервер.") from error
    except (ValueError, UnicodeError) as error:
        raise CardError("Сервер повернув некоректний JSON.") from error
    try:
        content = json.loads(completion["choices"][0]["message"]["content"])
        if set(content) != {"question", "answer"} or not all(
            isinstance(value, str) and value.strip() for value in content.values()
        ):
            raise ValueError("Unexpected card structure")
        return {key: value.strip() for key, value in content.items()}
    except (KeyError, IndexError, TypeError, ValueError) as error:
        raise CardError("Модель не повернула повну картку. Спробуйте коротшу нотатку.") from error


def main():
    parser = argparse.ArgumentParser(description="Картка для повторення з конспекту")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--note", help="текст нотатки")
    group.add_argument("--file", type=Path, help="текстовий файл UTF-8")
    parser.add_argument("--model", default=os.getenv("LAB_MODEL", DEFAULT_MODEL))
    parser.add_argument("--base-url", default=os.getenv("OLLAMA_BASE_URL", "http://127.0.0.1:11434/v1"))
    args = parser.parse_args()
    try:
        note = args.note if args.note is not None else args.file.read_text(encoding="utf-8-sig")
        print("Модель готує картку…", flush=True)
        card = create_card(note, args.model, args.base_url)
    except (OSError, UnicodeError, CardError) as error:
        parser.exit(1, f"{error}\n")
    print("Питання:", card["question"])
    print("Відповідь:", card["answer"])


if __name__ == "__main__":
    main()
