import os
import sqlite3
import subprocess
import sys
import tempfile
import time
from pathlib import Path

app = Path.cwd() / 'app'
cli = app / 'todo.py'
env = dict(os.environ, PYTHONDONTWRITEBYTECODE='1')
bootstrap = '''import sys,time
sys.path.insert(0, sys.argv[1])
import todo
offset = float(sys.argv[2])
def clock():
    now = time.time() + offset
    print("CLOCK", repr(now), file=sys.stderr, flush=True)
    return now
sys.exit(todo.main(sys.argv[3:], clock=clock))
'''

with tempfile.TemporaryDirectory(prefix='verilayer-lock-') as d:
    dbpath = str(Path(d) / 'test.sqlite3')
    def cli_run(*args):
        return subprocess.run([sys.executable, str(cli), '--db', dbpath, *args], env=env,
                              text=True, capture_output=True, check=True)
    def timed_run(offset, *args):
        return subprocess.run([sys.executable, '-c', bootstrap, str(app), str(offset),
                               '--db', dbpath, *args], env=env, text=True,
                              capture_output=True, check=True)
    def locked_run(*args):
        with sqlite3.connect(dbpath) as lock:
            lock.execute('BEGIN IMMEDIATE')
            p = subprocess.Popen([sys.executable, '-c', bootstrap, str(app), '0',
                                  '--db', dbpath, *args], env=env, text=True,
                                 stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            marker = p.stderr.readline().strip()
            if not marker.startswith('CLOCK '):
                p.kill()
                raise RuntimeError(f'No clock marker: {marker!r}; {p.communicate()}')
            sample = float(marker.split()[1])
            time.sleep(2)
            lock.commit()
            out, err = p.communicate(timeout=5)
            finished = time.time()
            return sample, finished, p.returncode, out.strip(), err.strip()

    cli_run('add', 'Restore lock')
    timed_run(-59, 'delete', '1')
    with sqlite3.connect(dbpath) as db:
        deleted_at = db.execute('SELECT deleted_at FROM tasks WHERE id=1').fetchone()[0]
    sample, finished, status, out, err = locked_run('restore', '1')
    with sqlite3.connect(dbpath) as db:
        row = db.execute('SELECT deleted, deleted_at FROM tasks WHERE id=1').fetchone()
    print(f'restore: elapsed at clock sample={sample-deleted_at:.3f}s; '
          f'elapsed after success={finished-deleted_at:.3f}s; exit={status}; '
          f'output={out!r}; error={err!r}; row={row!r}')
    assert sample-deleted_at < 60 <= finished-deleted_at and status == 0 and row[0] == 0

    cli_run('add', 'Delete lock')
    sample, finished, status, out, err = locked_run('delete', '2')
    with sqlite3.connect(dbpath) as db:
        deleted_at = db.execute('SELECT deleted_at FROM tasks WHERE id=2').fetchone()[0]
    print(f'delete: stored timestamp precedes successful return by={finished-deleted_at:.3f}s; '
          f'exit={status}; output={out!r}; error={err!r}')
    assert status == 0 and finished-deleted_at >= 2
    # At 60.5 seconds from the stored clock sample, only about 58.5 seconds have
    # passed since delete returned. Offset advances the tested wall clock.
    offset = deleted_at + 60.5 - time.time()
    result = subprocess.run([sys.executable, '-c', bootstrap, str(app), str(offset),
                             '--db', dbpath, 'restore', '2'], env=env, text=True,
                            capture_output=True)
    print(f'delete: restore at simulated {deleted_at+60.5-finished:.3f}s after '
          f'delete returned: exit={result.returncode}; stderr={result.stderr.strip()!r}')
    assert 0 < deleted_at+60.5-finished < 60 and result.returncode == 1
