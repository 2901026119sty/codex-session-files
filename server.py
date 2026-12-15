import sys, json, os, io, base64, hashlib, subprocess
from pathlib import Path
from collections import OrderedDict
from PIL import Image, ImageOps
from scanner import sessions, scan, IMAGES, DOCS, uuid, HOME

URI = "ui://session-files/panel-v6.html"
MIME = "text/html;profile=mcp-app"
ROOT = Path(__file__).parent
cache = OrderedDict()
sys.stdin.reconfigure(encoding="utf-8",errors="replace")
sys.stdout.reconfigure(encoding="utf-8",errors="replace")

def tool(name, title, fields, entry=False):
    meta = {"ui":{"visibility":["app"]}}
    if entry:
        meta["ui"]["resourceUri"] = URI
        meta["openai/ui"] = {"entrypoints":[{"type":"thread"},{"type":"global"}]}
    if name=="open_session_files":
        meta={"ui":{"resourceUri":URI,"visibility":["model","app"]}}
    return {"name":name,"title":title,"description":title,"_meta":meta,
            "inputSchema":{"type":"object","properties":{key:{"type":"string"} for key in fields},
                           "additionalProperties":False}}

def files(sid, rows, refresh):
    row = next(r for r in rows if r[0] == sid)
    log = Path(row[2]).resolve()
    if not log.is_relative_to(HOME.resolve()) or log.suffix != ".jsonl":
        raise ValueError("会话记录不在支持的本地目录中")
    stamp = log.stat().st_mtime_ns
    if refresh or sid not in cache or cache[sid][0] != stamp:
        items = scan(row, sum(r[3].lower()==row[3].lower() for r in rows)==1)
        mapping = {}
        for r in items:
            r["id"] = hashlib.sha256((sid+'|'+os.path.normcase(r['path'])).encode('utf8','replace')).hexdigest()[:32]
            r["front"] = r["ext"] in IMAGES | DOCS
            r["image"] = r["ext"] in IMAGES or r['ext']=='svg'
            mapping[r["id"]] = r
        cache[sid] = stamp,mapping
        if len(cache)>10:cache.popitem(last=False)
    cache.move_to_end(sid)
    return list(cache[sid][1].values())

def call(params):
    args=params.get("arguments") or {}
    sid=args.get("session","")
    if params["name"]=="open_session_files":
        return {"ready":True}
    if params["name"]=="session_files":
        rows=sessions()
        if not sid:
            meta=params.get("_meta",{})
            hints=[meta.get(k,"") for k in ("threadId","openai/threadId","openai/conversationId","codex/threadId")]
            hints.append(os.getenv("CODEX_THREAD_ID",""))
            sid=next((r[0] for r in rows if r[0] in hints),"")
        return {"sessions":[[r[0],r[1],r[4]] for r in rows],"sid":sid,
                "files":files(sid,rows,args.get("refresh")=="yes") if sid else []}
    if params["name"]!="session_file_action":raise ValueError("未知操作")
    if args["action"]=="thumbnails":
        from thumbs import fetch
        ids=args["id"].split(",")[:12]
        if sid not in cache or any(k not in cache[sid][1] for k in ids):files(sid,sessions(),True)
        records=cache[sid][1]
        return fetch([records[k] for k in ids if k in records and records[k]["image"]])
    if sid not in cache or args["id"] not in cache[sid][1]:
        files(sid,sessions(),True)
    item=cache[sid][1].get(args["id"])
    if not item:raise ValueError("文件记录已变更，请刷新")
    p=Path(item["path"])
    if args["action"]=="chat":
        import sqlite3,shutil
        term=item.get('chatLabel') or p.name
        terms=list(dict.fromkeys([term]+item.get('nearby',[])+[p.name]))
        if args.get('page')=='1' and len(terms)>1:terms=terms[1:]+terms[:1]
        result=dict(term=terms[0],turn=item.get('chatTurn'),status='manual',attachment=item.get('attachment',False))
        try:
            db=max(HOME.glob('state_*.sqlite'),key=lambda p:p.stat().st_mtime)
            con=sqlite3.connect(db.as_uri()+'?mode=ro',uri=True,timeout=2)
            try:
                row=con.execute("select name from threads where id=? and archived=0",(sid,)).fetchone()
                if not row or not row[0]:return result
            finally:con.close()
            job=subprocess.run([shutil.which('pwsh') or 'powershell.exe','-NoProfile','-NonInteractive','-File',str(ROOT/'find-chat.ps1')],input=json.dumps(dict(title=row[0],terms=terms)).encode()+b"\n",stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,timeout=16,creationflags=subprocess.CREATE_NO_WINDOW)
            status=job.stdout.strip().decode('ascii','ignore')
            state,_,idx=status.partition(':')
            if state in ('wrong','search','empty','unknown'):result['status']=state
            if idx.isdigit():result['term']=terms[int(idx)]
        except Exception:pass
        return result
    if not p.is_file():raise ValueError("文件已移动或删除")
    action=args["action"]
    if action in ("thumbnail","preview","open"):
        payload=json.dumps([str(p),item,action=="thumbnail",max(0,int(args.get("page","0")))]).encode("ascii")
        if item["image"] or item["ext"] in ("pdf","xlsx","pptx","docx"):
            job=subprocess.run([sys.executable,"-B",str(ROOT/"viewer.py")],input=payload+b"\n",stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,timeout=12,creationflags=subprocess.CREATE_NO_WINDOW)
            if job.returncode or not job.stdout:raise ValueError("预览失败，请稍后刷新")
            data=json.loads(job.stdout)
            if data.get("error"):raise ValueError("文件可能正在保存、受保护或无法解码，请稍后刷新")
            return data
        from viewer import preview
        return preview(p,item,False,0)
    if action=="reveal":
        subprocess.Popen(["explorer.exe","/select,",str(p)])
    else:raise ValueError("不支持该操作")
    return {"ok":True}

def handle(method,p):
    if method=="initialize":
        return {"protocolVersion":p.get("protocolVersion","2025-06-18"),"capabilities":{"tools":{},"resources":{}},
                "serverInfo":{"name":"session-files","version":"1.3.1"}}
    if method=="ping":return {}
    if method=="tools/list":
        return {"tools":[tool("session_files","会话文件",["session","refresh"],True),
                         tool("open_session_files","打开会话文件面板",[]),
                         tool("session_file_action","查看会话文件",["session","id","action","page"])]}
    if method=="resources/list":return {"resources":[{"uri":URI,"name":"会话文件","mimeType":MIME}]}
    if method=="resources/templates/list":return {"resourceTemplates":[]}
    if method=="resources/read" and p["uri"]==URI:
        return {"contents":[{"uri":URI,"mimeType":MIME,"text":(ROOT/"panel.html").read_text(encoding="utf8")}]}
    if method=="tools/call":
        try:return {"content":[],"structuredContent":call(p)}
        except Exception as err:
            return {"isError":True,"content":[{"type":"text","text":str(err) if isinstance(err,ValueError) else "无法读取，请刷新或重新选择会话"}]}
    raise ValueError("Unknown method")

for line in sys.stdin:
    try:
        req=json.loads(line)
        if "id" not in req:continue
        response={"jsonrpc":"2.0","id":req["id"],"result":handle(req["method"],req.get("params",{}))}
    except Exception:
        response={"jsonrpc":"2.0","id":req.get("id") if "req" in globals() else None,"error":{"code":-32601,"message":"Invalid request"}}
    print(json.dumps(response,ensure_ascii=True),flush=True)

