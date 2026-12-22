"""Import selected native agent memory Markdown into this agent's local AI Memory."""
import argparse
import fnmatch
import hashlib
import json
import os
import re
import subprocess
import sys
import threading
from pathlib import Path
from typing import NamedTuple
from notas import GLOBAL_PROJECT, global_scope, is_missing_page_error, rpc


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


def discover_sources(agent=None, home=None):
    """Find this agent's global native memory roots without crossing profiles."""
    agent = agent or AGENT_LABEL
    home = Path(home or Path.home()).expanduser().resolve()
    if agent == "Codex":
        codex_home = Path(os.environ.get("CODEX_HOME") or home / ".codex").expanduser()
        return [path for path in (codex_home / "memories", codex_home / "memories_v2")
                if path.is_dir() and not path.is_symlink()]

    config = Path(os.environ.get("CLAUDE_CONFIG_DIR") or home / ".claude").expanduser()
    sources = []
    user_memory = config / "CLAUDE.md"
    if user_memory.is_file() and not user_memory.is_symlink():
        sources.append(user_memory)

    projects = config / "projects"
    if projects.is_dir() and not projects.is_symlink():
        for project in sorted(projects.iterdir()):
            if project.is_symlink():
                continue
            memory = project / "memory"
            if memory.is_dir() and not memory.is_symlink():
                sources.append(memory)

    for settings_path in (config / "settings.json", config / "settings.local.json"):
        if not settings_path.is_file() or settings_path.is_symlink():
            continue
        try:
            settings = json.loads(settings_path.read_text(encoding="utf-8"))
        except (OSError, UnicodeDecodeError, json.JSONDecodeError):
            continue
        custom = settings.get("autoMemoryDirectory") if isinstance(settings, dict) else None
        if isinstance(custom, str) and custom.strip():
            memory = Path(custom).expanduser()
            if memory.is_dir() and not memory.is_symlink():
                sources.append(memory)

    unique = []
    seen = set()
    for source in sources:
        resolved = source.resolve()
        if resolved not in seen:
            seen.add(resolved)
            unique.append(resolved)
    return unique


def build_plan(sources, include=None):
    """Read Markdown files from native memory directories or individual files."""
    patterns = include or []
    pages = []
    seen = set()
    data_dir = (Path.home() / ".local" / "share" / DATA_DIR_NAME).resolve()

    for raw_source in sources:
        raw_path = Path(raw_source).expanduser()
        if raw_path.is_symlink():
            raise ValueError(f"A origem não pode ser um link simbólico: {raw_source}")
        source = raw_path.resolve()
        if not source.exists() or not (source.is_dir() or source.is_file()):
            raise ValueError(f"A origem da memória não existe: {raw_source}")
        if source == data_dir or data_dir in source.parents or source in data_dir.parents:
            raise ValueError("A origem não pode conter nem estar dentro do banco do AI Memory.")

        if source.is_file():
            candidates = [(source.parent, [source.name])]
        else:
            candidates = []
            for current, directories, filenames in os.walk(source, followlinks=False):
                current_path = Path(current)
                directories[:] = sorted(name for name in directories
                                        if not (current_path / name).is_symlink())
                candidates.append((current_path, sorted(filenames)))

        for current_path, filenames in candidates:
            for filename in filenames:
                path = current_path / filename
                if path.is_symlink() or path.suffix.lower() != ".md":
                    continue
                relative = path.name if source.is_file() else path.relative_to(source).as_posix()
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
                if len(pages) >= MAX_FILES:
                    raise ValueError(f"A origem excede o limite de {MAX_FILES} arquivos Markdown.")
                seen.add(identity)

                source_key = f"{DATA_DIR_NAME}\0{source}\0{relative}".encode("utf-8")
                key = hashlib.sha256(source_key).hexdigest()[:32]
                source_digest = hashlib.sha256(original.encode("utf-8")).hexdigest()
                title = f"# Memória nativa importada: {Path(relative).name}"
                try:
                    origin = "~/" + path.relative_to(Path.home()).as_posix()
                except ValueError:
                    origin = str(path)
                body = (f"{title}\n\nAgente de origem: {AGENT_LABEL}\n"
                        f"Arquivo de origem: `{origin}`\n"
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
    stored = normalize(existing)
    original = normalize(page.body)
    if stored == original:
        return True
    marker = r"\[REDACTED(?::[A-Za-z0-9_-]+)?\]"
    if not re.search(marker, stored, flags=re.IGNORECASE):
        return False
    parts = re.split(marker, stored, flags=re.IGNORECASE)
    pattern = r"[^\r\n]+?".join(re.escape(part) for part in parts)
    return re.fullmatch(pattern, original) is not None


def source_file(page):
    return page.source if page.source.is_file() else page.source / page.source_relative


def call_tool(process, name, arguments, request_id):
    result = rpc(process, "tools/call", {"name": name, "arguments": arguments}, request_id)
    if result.get("isError"):
        raise RuntimeError(result_text(result) or f"Falha em {name}.")
    return result


def imported_body(process, page_path, scope, request_id):
    try:
        result = rpc(process, "tools/call", {
            "name": "memory_read_page",
            "arguments": scope | {"path": page_path, "max_chars": 64_000},
        }, request_id)
    except RuntimeError as error:
        if is_missing_page_error(error):
            return None
        raise
    if result.get("isError"):
        message = result_text(result)
        if is_missing_page_error(message):
            return None
        raise RuntimeError(message or "Não foi possível conferir a página existente.")
    return result_payload(result).get("body")


def apply_plan(pages):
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

    scope = global_scope()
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
    parser = argparse.ArgumentParser(description="Migra a memória nativa global para o AI Memory local do agente ativo.")
    parser.add_argument("--source", action="append", default=[],
                        help="Origem adicional; por padrão, descobre todas as memórias globais conhecidas.")
    parser.add_argument("--include", action="append", default=[],
                        help="Padrão relativo opcional, como MEMORY.md ou rollout_summaries/*.md.")
    parser.add_argument("--apply", action="store_true", help="Grava as páginas após montar o plano.")
    args = parser.parse_args()
    if os.name != "posix":
        raise ValueError("Execute no WSL2, onde o AI Memory deste perfil está instalado.")

    sources = discover_sources() + [Path(source) for source in args.source]
    if not sources:
        print(f"Nenhuma origem de memória nativa foi encontrada para {AGENT_LABEL}.")
        return
    pages = build_plan(sources, args.include)
    if not pages:
        print("Nenhum arquivo Markdown com conteúdo correspondeu às origens encontradas.")
        return
    print(f"Plano para {AGENT_LABEL}: {len(pages)} arquivos Markdown na memória global.")
    for page in pages:
        try:
            origin = "~/" + source_file(page).relative_to(Path.home()).as_posix()
        except ValueError:
            origin = str(source_file(page))
        print(f"  {origin} -> {page.path}")
    if not args.apply:
        print("Prévia somente; nada foi gravado. Acrescente --apply para importar.")
        return

    imported, unchanged = apply_plan(pages)
    print(f"Migração concluída: {imported} novas páginas, {unchanged} já importadas.")


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, RuntimeError, subprocess.SubprocessError) as error:
        sys.exit(f"Erro: {error}")
