# Картка для повторення з конспекту

Потрібні Python 3.10+ та локальний Ollama. В окремому терміналі запустіть Ollama з контекстом 2048 і одним паралельним запитом. У PowerShell:

```powershell
$env:OLLAMA_CONTEXT_LENGTH = '2048'
$env:OLLAMA_NUM_PARALLEL = '1'
ollama serve
```

```powershell
ollama pull qwen2.5:1.5b-instruct-q4_K_M
python app/cards.py --note "Градієнт вказує напрям найшвидшого зростання функції."
python app/cards.py --file notes.txt
```

Параметр --base-url задає локальний OpenAI-сумісний endpoint, --model змінює модель. Температура 0 зменшує варіативність. Межа 140 токенів достатня для короткої пари питання–відповідь, контекст 2048 дає запас під інструкцію та коротку нотатку. JSON перевіряється перед показом.

Відео-захист: https://www.youtube.com/watch?v=4fLu-pmmG0M