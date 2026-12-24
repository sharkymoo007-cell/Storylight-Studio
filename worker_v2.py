"""One local Blender job at a time across dashboard and MCP callers."""
import os,time,json,traceback,sys
import render_v2
from engine_v2 import dbopen,sql,rows,one,project,base,HOME,VERSIONS,event,init,local
def claim():
    with dbopen() as db:
        db.execute('BEGIN IMMEDIATE')
        for j in rows(db,"SELECT * FROM jobs WHERE state='running'"):
            sql(db,"UPDATE jobs SET state='interrupted', detail='Worker exited. Resume to continue.' WHERE id=?",j['id'])
        for j in rows(db,"SELECT * FROM jobs WHERE state='queued' ORDER BY id"):
            if j['after_job'] and one(db,'SELECT state FROM jobs WHERE id=?',j['after_job'])['state']!='complete':continue
            parent=j['parent']
            if parent and one(db,'SELECT state FROM jobs WHERE id=?',parent)['state']!='complete':continue

            sql(db,"UPDATE jobs SET state='running',worker=?,started=?,detail='Preparing' WHERE id=?",os.getpid(),time.time(),j['id'])
            return j
def process(j):
    id=j['id'];k=j['project']
    def progress(fraction,detail):
        with dbopen() as db:sql(db,'UPDATE jobs SET fraction=?,detail=? WHERE id=?',fraction,detail,id)
    def cancelled():
        with dbopen() as db:return bool(sql(db,'SELECT cancel FROM jobs WHERE id=?',id).fetchone()[0])
    try:
        with dbopen() as db:
            pr=project(db,k);src=base(pr,j['parent'])
            stems={r['kind']:local(r['path']) for r in rows(db,"SELECT * FROM assets WHERE project=? AND kind IN ('music','effects') AND path!='' ORDER BY id",k)}
        options=json.loads(j['options'])
        extra=dict(stems=stems) if stems else {}
        result=render_v2.run(src,VERSIONS/str(id),options,progress,cancelled,**extra)
        state='complete';message='Ready for review'
    except Exception as e:
        state='cancelled' if isinstance(e,InterruptedError) else 'failed'
        message=str(e)[:600];result={}
        traceback.print_exc()
    with dbopen() as db:
        sql(db,'UPDATE jobs SET state=?,detail=?,result=?,ended=? WHERE id=?',state,message,json.dumps(result),time.time(),id)
        event(db,k,f"Job {id} · {state}")
def main():
    init()
    # Lock is released by Windows on process exit.
    import msvcrt
    with open(HOME/'worker.lock','a+b') as f:
        f.seek(0)
        try:msvcrt.locking(f.fileno(),msvcrt.LK_NBLCK,1)
        except OSError:return
        empty=0
        while empty<4:
            j=claim()
            if j:
                process(j);empty=0
            else:time.sleep(.5);empty+=1
if __name__=='__main__':main()
