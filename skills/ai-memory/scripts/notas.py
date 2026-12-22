"""Project notes plus read access to this agent's isolated global memory."""
import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
import threading
from pathlib import Path


DATA_DIR_NAME = "codex-ai-memory"
WORKSPACE = "codex-dev"
GLOBAL_PROJECT = "native-memory-global"


def rpc(process, method, params, request_id=None):
    request = {"jsonrpc": "2.0", "method": method, "params": params}
    if request_id is not None:
        request["id"] = request_id
    process.stdin.write(json.dumps(request) + "\n")
    process.stdin.flush()
    if request_id is not None:
        for line in process.stdout:
            result = json.loads(line)
            if result.get("id") == request_id:
                if "error" in result:
                    raise RuntimeError(result["error"])
                return result["result"]
        raise RuntimeError("No response")


def global_scope():
    return {"project": GLOBAL_PROJECT, "workspace": WORKSPACE}


def project_scopes(root):
    project = hashlib.sha256(str(root).encode()).hexdigest()[:24]
    return [
        ("notas deste projeto", {"project": "repo-" + project, "workspace": WORKSPACE}),
        ("memória global", global_scope()),
    ]


def result_text(result):
    return "\n".join(part.get("text", "") for part in result.get("content", [])
                    if part.get("type") == "text")


def is_missing_page_error(error):
    message = str(error).casefold()
    return any(marker in message for marker in (
        "not found", "does not exist", "não encontrada", "não encontrado", "não existe",
    ))


def query_scopes(process, method, arguments, request_id):
    results = []
    scopes = arguments["scopes"]
    request_arguments = {key: value for key, value in arguments.items() if key != "scopes"}
    for label, scope in scopes:
        try:
            result = rpc(process, "tools/call", {
                "name": method,
                "arguments": scope | request_arguments,
            }, request_id)
        except RuntimeError as error:
            if is_missing_page_error(error):
                request_id += 1
                continue
            raise
        if result.get("isError"):
            message = result_text(result) or f"Falha em {method}."
            if is_missing_page_error(message):
                request_id += 1
                continue
            raise RuntimeError(message)
        text = result_text(result)
        if text:
            results.append((label, text))
        request_id += 1
    return results


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=["listar", "buscar", "ler", "salvar"])
    parser.add_argument("value", nargs="?", default="")
    action = parser.parse_args()
    key = action.value
    os.umask(0o077)
    root = Path.cwd().resolve()
    for folder in (root, *root.parents):
        if (folder / ".git").exists():
            root = folder
            break

    data = Path.home() / ".local" / "share" / DATA_DIR_NAME
    exe = Path(__file__).resolve().parents[1] / "bin" / "ai-memory"
    method = "memory_recent"
    arguments = {"limit": 8, "path_prefix": "notes/"}
    scopes = project_scopes(root)

    if action.action == "salvar":
        if not re.fullmatch("[a-z0-9-]{1,72}", key):
            parser.error("Chave inválida")
        body = sys.stdin.read(6001).strip()
        if not body.startswith("# ") or len(body) > 6000:
            parser.error("Use título Markdown e até 6000 caracteres")
        method = "memory_write_page"
        arguments = {"path": "notes/" + key + ".md", "body": body, "create_only": True}
        scopes = scopes[:1]
    elif action.action != "listar":
        if not key:
            parser.error("Informe a busca ou o caminho")
        method = "memory_read_page"
        if action.action == "ler":
            if not re.fullmatch(r"notes/[a-z0-9-]{1,72}\.md", key):
                parser.error("Caminho inválido")
            arguments = {"path": key, "max_chars": 6000}
        else:
            arguments = {"query": key, "max_chars": 6000}

    if not (data / "config.toml").is_file():
        if method != "memory_write_page":
            print("Ainda não há notas neste projeto nem na memória global.")
            return
        data.mkdir(parents=True, exist_ok=True)
        env = {name: value for name, value in os.environ.items()
               if not name.upper().startswith("AI_MEMORY_")}
        subprocess.run([exe, "--data-dir", data, "init"], cwd=data, env=env,
                       check=True, timeout=20, stdout=subprocess.DEVNULL,
                       stderr=subprocess.DEVNULL)

    env = {name: value for name, value in os.environ.items()
           if not name.upper().startswith("AI_MEMORY_")}
    with subprocess.Popen([exe, "--data-dir", data, "serve", "--transport", "stdio", "--no-watcher"],
                          cwd=data, env=env, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                          stderr=subprocess.DEVNULL, encoding="utf8") as process:
        timer = threading.Timer(300, process.kill)
        timer.start()
        try:
            rpc(process, "initialize", {
                "protocolVersion": "2025-06-18", "capabilities": {},
                "clientInfo": {"name": "codex-dev", "version": "1"},
            }, 1)
            rpc(process, "notifications/initialized", {})
            results = query_scopes(process, method,
                                   {**arguments, "scopes": scopes}, 2)
            if not results:
                print("Ainda não há notas neste projeto nem na memória global.")
            elif method == "memory_write_page":
                print(results[0][1])
            else:
                for label, text in results:
                    print(f"[{label}]\n{text}")
        finally:
            process.stdin.close()
            try:
                process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                process.kill()
            timer.cancel()


if __name__ == "__main__":
    try:
        main()
    except (OSError, RuntimeError, subprocess.SubprocessError) as error:
        sys.exit(str(error))
