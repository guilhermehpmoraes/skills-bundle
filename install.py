"""Restore the personal Codex profiles. Python 3.11+, standard library only."""
import argparse
import hashlib
import json
import os
import platform
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
import threading
import time
import zipfile
from datetime import datetime
from pathlib import Path

if sys.version_info < (3, 11):
    sys.exit("Python 3.11+ necessário.")

import tomllib

ROOT = Path(__file__).resolve().parent
SUPERPOWERS = sorted(p.parent.name for p in (ROOT/'vendor/superpowers/skills').glob('*/SKILL.md'))
ARTIFACTS = json.loads((ROOT/'artifacts.json').read_text(encoding='utf-8'))
BEGIN = '<!-- codex-dev-bundle:inicio -->'
END = '<!-- codex-dev-bundle:fim -->'
PLUGIN = 'superpowers@openai-curated-remote'


def names(target):
    shared = ['caveman', 'ponytail', 'rtk', 'impeccable', 'ui-ux-pro-max', 'playwright-cli']
    return shared + (['branch-manager', 'commit-message'] if target == 'wsl' else [])


def execution_policy(agent):
    runtime = {
        'codex': 'Use spawn_agent e sessões de terminal acompanháveis (exec_command com retorno antecipado e write_stdin ou equivalentes), quando disponíveis.',
        'claude': 'Use Agent e Bash com run_in_background quando disponível e acompanhe as tarefas pelas notificações ou pelo identificador retornado.',
    }
    policy = (ROOT/'profiles/execution.md').read_text(encoding='utf-8').strip()
    return policy.replace('{{runtime}}', runtime[agent])


def check_execution_policy(path, agent='codex'):
    text = path.read_text(encoding='utf-8')
    if (text.count(BEGIN) != 1 or text.count(END) != 1
            or execution_policy(agent) not in text[text.index(BEGIN):text.index(END)]):
        raise ValueError(f'Política de execução ausente ou desatualizada em {path}. Reinstale o perfil.')


def merge_block(text, block, filename='AGENTS.md'):
    if BEGIN in text or END in text:
        if text.count(BEGIN) != 1 or text.count(END) != 1 or text.index(BEGIN) > text.index(END):
            raise ValueError(f'Bloco do bundle incompleto ou repetido em {filename}')
        return text[:text.index(BEGIN)] + block + text[text.index(END)+len(END):]
    return text + ('\n\n' if text else '') + block + '\n'


def instructions(text, target, *, agent='codex'):
    block = (ROOT/'profiles'/target/'instructions.md').read_text(encoding='utf-8').strip()
    block = block.replace('{{execution_policy}}', execution_policy(agent))
    result = merge_block(text, block, 'CLAUDE.md' if agent == 'claude' else 'AGENTS.md')
    if target == 'wsl':
        rules = (ROOT/'profiles/wsl/git-flow.md').read_text(encoding='utf-8').strip()
        if rules not in result:
            if '## Git branches (git-flow)' in result:
                raise ValueError('Regras Git Flow diferentes em AGENTS.md. Compare com profiles/wsl/git-flow.md.')
            result = result.replace(BEGIN, rules + '\n\n' + BEGIN)
    return result


def settings(text, target):
    """Enable Codex's native memories without changing unrelated TOML."""
    expected = tomllib.loads(text)
    tables = {
        'memories': {'generate_memories': True, 'use_memories': True},
        'features': {'memories': True},
    }
    for table, values in tables.items():
        expected.setdefault(table, {}).update(values)
        section = re.search(r'(?m)^[ \t]*\[' + table + r'\][ \t]*(?:#.*)?$', text)
        if not section:
            text = text.rstrip() + '\n\n[' + table + ']\n'
            section = re.search(r'(?m)^\[' + table + r'\]$', text)
        start = section.end()
        following = re.search(r'(?m)^[ \t]*\[', text[start:])
        end = start + following.start() if following else len(text)
        body = text[start:end]
        for key, value in values.items():
            flag = str(value).lower()
            body, count = re.subn(r'(?m)^([ \t]*'+key+r'[ \t]*=[ \t]*)(true|false)\b',
                                  lambda m: m[1]+flag, body)
            if not count:
                body = '\n' + key + ' = ' + flag + body
        text = text[:start] + body + text[end:]
    if tomllib.loads(text) != expected:
        raise ValueError('Não consegui preservar o TOML existente.')
    return text


def digest(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def check_hash(path, expected):
    if digest(path) != expected:
        raise ValueError(f'SHA-256 incorreto para {path.name}')


def download(name, cache):
    spec = ARTIFACTS[name]
    file = cache/name
    if not file.is_file():
        print('  Download:', name, flush=True)
        curl = 'curl.exe' if os.name == 'nt' else 'curl'
        subprocess.run([curl, '-q', '-fsSL', '--proto', '=https', '--proto-redir', '=https',
                        '--retry', '2', '--max-time', '180', spec['url'], '-o', file], check=True)
    check_hash(file, spec['sha256'])
    return file


def binary(cache, name, dest):
    file = download(name, cache)
    dest.parent.mkdir(parents=True, exist_ok=True)
    if name.endswith('.zip'):
        with zipfile.ZipFile(file) as archive:
            entry, = [i for i in archive.namelist() if Path(i).name == dest.name]
            dest.write_bytes(archive.read(entry))
    elif name.endswith('.tar.gz'):
        with tarfile.open(file) as archive:
            entry, = [i for i in archive if i.isfile() and Path(i.name).name == dest.name]
            with archive.extractfile(entry) as src, dest.open('wb') as out:
                shutil.copyfileobj(src, out)
    else:
        shutil.copyfile(file, dest)
    dest.chmod(0o755)


def playwright(cache, dest):
    shutil.copytree(ROOT/'runtime', dest)
    for name in ['playwright', 'playwright-core']:
        root = dest/'node_modules'/name
        with tarfile.open(download(name+'.tgz', cache)) as archive:
            for member in archive:
                if member.isdir():
                    continue
                parts = member.name.split('/')
                if (parts[0] != 'package' or not member.isfile() or '\\' in member.name
                        or ':' in member.name or any(p in ('', '.', '..') for p in parts)):
                    raise ValueError('Caminho inesperado no pacote npm')
                path = root.joinpath(*parts[1:])
                path.parent.mkdir(parents=True, exist_ok=True)
                with archive.extractfile(member) as src, path.open('wb') as out:
                    shutil.copyfileobj(src, out)


def prepare(target, stage, cache, windows_home):
    for name in names(target):
        dest = stage/name
        shutil.copytree(ROOT/'skills'/name, dest, copy_function=shutil.copyfile)
        override = ROOT/'profiles'/target/name/'SKILL.md'
        if override.exists():
            shutil.copyfile(override, dest/'SKILL.md')
    win = target == 'windows'
    machine = 'windows' if win else 'linux'
    ext = '.exe' if win else ''
    binary(cache, 'impeccable-'+machine+'-x64'+ext,
           stage/'impeccable/scripts/bin'/(machine+'-x64')/('impeccable'+ext))
    binary(cache, 'rtk-oss-x86_64-'+('pc-windows-msvc.zip' if win else 'unknown-linux-musl.tar.gz'),
           stage/'rtk/bin'/('rtk'+ext))
    if win:
        playwright(cache, stage/'playwright-cli/cli')
    else:
        (stage/'impeccable/scripts/impeccable').chmod(0o755)
        launcher = stage/'playwright-cli/bin/playwright-cli'
        launcher.parent.mkdir(exist_ok=True)
        shutil.copyfile(ROOT/'scripts/playwright-cli', launcher)
        launcher.chmod(0o755)
        (launcher.parent/'windows-home').write_text(str(windows_home)+'\n', encoding='utf-8')


def signature(path):
    if path.is_file():
        return digest(path)
    return {f.relative_to(path): (digest(f), os.access(f, os.X_OK))
            for f in path.rglob('*') if f.is_file()}


def publish(changes, home, backup):
    """Move original destinations to a dated backup; roll back on partial failure."""
    applied = []
    try:
        for new, dest in changes:
            if dest.is_symlink() or (dest.exists() and dest.resolve() != dest.absolute()):
                raise ValueError(f'Destino indireto: {dest}')
            if new is None:
                if not dest.exists():
                    continue
                saved = backup/dest.relative_to(home)
                saved.parent.mkdir(parents=True, exist_ok=True)
                dest.rename(saved)
                applied.append((new, dest, saved))
                continue
            if dest.exists() and signature(new) == signature(dest):
                continue
            dest.parent.mkdir(parents=True, exist_ok=True)
            saved = None
            if dest.exists():
                saved = backup/dest.relative_to(home)
                saved.parent.mkdir(parents=True, exist_ok=True)
                dest.rename(saved)
            applied.append((new, dest, saved))
            new.rename(dest)
    except Exception:
        for new, dest, saved in reversed(applied):
            if new is not None and dest.exists():
                dest.rename(new)
            if saved:
                saved.rename(dest)
        raise
    if backup.exists():
        print('  Backup:', backup)
    print('  Destinos alterados:', len(applied))
    return len(applied)


def find_codex(target):
    if target == 'windows':
        exe = os.environ.get('BUNDLE_CODEX_EXE')
        if exe and Path(exe).is_file():
            return exe
        pattern = '.vscode/extensions/openai.chatgpt-*-win32-x64/bin/windows-x86_64/codex.exe'
    else:
        pattern = '.vscode-server/extensions/openai.chatgpt-*-linux-x64/bin/linux-x86_64/codex'
    options = list(Path.home().glob(pattern))
    if options:
        return str(max(options, key=lambda p: p.stat().st_mtime))
    if exe := shutil.which('codex.exe' if target == 'windows' else 'codex'):
        return exe
    raise ValueError('Abra o Codex e a extensão do VS Code neste ambiente primeiro.')


def verify_codex(exe, target):
    """Use the same skills/list endpoint as the editor. Never start a model turn."""
    with tempfile.TemporaryDirectory() as folder, subprocess.Popen(
        [exe, 'app-server'], cwd=folder, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL, encoding='utf-8',
    ) as proc:
        def rpc(method, params, request=None):
            msg = {'jsonrpc':'2.0', 'method':method, 'params':params}
            if request is not None:
                msg['id'] = request
            proc.stdin.write(json.dumps(msg)+'\n')
            proc.stdin.flush()
            if request is not None:
                for line in proc.stdout:
                    event = json.loads(line)
                    if event.get('id') == request:
                        if 'error' in event:
                            raise ValueError(event['error']['message'])
                        return event['result']
                raise ValueError('Codex não respondeu. Confira a sessão e a conexão.')
        timer = threading.Timer(75, proc.kill)
        timer.start()
        try:
            rpc('initialize', {'clientInfo':{'name':'skills_bundle','version':'1.0'}}, 1)
            rpc('initialized', {})
            expected = names(target) + ['superpowers:'+s for s in SUPERPOWERS]
            for attempt in range(18):
                info = rpc('skills/list', {'cwds':[folder], 'forceReload':True}, 2+attempt)['data'][0]
                active = [s['name'] for s in info['skills'] if s.get('enabled', True)]
                missing = [s for s in expected if active.count(s) != 1]
                duplicates = [s for s in SUPERPOWERS if s in active]
                if not missing:
                    break
                time.sleep(2)
            if missing or duplicates:
                raise ValueError('Skills ausentes, desativadas ou duplicadas: '+', '.join(missing+duplicates))
            if 'ai-memory' in active:
                raise ValueError('A skill AI Memory ainda está carregada no Codex.')
            conf = rpc('config/read', {'cwd':folder,'includeLayers':False}, 99)['config']
            for key in ('generate_memories', 'use_memories'):
                if (conf.get('memories') or {}).get(key) is not True:
                    raise ValueError('Memória divergente: '+key)
            if (conf.get('features') or {}).get('memories') is not True:
                raise ValueError('Recurso de memória nativa do Codex está desativado.')
            print(f'  Codex confirmou {len(expected)} skills e a configuração de memória.')
        finally:
            proc.stdin.close()
            try:
                proc.wait(timeout=4)
            except subprocess.TimeoutExpired:
                proc.terminate()
            timer.cancel()


def smoke(root, target, *, skip_bridge=False):
    def run(*cmd):
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=30,
                                encoding='utf-8', errors='replace')
        if result.returncode:
            raise ValueError(f'Falha em {cmd[0]}: {result.stderr[-400:]}')
        return result.stdout.strip()

    ext = '.exe' if target == 'windows' else ''
    for name in ['rtk']:
        print(' ', run(root/name/'bin'/(name+ext), '--version'))
    os_name = 'windows' if target == 'windows' else 'linux'
    print('  Impeccable', run(root/'impeccable/scripts/bin'/(os_name+'-x64')/('impeccable'+ext), '--version'))
    if 'Found:' not in run(sys.executable,'-B','-X','utf8',root/'ui-ux-pro-max/scripts/search.py',
                           'dashboard mobile','--domain','ux','-n','1'):
        raise ValueError('UI/UX Pro Max não retornou dados.')
    if target == 'windows':
        node = Path.home()/'.cache/codex-runtimes/codex-primary-runtime/dependencies/node/bin/node.exe'
        print('  Playwright CLI', run(node,root/'playwright-cli/cli/playwright-cli.js','--version'))
    elif skip_bridge:
        print('  Ponte do Edge será testada depois de instalar o perfil Windows.')
    else:
        print('  Playwright CLI (Windows)',run(root/'playwright-cli/bin/playwright-cli','--version'))


def location(home, target, name):
    if target == 'wsl' and name in ('branch-manager','commit-message'):
        return home/'.codex/skills'/name
    return home/'.agents/skills'/name


def check_layout(home, target):
    for name in names(target):
        dest = location(home,target,name)
        for base in ['.agents/skills','.codex/skills']:
            other = home/base/name
            if other != dest and other.exists():
                raise ValueError(f'Skill duplicada em outro diretório: {other}')
    if (home/'.codex/AGENTS.override.md').exists():
        raise ValueError('AGENTS.override.md global tem precedência. Revise-o antes de instalar.')


def stage_changes(home, target, dest, cache, windows_home, simulate):
    check_layout(home, target)
    changes = []
    for file, transform in [('config.toml',settings), ('AGENTS.md',instructions)]:
        path = home/'.codex'/file
        text = path.read_text(encoding='utf-8') if path.exists() else ''
        new = dest/file
        new.write_text(transform(text,target),encoding='utf-8',newline='\n')
        new.chmod(0o600)
        changes.append((new,path))
    prepare(target, dest, cache, windows_home)
    cli = windows_home/'.agents/skills/playwright-cli/cli/playwright-cli.js'
    smoke(dest, target, skip_bridge=simulate and not cli.exists())
    changes.extend((dest/name,location(home,target,name)) for name in names(target))
    for base in ('.agents/skills', '.codex/skills'):
        changes.append((None, home/base/'ai-memory'))
    return changes


def install(home, target, windows_home, exe, simulate):
    home.mkdir(parents=True,exist_ok=True)
    config = home/'.codex'
    with tempfile.TemporaryDirectory(prefix='.bundle-',dir=home) as tmp:
        tmp = Path(tmp)
        stage = tmp/'stage'
        stage.mkdir()
        changes = stage_changes(home, target, stage, tmp, windows_home, simulate)
        if not simulate:
            # Read config again after plugin installation to preserve any Codex edits.
            subprocess.run([exe, 'plugin', 'add', PLUGIN, '--json'], cwd=tmp, check=True, timeout=240)
            for new, old in changes[:2]:
                text = old.read_text(encoding='utf-8') if old.exists() else ''
                merge = settings if old.name == 'config.toml' else instructions
                new.write_text(merge(text,target),encoding='utf-8',newline='\n')
        backup = config/'backups'/datetime.now().strftime('skills-bundle-%Y%m%d-%H%M%S-%f')
        publish(changes,home,backup)
        if simulate:
            for name in names(target):
                assert (location(home,target,name)/'SKILL.md').is_file()
            for path, merge in [(config/'config.toml',settings),(config/'AGENTS.md',instructions)]:
                text = path.read_text(encoding='utf-8')
                assert merge(text,target) == text
            repeated = stage_changes(home, target, stage, tmp, windows_home, True)
            if publish(repeated, home, backup):
                raise ValueError('Segunda instalação alterou o resultado.')
            print('  Simulação concluída sem alterar o perfil real.')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('mode', choices=['install','check','simulate','preflight'])
    ap.add_argument('--windows-home')
    args = ap.parse_args()
    target = 'windows' if os.name == 'nt' else 'wsl'
    print(f'[{target}] {args.mode}', flush=True)
    if platform.machine().lower() not in ('amd64','x86_64'):
        raise ValueError('Este bundle usa binários x86-64.')
    if target == 'wsl' and (os.geteuid() == 0 or not args.windows_home):
        raise ValueError('Use install.ps1 no Windows e configure um usuário comum no WSL2.')
    if target == 'wsl' and not os.environ.get('WSL_INTEROP'):
        raise ValueError('Ative a interoperabilidade do WSL para usar o Edge do Windows.')
    if not shutil.which('curl.exe' if target == 'windows' else 'curl'):
        raise ValueError('Instale curl neste ambiente.')
    if os.getenv('CODEX_HOME') and Path(os.environ['CODEX_HOME']).resolve() != Path.home()/'.codex':
        raise ValueError('Este perfil usa o CODEX_HOME padrão (~/.codex).')
    home = Path.home()
    windows_home = home if target == 'windows' else Path(subprocess.check_output(
        ['wslpath','-u',args.windows_home],text=True).strip())
    exe = find_codex(target)
    print('  Motor:',exe)
    check_layout(home,target)
    if args.mode == 'preflight':
        for path, merge in [(home/'.codex/config.toml',settings),(home/'.codex/AGENTS.md',instructions)]:
            merge(path.read_text(encoding='utf-8') if path.exists() else '',target)
        return
    if args.mode == 'simulate':
        with tempfile.TemporaryDirectory(prefix='bundle-test-') as tmp:
            install(Path(tmp),target,windows_home,exe,True)
        return
    if args.mode == 'install':
        install(home,target,windows_home,exe,False)
    else:
        smoke(home/'.agents/skills',target)
    check_execution_policy(home/'.codex/AGENTS.md')
    verify_codex(exe,target)


if __name__ == '__main__':
    try:
        main()
    except (ValueError,OSError,subprocess.SubprocessError) as error:
        sys.exit(f'Erro: {error}')
