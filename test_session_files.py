"""Run with python -B -m unittest. No access to real conversations or settings."""
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
import unittest

ROOT=Path(__file__).resolve().parent

class Service(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.home=Path(temp.name)
        self.log=self.home/"chat.jsonl"
        self.db=self.home/"state_1.sqlite"
        self.con=sqlite3.connect(self.db)
        self.addCleanup(self.con.close)
        self.p=subprocess.Popen([sys.executable,"-S","-B",ROOT/"server.py"],
                env=dict(os.environ,CODEX_HOME=str(self.home)),stdin=subprocess.PIPE,stdout=subprocess.PIPE)
        self.addCleanup(self.close)

    def close(self):
        self.p.stdin.close()
        self.p.wait(10)
        self.p.stdout.close()

    def rpc(self,method,**params):
        self.p.stdin.write((json.dumps(dict(jsonrpc="2.0",id=1,method=method,params=params))+"\n").encode())
        self.p.stdin.flush()
        return json.loads(self.p.stdout.readline())["result"]

    def call(self,name="session_files",**args):
        return self.rpc("tools/call",name=name,arguments=args)

    def init_db(self):
        self.con.execute("create table threads(id,rollout_path,cwd)")
        self.con.execute("insert into threads values('test',?,?)",(str(self.log),str(self.home)))
        self.con.commit()

    def message(self,file):
        (self.home/file).write_text("demo",encoding="utf8")
        return json.dumps(dict(type="response_item",payload=dict(type="message",role="assistant",
             content=[dict(text="[demo](./"+file+")")])))+"\n"

    def test_metric_svg(self):
        from importlib.util import find_spec
        if not (find_spec("PIL") and find_spec("resvg_py")):
            self.skipTest("optional SVG dependencies")
        from viewer import preview
        f=self.home/"metric.svg"
        f.write_text('<svg xmlns="http://www.w3.org/2000/svg" width="540mm" height="494mm" viewBox="0 0 540 494"><rect width="100" height="100"/></svg>')
        for small in (True,False):
            self.assertTrue(preview(f,{"ext":"svg"},small)["src"].startswith("data:image/webp;"))

    def test_visibility(self):
        tools=self.rpc("tools/list")["tools"]
        self.assertEqual([t["name"] for t in tools if "model" in t["_meta"]["ui"]["visibility"]],["open_session_files"])
        self.assertEqual(self.call("open_session_files")["structuredContent"],{"ready":True})

    def test_no_database(self):
        self.con.close()
        self.db.rename(self.home/"backup.sqlite")
        self.assertIn("D01", self.call()["content"][0]["text"])

    def test_installer_conflicts(self):
        from unittest.mock import patch
        import setup_windows as setup
        with patch.object(setup, "find_cli", return_value="dummy"), patch.object(setup,"settings",return_value={
              "plugins":{"session-files@other":{"enabled":True}}}):
            with self.assertRaisesRegex(ValueError,"C07"):
                setup.main()

    def test_no_cli(self):
        from unittest.mock import patch
        import setup_windows as setup
        with patch.object(setup, "find_cli", return_value=None), patch.object(setup,"DEST",self.home/"plugin"), patch.object(setup,"install") as install:
            with self.assertRaises(SystemExit) as result:
                setup.main()
            self.assertEqual(result.exception.code,2)
            install.assert_called_once_with(None)

    def test_guidance(self):
        self.assertIn("D02",self.call()["content"][0]["text"])
        self.init_db()
        self.assertIn("D05",self.call(session="test")["content"][0]["text"])
        self.assertIn("D04",self.call(session="unknown")["content"][0]["text"])

    def test_append_and_basic_mode(self):
        self.init_db()
        self.log.write_text(self.message("稿件.md")+self.message(".env.local")+self.message("auth.json")+
                            '{"type":"response_item","payload":null}'+"\n", encoding="utf8")
        def rows():
            return self.call(session="test")["structuredContent"]["files"]
        a=rows()
        self.assertEqual(len(a),1)
        def read(row):
            return self.call("session_file_action",session="test",action="preview",id=row["id"])
        self.assertEqual(read(a[0])["structuredContent"]["text"],"demo")
        fragment=self.message("demo.png")
        with self.log.open("a",encoding="utf8") as f:f.write(fragment[:20])
        self.assertEqual(len(rows()),1)
        with self.log.open("a",encoding="utf8") as f:f.write(fragment[20:])
        b=rows()
        self.assertEqual(len(b),2)
        self.assertIn("P02",read(next(x for x in b if x["image"]))["content"][0]["text"])
        self.assertEqual(a[0]["id"],next(x for x in b if not x["image"])["id"])
        self.log.write_text(self.message("new.txt"),encoding="utf8")
        self.assertEqual([x["ext"] for x in rows()],["txt"])

    def test_unwritable_cache(self):
        import thumbs
        from unittest.mock import patch
        with patch.object(thumbs,"CACHE",self.db):
            self.assertTrue(thumbs.fetch([])["warning"])

    def test_tool_only_round_lookup(self):
        from scanner import scan,chat_plan
        path=self.home/"sample.jpg"
        path.touch()
        def emit(kind,**fields):
            with self.log.open("a",encoding="utf8") as h:
                print(json.dumps(dict(type="response_item",payload=dict(type=kind,**fields))),file=h)
        def question():
            emit("task_started")
            emit("message",role="user",content=[dict(text="please check this again")])
        for _ in range(16):question()
        emit("custom_tool_call_output",output=str(path))
        c={}
        row=("id","title",self.log,str(self.home),0)
        item=scan(row,False,c)[0]
        self.assertEqual(chat_plan(item,c),([("please check this again",16),("sample.jpg",16)],16))
        emit("message",role="assistant",phase="final_answer",content=[dict(text="第十六轮的独特正文")])
        item=scan(row,False,c)[0]
        self.assertIn(("第十六轮的独特正文",16),chat_plan(item,c)[0])
        question()
        scan(row,False,c)
        self.assertEqual(chat_plan(item,c)[1],16)

    def test_missing_link(self):
        from scanner import scan
        txt="[report]("+ (self.home/"moved.pdf").as_posix()+")"
        self.log.write_text(json.dumps(dict(type="response_item",payload=dict(
            type="message",role="assistant",content=[dict(text=txt)])))+"\n")
        item=scan(("id","title",self.log,str(self.home),0),False)[0]
        self.assertFalse(item["exists"])
        self.assertEqual(item["chatLabel"],"report")

    def test_cmd_fallback(self):
        for name, mode in [('Install.cmd',''),('Uninstall.cmd',' --remove')]:
            lines=[line.strip() for line in (ROOT/name).read_text("utf8").splitlines()
                   if ' -B setup_windows.py' in line]
            self.assertEqual(len(lines),2)
            self.assertTrue(all(line.endswith("setup_windows.py"+mode) for line in lines))

    def test_uninstall_cache(self):
        import setup_windows as setup
        from unittest.mock import patch
        base=self.home/"CodexSessionFiles"
        dest=base/"library/plugins/session-files"
        home=self.home/"codex"
        roots=[dest,base/"previous-0123abcd",home/"plugins/cache"/setup.MARKET/"session-files/1.4.1.1"]
        for root in roots:
            cache=root/"thumbnails"
            cache.mkdir(parents=True)
            for name in ['a'*64+'.webp','b'*64+'.123.tmp','original.webp','notes.txt']:
                (cache/name).touch()
        outside=base/"previous-other/thumbnails"/('a'*64+'.webp')
        outside.parent.mkdir(parents=True)
        outside.touch()
        with patch.multiple(setup,BASE=base,DEST=dest,HOME=home), patch.object(
                setup,'find_cli',return_value='dummy'), patch.object(setup,'settings',
                return_value={'plugins':{setup.ID:{}}}),patch.object(setup,'run') as run,patch.object(
                sys,'argv',['setup_windows.py','--remove']):
            run.return_value.returncode=1
            with self.assertRaisesRegex(ValueError,'U01'):setup.main()
            self.assertTrue((dest/"thumbnails"/('a'*64+'.webp')).exists())
            run.return_value.returncode=0
            setup.main()
            setup.main()
        self.assertTrue(outside.exists())
        for root in roots:
            self.assertEqual({f.name for f in (root/"thumbnails").iterdir()},{'original.webp','notes.txt'})

    def test_image_event_turn_and_neighbors(self):
        import scanner
        from unittest.mock import patch
        sid='00000000-0000-0000-0000-000000000001'
        folder=self.home/'generated_images'/sid
        folder.mkdir(parents=True)
        img=folder/'image.png'
        img.touch()
        (folder/'orphan.png').touch()
        def emit(kind,**attrs):
            with self.log.open("a",encoding="utf8") as stream:
                print(json.dumps(dict(type='event_msg',payload=dict(type=kind,**attrs))),file=stream)
        cursor={}
        row=(sid,"chat",self.log,str(self.home),0)
        with patch.object(scanner,'HOME',self.home):
            for n in range(1,6):
                emit('task_started')
                if n==3:
                    emit('item_completed',thread_id=sid,item=dict(kind='image_gen.generation',
                         status='completed',savedPath=str(img)))
                else:emit('message',role='user',content=[dict(text=f"distinct question {n}")])
                files=scanner.scan(row,False,cursor)
            self.assertEqual(files,scanner.scan(row,False))
            target,other=files
            self.assertEqual(target["generatedTurn"],3)
            plan,turn=scanner.chat_plan(target,cursor)
            self.assertEqual([n for _,n in plan],[2,3,4,1,5])
            self.assertEqual(other["last"],0)
            self.assertIsNone(scanner.chat_plan(other,cursor)[1])
            self.assertEqual(scanner.chat_plan(other,cursor)[0][1][1],5)
            img.unlink()
            target=scanner.scan(row,False)[0]
            self.assertFalse(target["exists"])
            self.assertEqual(scanner.chat_plan(target,cursor)[1],3)

    def test_short_event_text_and_no_turn_metadata(self):
        from scanner import scan,chat_plan
        self.log.write_text(json.dumps(dict(type='event_msg',payload=dict(type='user_message',message='继续')))+'\n',encoding='utf8')
        c={}
        scan(('id','title',self.log,str(self.home),0),False,c)
        plan,turn=chat_plan(dict(path='x.png',action='目录',last=0),c)
        self.assertIsNone(turn)
        self.assertIn(('继续',None),plan)

    def test_same_turn_text_before_raw_name_and_repeat(self):
        from scanner import chat_plan
        hints={1:{'user':('继续',)},2:{'user':('继续',),'assistant':('已经画好二层的灯光示意图',)},3:{'user':('请修改第三张图',)}}
        item=dict(path='abc.png',action='提及',last=2,chatLabel='abc.png')
        plan,turn=chat_plan(item,dict(hints=hints))
        self.assertEqual(plan[0],('已经画好二层的灯光示意图',2))
        self.assertIn(('继续',2),plan)
        self.assertEqual(plan[-1][1],3)

if __name__=="__main__":
    unittest.main()
