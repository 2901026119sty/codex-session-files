from pathlib import Path
import os,sys,hashlib,json,subprocess,base64,time
from concurrent.futures import ThreadPoolExecutor

ROOT=Path(__file__).parent
CACHE=ROOT/'thumbnails'
pool=ThreadPoolExecutor(max_workers=1)
pending={}
cleaned=0

def key(path):
    st=path.stat()
    return hashlib.sha256(f"v1|{os.path.normcase(str(path))}|{st.st_size}|{st.st_mtime_ns}|{st.st_ctime_ns}".encode()).hexdigest()

def generate(batch):
    global cleaned
    CACHE.mkdir(exist_ok=True)
    if time.monotonic()-cleaned>3600 or not cleaned:
        cleaned=time.monotonic()
        try:
            entries=sorted((f.stat().st_mtime,f) for f in CACHE.glob('*.webp') if len(f.stem)==64)
            for _,f in entries[:-3000]:
                f.unlink(missing_ok=True)
        except OSError:pass
    try:
        result=subprocess.run([sys.executable,'-B',str(ROOT/'thumbs.py')],input=json.dumps(batch).encode(),stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=18,creationflags=subprocess.CREATE_NO_WINDOW)
        return result.returncode==0
    except (OSError,subprocess.TimeoutExpired):return False

def fetch(items):
    ready={};waiting=[];batch=[];warning=''
    try:CACHE.mkdir(exist_ok=True)
    except OSError:return dict(ready={},waiting=[],warning='无法建立缓存目录。请检查插件目录写入权限和磁盘空间。')
    for item in items:
        try:
            path=Path(item['path'])
            k=key(path)
            dest=CACHE/(k+'.webp')
            if dest.is_file():
                data=dest.read_bytes()
                if data[:4]==b'RIFF' and data[8:12]==b'WEBP' and len(data)<100000:
                    ready[item['id']]='data:image/webp;base64,'+base64.b64encode(data).decode()
                    pending.pop(k,None)
                    continue
            if k in pending and pending[k].done():
                job=pending.pop(k,None)
                if job.exception() or job.result() is False:
                    warning='写入或生成失败。请检查磁盘空间、目录权限和预览依赖。'
                continue
            if k not in pending:
                batch.append((str(path),item['ext'],k))
            waiting.append(item['id'])
        except (OSError,UnicodeError):pass
    if batch and sum(not f.done() for f in set(pending.values()))<3:
        future=pool.submit(generate,batch)
        for _,_,k in batch:pending[k]=future
    if len(pending)>128:
        for k,f in list(pending.items()):
            if f.done():pending.pop(k,None)
    return dict(ready=ready,waiting=waiting,warning=warning)

if __name__=='__main__':
    from viewer import preview
    failed=False
    for name,ext,k in json.load(sys.stdin.buffer):
        tmp=CACHE/(k+'.'+str(os.getpid())+'.tmp')
        try:
            path=Path(name)
            data=preview(path,dict(ext=ext,image=True),True)
            if key(path)!=k:continue
            tmp.write_bytes(base64.b64decode(data['src'].split(',',1)[1]))
            tmp.replace(CACHE/(k+'.webp'))
        except OSError:failed=True
        except Exception:pass
        finally:
            try:tmp.unlink(missing_ok=True)
            except OSError:pass

    if failed:sys.exit(1)
