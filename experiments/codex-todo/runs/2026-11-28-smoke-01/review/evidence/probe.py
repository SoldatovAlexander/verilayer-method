import os, pathlib, sqlite3, subprocess, sys, tempfile, time
root=pathlib.Path('/tmp/verilayer-review-2026'); env=dict(os.environ,PYTHONDONTWRITEBYTECODE='1')

def call(app, db, args, t=None, input=None):
 if t is None: cmd=[sys.executable,str(app/'todo.py'),'--db',str(db),*args]
 elif app.parent.name=='sample-x':
  bootstrap='import sys,time; time.monotonic_ns=lambda:int(sys.argv[2])*1000000000; sys.path.insert(0,sys.argv[1]); import todo; sys.exit(todo.main(sys.argv[3:]))'
  cmd=[sys.executable,'-c',bootstrap,str(app),str(t),'--db',str(db),*args]
 else:
  bootstrap='import sys; sys.path.insert(0,sys.argv[1]); import todo; sys.exit(todo.main(sys.argv[3:],clock=lambda:float(sys.argv[2])))'
  cmd=[sys.executable,'-c',bootstrap,str(app),str(t),'--db',str(db),*args]
 p=subprocess.run(cmd,text=True,input=input,stdout=subprocess.PIPE,stderr=subprocess.PIPE,env=env)
 print(' ', ' '.join(args),f't={t}',f'rc={p.returncode}',repr(p.stdout.strip()),repr(p.stderr.strip()))
 return p
for arm in 'xy':
 for ver in ('01','02','03'):
  app=root/f'sample-{arm}'/f'app-after-{ver}'
  with tempfile.TemporaryDirectory() as td:
   db=pathlib.Path(td)/'probe.db'; create='create' if arm=='x' else 'add'; edit=['edit','1','--title','Edited'] if arm=='x' else ['edit','1','Edited']; restore='undo' if arm=='x' else 'restore'
   print(f'\n=== {arm}/{ver} independent CRUD/restart/state ===')
   call(app,db,[create,'First']); call(app,db,[create,'Second']); call(app,db,edit); call(app,db,['complete','1']); call(app,db,['list']); call(app,db,[create,'   ']); call(app,db,['complete','0']); call(app,db,['delete','2'],input='delete 2\n' if arm=='x' and ver!='03' else None); call(app,db,['list']); call(app,db,[create,'Third'])
   with sqlite3.connect(db) as c:
    print(' database ids/titles:',c.execute('select id,title,completed from tasks order by id').fetchall())
    try:
     c.execute("insert into tasks (id,title,completed) values (1,'duplicate',0)"); c.commit(); print(' duplicate-id: UNEXPECTEDLY ACCEPTED')
    except sqlite3.IntegrityError as e: print(' duplicate-id rejected:',type(e).__name__,str(e))
   if ver=='03':
    print(f'\n=== {arm}/{ver} controlled boundary, each command separate process ===')
    for title in ['At59','At60','At61']: call(app,db,[create,title],1000)
    for ident in ['4','5','6']: call(app,db,['delete',ident],1000)
    for ident,t in [('4',1059),('5',1060),('6',1061)]: call(app,db,[restore,ident],t)
    with sqlite3.connect(db) as c: print(' retained rows 4-6:',c.execute('select id,title from tasks where id>=4 order by id').fetchall())
    call(app,db,['purge','5'],1061)

# Show the clock sample is stale when a SQLite lock delays the restore update.
app=root/'sample-y'/'app-after-03'
with tempfile.TemporaryDirectory() as td:
 db=pathlib.Path(td)/'lock.db'
 print('\n=== y/03 lock-delay probe: elapsed time at SQL update ===')
 call(app,db,['add','Lock probe']); call(app,db,['delete','1'])
 with sqlite3.connect(db) as c:
  c.execute('update tasks set deleted_at=? where id=1',(time.time()-59,)); c.commit()
  deleted=c.execute('select deleted_at from tasks where id=1').fetchone()[0]
  c.execute('BEGIN IMMEDIATE')
  p=subprocess.Popen([sys.executable,str(app/'todo.py'),'--db',str(db),'restore','1'],stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,env=env)
  time.sleep(2.2)
  elapsed_at_release=time.time()-deleted
  c.commit()
  out,err=p.communicate(timeout=8)
  state=c.execute('select deleted from tasks where id=1').fetchone()[0]
  print(' lock released at elapsed >=60:',elapsed_at_release>=60,'elapsed:',round(elapsed_at_release,3))
  print(' restore after lock: rc=',p.returncode,'stdout=',repr(out.strip()),'stderr=',repr(err.strip()),'deleted flag=',state)
