"""Import selected native agent memory Markdown into this agent's local AI Memory."""
import argparse
import fnmatch
import hashlib
import json
import os
import subprocess
import sys
import threading
from pathlib import Path
from typing import NamedTuple
from notas import rpc


AGENT_LABEL = "Codex"
DATA_DIR_NAME = "codex-ai-memory"
WORKSPACE = "codex-dev"
MAX_FILE_CHARS = 60_000
MAX_FILES = 1_000


class ImportPage(NamedTuple):
    source: Path
    source_relative: str
    path: str
    body: str
    source_digest: str


def build_plan(sources, include=None):
    """Read Markdown files from explicitly selected native memory directories."""
    patterns = include or []
    pages = []
    seen = set()
    data_dir = (Path.home() / ".local" / "share" / DATA_DIR_NAME).resolve()

    for raw_source in sources:
        source = Path(raw_source).expanduser().resolve()
        if not source.is_dir():
            raise ValueError(f"A pasta de memória não existe: {raw_source}")
        if source == data_dir or data_dir in source.parents or source in data_dir.parents:
            raise ValueError("A origem não pode conter nem estar dentro do banco do AI Memory.")

        for current, directories, filenames in os.walk(source, followlinks=False):
            current_path = Path(current)
            directories[:] = sorted(name for name in directories
                                    if not (current_path / name).is_symlink())
            for filename in sorted(filenames):
                path = current_path / filename
                if path.is_symlink() or path.suffix.lower() != ".md":
                    continue
                relative = path.relative_to(source).as_posix()
                if patterns and not any(fnmatch.fnmatchcase(relative, pattern) for pattern in patterns):
                    continue
                identity = str(path.resolve())
                if identity in seen:
                    continue
                try:
                    original = path.read_text(encoding="utf-8")
                except UnicodeDecodeError as error:
                    raise ValueError(f"Arquivo não é UTF-8 válido: {relative}") from error
                if not original.strip():
                    continue
                if len(original) > MAX_FILE_CHARS:
                    raise ValueError(f"Arquivo excede {MAX_FILE_CHARS} caracteres: {relative}")
                content_key = (relative, hashlib.sha256(original.encode("utf-8")).hexdigest())
                if content_key in seen:
                    continue
                if len(pages) >= MAX_FILES:
                    raise ValueError(f"A origem excede o limite de {MAX_FILES} arquivos Markdown.")
                seen.add(identity)
                seen.add(content_key)

                source_key = f"{DATA_DIR_NAME}\0{source}\0{relative}".encode("utf-8")
                key = hashlib.sha256(source_key).hexdigest()[:32]
                source_digest = hashlib.sha256(original.encode("utf-8")).hexdigest()
                title = f"# Memória nativa importada: {Path(relative).name}"
                body = (f"{title}\n\nAgente de origem: {AGENT_LABEL}\n"
                        f"Arquivo de origem: `{relative}`\n"
                        f"SHA-256 da origem: `{source_digest}`\n\n---\n\n{original.rstrip()}\n")
                pages.append(ImportPage(source, relative, f"notes/native-{key}.md", body, source_digest))

    return pages


def result_text(result):
    return "\n".join(part.get("text", "") for part in result.get("content", [])
                    if part.get("type") == "text")


def result_payload(result):
    structured = result.get("structuredContent")
    if isinstance(structured, dict):
        return structured
    try:
        payload = json.loads(result_text(result))
    except (json.JSONDecodeError, TypeError):
        return {}
    return payload if isinstance(payload, dict) else {}


def page_is_unchanged(existing, page):
    normalize = lambda body: body.replace("\r\n", "\n").rstrip("\n")
    return normalize(existing) == normalize(page.body)


def call_tool(process, name, arguments, request_id):
    result = rpc(process, "tools/call", {"name": name, "arguments": arguments}, request_id)
    if result.get("isError"):
        raise RuntimeError(result_text(result) or f"Falha em {name}.")
    return result


def imported_body(process, page_path, scope, request_id):
    result = rpc(process, "tools/call", {
        "name": "memory_read_page",
        "arguments": scope | {"path": page_path, "max_chars": 64_000},
    }, request_id)
    if result.get("isError"):
        message = result_text(result)
        if "not found" in message.casefold() or "não encontrada" in message.casefold():
            return None
        raise RuntimeError(message or "Não foi possível conferir a página existente.")
    return result_payload(result).get("body")


def apply_plan(pages, root):
    """Write pages through MCP with create-only semantics; never open AI Memory's DB."""
    os.umask(0o077)
    data = Path.home() / ".local" / "share" / DATA_DIR_NAME
    exe = Path(__file__).resolve().parents[1] / "bin" / "ai-memory"
    if not exe.is_file():
        raise ValueError(f"Binário do AI Memory não encontrado: {exe}")
    data.mkdir(parents=True, exist_ok=True)
    env = {key: value for key, value in os.environ.items()
           if not key.upper().startswith("AI_MEMORY_")}
    if not (data / "config.toml").is_file():
        subprocess.run([exe, "--data-dir", data, "init"], cwd=data, env=env,
                       check=True, timeout=30, stdout=subprocess.DEVNULL)

    project_hash = hashlib.sha256(str(root).encode("utf-8")).hexdigest()[:24]
    scope = {"workspace": WORKSPACE, "project": "repo-" + project_hash}
    imported = 0
    unchanged = 0
    with subprocess.Popen([exe, "--data-dir", data, "serve", "--transport", "stdio", "--no-watcher"],
                          cwd=data, env=env, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                          stderr=subprocess.DEVNULL, encoding="utf-8") as process:
        timer = threading.Timer(300, process.kill)
        timer.start()
        request_id = 1
        try:
            rpc(process, "initialize", {
                "protocolVersion": "2025-06-18", "capabilities": {},
                "clientInfo": {"name": "skills-bundle-memory-migration", "version": "1"},
            }, request_id)
            request_id += 1
            rpc(process, "notifications/initialized", {})
            for page in pages:
                existing = imported_body(process, page.path, scope, request_id)
                request_id += 1
                if existing is not None:
                    if not page_is_unchanged(existing, page):
                        raise ValueError(f"Conflito: a página já existe com outro conteúdo ({page.path}).")
                    unchanged += 1
                    continue
                args = scope | {"path": page.path, "body": page.body, "create_only": True}
                call_tool(process, "memory_write_page", args, request_id)
                request_id += 1
                imported += 1
        except Exception as error:
            raise RuntimeError(f"Importação parcial: {imported} novas, {unchanged} já existentes. {error}") from error
        finally:
            process.stdin.close()
            try:
                process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                process.kill()
            timer.cancel()
    return imported, unchanged


def main():
    parser = argparse.ArgumentParser(description="Migra arquivos Markdown da memória nativa para o AI Memory local.")
    parser.add_argument("--source", action="append", required=True,
                        help="Pasta nativa selecionada; pode ser usada mais de uma vez.")
    parser.add_argument("--include", action="append", default=[],
                        help="Padrão relativo opcional, como MEMORY.md ou rollout_summaries/*.md.")
    parser.add_argument("--apply", action="store_true", help="Grava as páginas após montar o plano.")
    args = parser.parse_args()
    if os.name != "posix":
        raise ValueError("Execute no WSL2, onde o AI Memory deste perfil está instalado.")

    pages = build_plan(args.source, args.include)
    if not pages:
        print("Nenhum arquivo Markdown com conteúdo correspondeu às origens selecionadas.")
        return
    print(f"Plano para {AGENT_LABEL}: {len(pages)} arquivos Markdown no projeto atual.")
    for page in pages:
        print(f"  {page.source.name}/{page.source_relative} -> {page.path}")
    if not args.apply:
        print("Prévia somente; nada foi gravado. Acrescente --apply para importar.")
        return

    root = Path.cwd().resolve()
    for folder in (root, *root.parents):
        if (folder / ".git").exists():
            root = folder
            break
    imported, unchanged = apply_plan(pages, root)
    print(f"Migração concluída: {imported} novas páginas, {unchanged} já importadas.")


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, RuntimeError, subprocess.SubprocessError) as error:
        sys.exit(f"Erro: {error}")
