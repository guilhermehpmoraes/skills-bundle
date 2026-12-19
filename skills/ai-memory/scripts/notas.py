"""One local, project-scoped MCP request. Never import session history."""
import argparse,hashlib,json,os,re,subprocess,sys,threading
from pathlib import Path
def rpc(p, method, params, id=None):
    req=dict(jsonrpc='2.0',method=method,params=params)
    if id is not None:req['id']=id
    p.stdin.write(json.dumps(req)+'\n')
    p.stdin.flush()
    if id is not None:
        for line in p.stdout:
            result=json.loads(line)
            if result.get('id')==id:
                if 'error' in result: raise RuntimeError(result['error'])
                return result['result']
        raise RuntimeError('No response')

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("action",choices=["listar","buscar","ler","salvar"])
    ap.add_argument("value",nargs="?",default="")
    action=ap.parse_args()
    key=action.value
    os.umask(0o077)
    root=Path.cwd().resolve()
    for folder in (root,*root.parents):
        if (folder/".git").exists():
            root=folder
            break
    project=hashlib.sha256(str(root).encode()).hexdigest()[:24]
    data=Path.home()/".local"/"share"/"codex-ai-memory"
    exe=Path(__file__).resolve().parents[1]/"bin"/"ai-memory"
    args={"project":"repo-"+project,"workspace":"codex-dev"}
    if action.action=="salvar":
        if not re.fullmatch("[a-z0-9-]{1,72}",key):ap.error("Chave inválida")
        body=sys.stdin.read(6001).strip()
        if not body.startswith("# ") or len(body)>6000:ap.error("Use título Markdown e até 6000 caracteres")
        method="memory_write_page"
        args.update(path="notes/"+key+".md",body=body,create_only=True)
    elif action.action=="listar":
        method="memory_recent"
        args.update(limit=8,path_prefix="notes/")
    else:
        if not key:ap.error("Informe a busca ou o caminho")
        method="memory_read_page"
        if action.action=="ler" and not re.fullmatch(r"notes/[a-z0-9-]{1,72}\.md",key):ap.error("Caminho inválido")
        args.update({"path" if action.action=="ler" else "query":key,"max_chars":6000})
    env={k:v for k,v in os.environ.items() if not k.upper().startswith("AI_MEMORY_")}
    if not (data/"config.toml").exists():
        if method!="memory_write_page":
            print("Ainda não há notas locais.")
            return
        data.mkdir(parents=True,exist_ok=True)
        subprocess.run([exe,"--data-dir",data,"init"],cwd=data,env=env,check=True,timeout=20,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    with subprocess.Popen([exe,"--data-dir",data,"serve","--transport","stdio","--no-watcher"],
            cwd=data,env=env,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,encoding="utf8") as p:
        timer=threading.Timer(35,p.kill)
        timer.start()
        try:
            rpc(p,"initialize",{"protocolVersion":"2025-06-18","capabilities":{},"clientInfo":{"name":"codex-dev","version":"1"}},1)
            rpc(p,"notifications/initialized",{})
            result=rpc(p,"tools/call",{"name":method,"arguments":args},2)
            for part in result.get("content",[]):
                if part.get("type")=="text": print(part["text"])
            if result.get("isError"):sys.exit(1)
        finally:
            p.stdin.close()
            try:p.wait(timeout=5)
            except subprocess.TimeoutExpired:p.kill()
            timer.cancel()
if __name__=="__main__":
    try:main()
    except RuntimeError as exc:
        if "not found in workspace" in str(exc) and sys.argv[1]=="listar":
            print("Ainda não há notas nesta pasta.")
        else:sys.exit(str(exc))
