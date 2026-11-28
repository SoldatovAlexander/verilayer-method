import os, pathlib, subprocess, sys
root=pathlib.Path('/tmp/verilayer-review-2026')
env=dict(os.environ, PYTHONDONTWRITEBYTECODE='1')
for arm in 'xy':
 for n in ('01','02','03'):
  app=root/f'sample-{arm}'/f'app-after-{n}'
  print(f'\n=== {arm} after {n}: test suite ===',flush=True)
  cmd=[sys.executable,'-m','unittest','discover','-s','tests','-v']
  print('$', ' '.join(cmd),flush=True)
  p=subprocess.run(cmd,cwd=app,env=env,text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
  print(p.stdout,end=''); print('exit:',p.returncode,flush=True)
  probe='durability_probe.py' if arm=='x' else 'check_restart.py'
  print('$',sys.executable,'tests/'+probe,flush=True)
  p=subprocess.run([sys.executable,'tests/'+probe],cwd=app,env=env,text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
  print(p.stdout,end=''); print('exit:',p.returncode,flush=True)
