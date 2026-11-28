import os, pathlib, sqlite3, subprocess, sys, tempfile, time
app=pathlib.Path('/tmp/verilayer-review-2026/sample-y/app-after-03')
env=dict(os.environ,PYTHONDONTWRITEBYTECODE='1')
with tempfile.TemporaryDirectory() as td:
 db=pathlib.Path(td)/'db'
 def cli(*args):
  return subprocess.run([sys.executable,str(app/'todo.py'),'--db',str(db),*args],text=True,capture_output=True,env=env,check=True).stdout.strip()
 print('add:',cli('add','delete lock'))
 with sqlite3.connect(db) as c:
  c.execute('BEGIN IMMEDIATE')
  p=subprocess.Popen([sys.executable,str(app/'todo.py'),'--db',str(db),'delete','1'],stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,env=env)
  time.sleep(2.2)
  release_start=time.time()
  c.commit()
  out,err=p.communicate(timeout=8)
  after_commit=time.time()
  deleted_at=c.execute('select deleted_at from tasks where id=1').fetchone()[0]
  print('delete rc:',p.returncode,'output:',repr(out.strip()),'stderr:',repr(err.strip()))
  print('stored timestamp precedes observed completed delete by seconds:',round(after_commit-deleted_at,3))
  now=after_commit+59
  boot='import sys;sys.path.insert(0,sys.argv[1]);import todo;sys.exit(todo.main(sys.argv[3:],clock=lambda:float(sys.argv[2])))'
  q=subprocess.run([sys.executable,'-c',boot,str(app),str(now),'--db',str(db),'restore','1'],text=True,capture_output=True,env=env)
  print('injected time: 59 seconds after observed successful deletion; stored elapsed:',round(now-deleted_at,3))
  print('injected time minus pre-release lower bound:',round(now-release_start,3),'seconds (<60 proves commit was less than 60 seconds earlier)')
  print('restore rc:',q.returncode,'output:',repr(q.stdout.strip()),'stderr:',repr(q.stderr.strip()))
