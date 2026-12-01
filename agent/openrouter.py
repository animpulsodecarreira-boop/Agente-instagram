"""Cliente mínimo do OpenRouter, restrito ao roteador de modelos gratuitos."""
import json
import os
import time

import requests

API = "https://openrouter.ai/api/v1/chat/completions"
FREE_MODEL = "openrouter/free"


def generate_json(prompt, system, schema=None, deadline=480, max_tokens=8192, temperature=0.8):
    """Gera JSON usando somente openrouter/free (não aceita IDs de modelos pagos)."""
    key = os.environ.get("OPENROUTER_API_KEY", "").strip()
    if not key:
        raise RuntimeError("OPENROUTER_API_KEY ausente. Configure o secret no GitHub Actions.")

    body = {
        "model": FREE_MODEL,
        "messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": prompt},
        ],
        "response_format": {"type": "json_object"},
        "temperature": temperature,
        "max_tokens": max_tokens,
        "stream": False,
    }
    # Schema é mantido no prompt pelo chamador; json_object tem melhor compatibilidade entre modelos gratuitos.
    inicio, erros = time.time(), []
    for tentativa in range(3):
        sobra = deadline - (time.time() - inicio)
        if sobra < 10:
            break
        try:
            r = requests.post(API, headers={
                "Authorization": f"Bearer {key}",
                "Content-Type": "application/json",
                "HTTP-Referer": "https://github.com",
                "X-Title": "Agente Instagram AN Impulso de Carreira",
            }, json=body, timeout=(15, min(180, max(20, sobra - 5))))
        except requests.exceptions.RequestException as e:
            erros.append(type(e).__name__)
            continue
        if r.status_code == 200:
            try:
                content = r.json()["choices"][0]["message"]["content"]
                if isinstance(content, list):
                    content = "".join(part.get("text", "") for part in content if isinstance(part, dict))
                return json.loads(content)
            except (ValueError, KeyError, IndexError, TypeError) as e:
                erros.append(f"resposta JSON inválida ({e})")
        else:
            erros.append(f"HTTP {r.status_code}: {r.text[:250]}")
            # Não troca para outro modelo: garante que o request não migre para uma rota paga.
            if r.status_code in (401, 402, 403):
                break
        if tentativa < 2 and time.time() - inicio < deadline - 20:
            time.sleep(3 * (tentativa + 1))
    raise RuntimeError("OpenRouter gratuito falhou: " + " | ".join(erros[-3:]))
