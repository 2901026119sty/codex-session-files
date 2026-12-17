import os, re, json, sqlite3
from pathlib import Path
from urllib.parse import unquote


HOME = Path(os.environ.get('CODEX_HOME') or Path.home()/'.codex')
IMAGES = set('png jpg jpeg webp bmp gif tif tiff ico avif'.split())
DOCS = set('md mdx txt pdf doc docx ppt pptx xls xlsx csv rtf odt html htm svg psd ai fig skp blend dwg dxf stl obj mp4 mov webm mkv mp3 wav flac m4a zip rar 7z epub'.split())
TECH = set('json jsonl yaml yml xml toml ini log db sqlite sql py pyw js jsx ts tsx css scss vue java c cpp h cs go rs bat cmd ps1 sh mjs cjs ipynb exe dll lock env cfg swift kt php rb'.split())
TYPES = IMAGES | DOCS | TECH
EXT = '(?:'+'|'.join(sorted(TYPES,key=len,reverse=True))+')'
paths = re.compile(r"""(?i)(?:[a-z]:[\\/][^\r\n"'<>|?*:]+?|(?:[\w.@+-]+[\\/])*[\w@+.-]+)\."""+EXT+r'(?![\w.-])')
quoted = re.compile(r"""["']([^"'\r\n<>|?*]{1,420}\.[a-zA-Z0-9]{1,9})["']""")
links = re.compile(r'\]\(<?(/?[A-Za-z]:[\\/][^\n>)]*?)>?\)')
uuid = re.compile(r'(?i)[0-9a-f]{8}-(?:[0-9a-f]{4}-){3}[0-9a-f]{12}')
def norm(s):
    return os.path.normpath(str(s).removeprefix('\\\\?\\'))
def state_db():
    databases = [p for p in HOME.glob('state_*.sqlite') if re.fullmatch(r'state_\d+\.sqlite',p.name)]
    if not databases:
        raise ValueError("D01 未找到本地记录。先在 Codex 创建一次本地对话，再点刷新。仍无记录请核对 CODEX_HOME。")
    return max(databases,key=lambda p:p.stat().st_mtime_ns)

def sessions():
    con=sqlite3.connect(state_db().as_uri()+'?mode=ro',uri=True,timeout=2)
    try:
        fields={r[1] for r in con.execute('PRAGMA table_info(threads)')}
        if not {'id','rollout_path','cwd'}.issubset(fields):
            raise ValueError("D02 当前数据库格式不兼容。请检查插件更新，勿删除会话数据库。")
        col=lambda k,default: k if k in fields else default
        sql=f"""select id,{col('name','NULL')},{col('title','NULL')},rollout_path,cwd,
            strftime('%m-%d %H:%M',{col('updated_at','NULL')},'unixepoch','localtime') from threads
            where rollout_path is not null and {col('archived','0')}=0
            and coalesce({col('source','NULL')},'') not like '%subagent%'
            order by {col('updated_at','id')} desc"""
        return [(i,(name or title or '无标题').strip().split('\n')[0][:68],norm(log),norm(cwd or HOME),date or '')
                for i,name,title,log,cwd,date in con.execute(sql) if i and log]
    except sqlite3.OperationalError as err:
        raise ValueError("D03 会话索引暂时不可读。稍后点击刷新，检查文件权限或数据库是否占用。") from err
    finally: con.close()

def protected(path):
    try:
        p=Path(path).resolve()
        name=p.name.lower()
        return (name.startswith('.env') or name in {'auth.json','credentials.json','id_rsa','id_ed25519','.netrc','.npmrc','secrets.json','cookies','login data'}
                or p.suffix.lower() in {'.pem','.key','.pfx','.p12','.env'}
                or any(d.lower() in {'.ssh','.aws','.gnupg','.azure'} for d in p.parts)
                or p.is_relative_to(HOME.resolve()) and (p.suffix.lower() in {'.sqlite','.jsonl','.log'} or name=='config.toml'))
    except (OSError,ValueError,RuntimeError):
        return True

def scan(row, unique, cursor=None):
    sid,title,log,cwd,date=row
    records={}
    turn=0
    ignored=set()
    hints={}
    def remember(role,body):
        if not isinstance(body,str):return
        body=body.partition('My request:')[2] if 'My request:' in body else body
        body=body.strip()
        if body.startswith(('<','# Files mentioned','[Image')):return
        choices=[]
        for phrase in anchors(body[:3500],0):
            if re.search(r'(?i)https?:|[a-z]:[\\/]|password|token|密码|密钥|sk-|@|验证码',phrase):continue
            choices.append(phrase)
        if not choices:
            for line in body[:3500].splitlines():
                if re.search(r'(?i)https?:|[a-z]:[\\/]|password|token|密码|密钥|sk-|@|验证码|^<|^~~~|^\x60{3}',line.strip()):continue
                for piece in re.split(r'[*_\x60\[\]|~]+',line):
                    piece=piece.strip(' >#-')
                    if piece and len(piece)<=80 and any(c.isalnum() for c in piece):
                        choices.append(piece[:23])
                        break
                if choices:break
        if choices:
            roles=hints.setdefault(turn,{})
            roles[role]=tuple(dict.fromkeys([*choices,*roles.get(role,())]))[:5]
    def add(raw,action='提及',base=None,missing=False):
        raw=unquote(raw.strip().strip('<>')).removeprefix('file:///')
        raw=re.sub(r'^/([a-zA-Z]:)',r'\1',raw)
        raw=re.sub(r':\d+(?::\d+)?$','',raw)
        if not raw or len(raw)>550 or any(c in raw for c in '*?<>|"#$\r\n') or raw.startswith(('\\\\','//')):return
        raw=raw.replace('/',os.sep)
        path=norm(os.path.join(base or cwd,raw))
        if not re.match(r'^[a-zA-Z]:\\',path) or ':' in path[2:]:return
        ext=Path(path).suffix[1:].lower()
        if not ext or len(ext)>12 or (ext=='jsonl' and Path(path).name.startswith('rollout-')):return
        key=os.path.normcase(path)
        if key in ignored:return
        if key not in records:
            if protected(path):
                ignored.add(key)
                return
            try:
                present=os.path.isfile(path)
                if not present and not missing:return
                stamp=os.stat(path).st_mtime if present else 0
            except (ValueError,OSError):return
            records[key]=dict(path=path,ext=ext,first=turn,last=turn,action=action,exists=present,stamp=stamp)
        item=records[key]
        item['last']=turn
        if action in ('改','写','删') or item['action'] in ('提及','目录'):item['action']=action
        return item
    def anchors(text,pos):
        choices=[]
        for m in re.finditer(r'(?m)^[ \t]*(?:#{1,6}\s*)?([^\n]+)',text):
            line=m[1].strip()
            if not line or line.startswith(('|','<','```','![')) or '](' in line:continue
            for piece in re.split(r'[*_`\[\]|~]+',line):
                piece=piece.strip(' >#-')
                if len(piece)>=6:
                    choices.append((abs(m.start()-pos),piece[:23]))
                    break
        return list(dict.fromkeys(t for _,t in sorted(choices)))[:3]
    def parse(text,kind,base):
        if not isinstance(text,str) or not text:return
        text=text.replace('\\\\','\\').replace('\\n','\n') if kind=='cmd' and '\\\\' in text else text
        linkset=links if kind!='assistant' else re.compile(r'\]\(<?((?:/?[a-zA-Z]:[\\/]|\.\.?/)[^\n>)]*?)>?\)')
        for match in linkset.finditer(text):
            target=match[1].split('#')[0]
            item=add(target,'提及',base,kind=='assistant' and bool(re.match(r'^/?[a-zA-Z]:',target)))
            if item and kind=='assistant':
                title=re.search(r'\[([^\[\]\n]{1,180})$',text[max(0,match.start()-182):match.start()])
                label=title[1].strip(' *~`') if title else ''
                if label:
                    item['chatLabel']=label
                    item['chatTurn']=turn
                    item['nearby']=anchors(text,match.start())
        for line in text.splitlines():
            if len(line)>16000:continue
            patch=re.search(r'\*\*\* (Add|Update|Delete|Move to) File: (.+)',line)
            if patch:
                add(patch[2],{'Add':'写','Update':'改','Delete':'删'}.get(patch[1],'改'),base,True)
                continue
            for match in [*quoted.finditer(line),*paths.finditer(line)]:
                name=match[1] if match.re is quoted else match[0]
                if match.re is quoted and not re.search(r'[\\/]',name) and Path(name).suffix[1:].lower() not in TYPES:continue
                prefix=line[:match.start()].lower().split(';')[-1][-130:]
                suffix=line[match.end():match.end()+50].lower()
                action='提及'
                if kind=='cmd':
                    if re.search(r'remove-item|unlink\(|\.remove\(',prefix):action='删'
                    elif re.search(r'set-content|out-file|-outfile |-destination |\.save\(|writefile|write_text\(|write_bytes\(|(?:^|\s)>{1,2}\s*$',prefix) or re.search(r'^[\x27"]?\)?\.write_(text|bytes)|^\s*,\s*[\x27"][wax]',suffix):action='写'
                    elif re.search(r'add-content|appendfile',prefix):action='改'
                    elif re.search(r'get-content|readfile|view_image|\.open\(|open\(|\bcat\b',prefix):action='读'
                add(name,action,base)
    with open(log,'rb') as stream:
        identity=(str(log),cwd,os.fstat(stream.fileno()).st_ino)
        if cursor and cursor["identity"]==identity:
            offset=cursor["offset"]
            stream.seek(max(0,offset-512))
            if stream.read(min(512,offset))==cursor["tail"]:
                records={k:v.copy() for k,v in cursor["records"].items()}
                turn=cursor["turn"]
                hints={k:v.copy() for k,v in cursor.get("hints",{}).items()}
            else:
                stream.seek(0)
        checkpoint=stream.tell()
        checkpoint_turn=turn
        checkpoint_records=None
        checkpoint_hints=None
        for line in stream:
            if line.endswith(b"\n"):
                checkpoint=stream.tell()
            else:
                checkpoint_turn=turn
                checkpoint_hints={k:v.copy() for k,v in hints.items()}
                checkpoint_records={k:v.copy() for k,v in records.items()}
            if b'"event_msg"' not in line[:130] and b'"response_item"' not in line[:130]:continue
            try:a=json.loads(line)['payload']
            except (ValueError,KeyError,TypeError,RecursionError):continue
            if not isinstance(a,dict):continue
            try:
                t=a.get('type')
                if t=='task_started':turn+=1
                elif t in ('user_message','agent_message'):
                    remember('user' if t=='user_message' else 'assistant',a.get('message'))
                elif t=='item_completed' and isinstance(a.get('item'),dict):
                    event=a['item']
                    if (event.get('kind')=='image_gen.generation' and event.get('status')=='completed'
                            and isinstance(event.get('savedPath'),str) and uuid.fullmatch(sid)
                            and (not a.get('thread_id') or a['thread_id']==sid)):
                        saved=Path(event['savedPath'])
                        if saved.parent==HOME/'generated_images'/sid and saved.suffix[1:].lower() in IMAGES:
                            image=add(str(saved),'写',cwd,True)
                            if image:image['generatedTurn']=turn
                elif t=='patch_apply_end' and a.get('success',True):
                    for p,change in (a.get('changes') or {}).items():
                        add(p,{'add':'写','delete':'删'}.get(change.get('type'),'改'),cwd,True)
                        if change.get('move_path'):add(change['move_path'],'写',cwd,True)
                elif t=='message' and a.get('role') in ('assistant','user'):
                    if a['role']=='user':
                        body='\n'.join(x.get('text','') for x in a.get('content',[]) if not x.get('text','').startswith('<image'))
                        head,sep,request=body.partition('My request:')
                        remember('user',request if sep else body)
                        if sep:
                            terms=anchors(request,0)
                            for line0 in head.splitlines():
                                if not line0.startswith('## ') or ': ' not in line0:continue
                                it=add(line0.split(': ',1)[1],'提及',cwd,True)
                                if it and terms and not it.get('chatLabel'):
                                    it.update(chatLabel=terms[0],chatTurn=turn,nearby=terms[1:],attachment=True)
                    elif a.get('phase')=='commentary':
                        remember('progress','\n'.join(x.get('text','') for x in a.get('content',[])))
                    elif a.get('phase') in (None,'final_answer'):
                        remember('assistant','\n'.join(x.get('text','') for x in a.get('content',[])))
                    for part in a.get('content',[]):
                        txt=part.get('text','')
                        if not txt.startswith(('<environment_context>','<permissions','<skills','<app-context>')):parse(txt,a.get('role'),cwd)
                elif t in ('custom_tool_call','function_call','exec_command_end'):
                    text=a.get('input') or a.get('arguments') or ' '.join(a.get('command') or [])
                    base=norm(a.get('cwd') or cwd)
                    try:
                        obj=json.loads(text)
                        if isinstance(obj,dict):
                            base=norm(obj.get('workdir') or base)
                            text=obj.get('cmd') or obj.get('patch') or obj.get('path') or text
                    except (ValueError,TypeError):pass
                    parse(text,'cmd',base)
                elif t in ('custom_tool_call_output','function_call_output'):
                    out=a.get('output')
                    parts=out if isinstance(out,list) else [out]
                    for part in parts:
                        txt=part.get('text','') if isinstance(part,dict) else part
                        if not isinstance(txt,str) or len(txt)>500000:continue
                        for hit in re.finditer(r'(?i)(?:[a-z]:[\\/]|(?:outputs|work)[\\/])[^<>"\r\n|?*]{1,440}?\.'+EXT+r'(?![\w.-])',txt.replace('\\\\','\\')):
                            add(hit[0],'提及',cwd)
            except (TypeError,AttributeError,ValueError,KeyError,IndexError):
                continue
        if cursor is not None:
            stream.seek(max(0,checkpoint-512))
            cursor.update(identity=identity, hints=hints if checkpoint_hints is None else checkpoint_hints, offset=checkpoint, tail=stream.read(min(512,checkpoint)),
                          turn=turn if checkpoint_records is None else checkpoint_turn,
                          records=checkpoint_records if checkpoint_records is not None else {k:v.copy() for k,v in records.items()})
    for item in records.values():
        try:
            item["exists"]=os.path.isfile(item["path"])
            item["stamp"]=os.path.getmtime(item["path"]) if item["exists"] else 0
        except OSError:
            item["exists"]=False
    roots=[HOME/'generated_images'/sid] if uuid.fullmatch(sid) else []
    if unique and any(Path(cwd).is_relative_to(Path.home()/'Documents'/folder) for folder in ('Codex','ChatGPT')):roots.append(Path(cwd)/'outputs')
    # A directory listing alone gives no evidence of a turn.
    turn=0
    for root in roots:
        if root.is_dir():
            for p in root.rglob('*'):
                if p.is_file() and os.path.normcase(str(p)) not in records:add(str(p),'目录')
    return sorted(records.values(),key=lambda x:(x['last'],x['stamp']),reverse=True)

def chat_plan(item,cursor):
    name=Path(item['path']).name
    turn=item.get('chatTurn') or item.get('generatedTurn') or item.get('last')
    if item['action']=='目录' or not turn:turn=None
    hints=cursor.get('hints',{})
    owners={}
    for n,roles in hints.items():
        for phrases in roles.values():
            for x in phrases:owners.setdefault(x.casefold(),set()).add(n)
    def phrases(n):
        roles=hints.get(n,{})
        candidates=[]
        for role in ('user','assistant','progress'):
            options=[x for x in roles.get(role,()) if x.casefold()!=name.casefold()]
            options.sort(key=lambda x:(len(owners[x.casefold()])>1,len(x)<5))
            if options:candidates.append(options[0])
        yield from sorted(candidates,key=lambda x:(len(owners[x.casefold()])>1,len(x)<5))
    plan={}
    def include(text,n):
        if text:plan.setdefault(text,n or None)
    if turn:
        for x in phrases(turn):include(x,turn)
        for x in [item.get('chatLabel'),*item.get('nearby',[])[:2]]:
            if x!=name:include(x,turn)
    # Unknown origin: use the newest available text only as a navigation clue.
    numbers=sorted(hints,key=lambda n:(abs(n-turn),n)) if turn else sorted(hints,reverse=True)
    for n in numbers:
        if n==turn:continue
        for x in phrases(n):
            if x not in plan:
                include(x,n)
                break
    entries=list(plan.items())
    # Prefer text for a known turn. For unassigned files only the name is direct evidence.
    if name not in plan:
        if turn:entries.insert(max(1,sum(n==turn for _,n in entries)),(name,turn))
        else:entries.insert(0,(name,None))
    return entries,turn
