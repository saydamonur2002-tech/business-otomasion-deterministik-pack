"""Bounded Linux operations. Each invocation owns a fresh private directory."""
import base64
import csv
import hashlib
import io
import json
import os
import queue
import resource
import shutil
import socket
import sqlite3
import subprocess
import sys
import threading
import time
import zipfile
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from urllib.request import build_opener, ProxyHandler, Request


def check(condition):
    if not condition:
        raise RuntimeError('independent verification failed')


def cmd(p, *args, data=None, env=None):
    return subprocess.run(args, cwd=p, input=data, capture_output=True, check=True,
                          timeout=45 if "pip" in args else 10, env=env).stdout


def sha(b):
    return hashlib.sha256(b).hexdigest()


def database(n, p, b, rows):
    f = p/'main.db'
    with closing(sqlite3.connect(f)) as db:
        q = db.execute
        q('CREATE TABLE samples(id INTEGER PRIMARY KEY, watts INTEGER)')
        db.executemany('INSERT INTO samples VALUES (?,?)', rows)
        db.commit()
        if n == 2:
            q('INSERT INTO samples VALUES (-1,0)')
            q('UPDATE samples SET watts=1 WHERE id=-1')
            check(q('SELECT watts FROM samples WHERE id=-1').fetchone() == (1,))
            q('DELETE FROM samples WHERE id=-1')
        elif n == 4:
            q('CREATE INDEX power ON samples(watts)')
            check('power' in q('EXPLAIN QUERY PLAN SELECT * FROM samples WHERE watts=0').fetchone()[-1])
        elif n in (5, 7):
            f = p/'copy.db'
            with closing(sqlite3.connect(f)) as dest:
                if n == 5:
                    dest.executescript('\n'.join(db.iterdump()))
                else:
                    db.backup(dest)
        elif n == 6:
            q('CREATE TABLE moved AS SELECT * FROM samples')
            q('DROP TABLE samples')
            q('ALTER TABLE moved RENAME TO samples')
        elif n == 8:
            q('PRAGMA cache_size=-512')
            q('SELECT sum(watts) FROM samples').fetchone()
            q('PRAGMA shrink_memory')
            check(q('PRAGMA cache_size').fetchone() == (-512,))
        elif n == 9:
            q('ALTER TABLE samples ADD COLUMN unit TEXT DEFAULT "W"')
            check(q('SELECT DISTINCT unit FROM samples').fetchall() == [('W',)])
        db.commit()
    with closing(sqlite3.connect(f)) as db:
        check(db.execute('PRAGMA integrity_check').fetchone() == ('ok',))
        actual = db.execute('SELECT id, watts FROM samples ORDER BY id').fetchall()
        check(actual == sorted(rows))
        return actual


def data(n, p, b, rows):
    if n == 1:
        return {k: int(v.split()[0]) for line in Path('/proc/self/status').read_text().splitlines() for k, v in [line.split(':',1)] if k in ('Pid','Threads','VmRSS')}
    if n == 2:
        return [(r['target_pct'], r['power_w']) for r in json.loads(b)]
    if n == 3:
        lines = [' %d,%d ' % r for r in rows]
        return list(dict.fromkeys(x.strip() for x in lines + lines if x.strip()))
    if n == 4:
        return [(k, v*1000) for k,v in rows]
    if n == 6:
        return [r for r in rows if r[0] >= 50]
    if n == 7:
        power = dict(rows)
        return [(r['target_pct'], r['ssj_ops_s'], power[r['target_pct']]) for r in json.loads(b)]
    if n == 8:
        return {str(k): 'high' if v >= 250 else 'low' for k,v in rows}
    if n == 9:
        with (p/'stream').open('w') as stream:
            for r in json.loads(b):
                print(json.dumps(r), file=stream)
        with (p/'stream').open() as stream:
            return sum(json.loads(line)['power_w'] for line in stream)
    if n == 10:
        return network(10,p,b,rows)
    out = io.StringIO()
    csv.writer(out).writerows(rows)
    return out.getvalue()


def storage(n,p,b,rows):
    src, dest = p/'input', p/'output'
    src.write_bytes(b)
    if n == 1:
        network(9,p,b,rows)
        shutil.copyfile(p/'received', dest)
        (p/'received').unlink()
        check(not (p/'received').exists())
    elif n == 2:
        dest = p/sha(b)
        src.rename(dest)
    elif n in (3,4):
        with dest.open('wb') as f:
            f.truncate(8*1024**2)
            if n == 3:
                f.seek(4096)
                f.write(b)
        if n == 3:
            with dest.open('rb') as f:
                f.seek(4096)
                check(f.read(len(b)) == b)
            return dest.stat().st_size
        cmd(p,'mkfs.ext4','-q','output')
        cmd(p,'debugfs','-w','-R','write input /data','output')
        check(cmd(p,'debugfs','-R','cat /data','output') == b)
        return sha(b)
    elif n == 5:
        shutil.copy(src,p/'v1')
        src.write_bytes(b+b'\n')
        shutil.copy(src,p/'v2')
        check((p/'v2').read_bytes() == b+b'\n')
        dest = p/'v1'
    elif n == 6:
        cmd(p,'zip','-q','a.zip','input')
        with zipfile.ZipFile(p/'a.zip') as z:
            check(z.read('input') == b)
        return base64.b64encode((p/'a.zip').read_bytes()).decode()
    elif n in (7,8):
        shutil.copy2(src,dest)
        if n == 8:
            src.unlink()
            shutil.copy2(dest,src)
            dest = src
    elif n == 9:
        with dest.open('wb') as f:
            os.posix_fallocate(f.fileno(),0,65536)
        check(dest.stat().st_blocks*512 >= 65536)
        dest.write_bytes(b)
    check(dest.read_bytes() == b)
    return sha(dest.read_bytes())


def container(p,b,inspect_network=False):
    args = ['bwrap','--unshare-all','--die-with-parent','--ro-bind','/usr','/usr',
            '--symlink','usr/lib','/lib','--symlink','usr/lib64','/lib64',
            '--proc','/proc','--dev','/dev','--chdir','/']
    code = """import os,sys,socket,hashlib,json
print(json.dumps([os.readlink('/proc/self/ns/net'),socket.if_nameindex(),
                  hashlib.sha256(sys.stdin.buffer.read()).hexdigest()]))"""
    namespace, interfaces, digest = json.loads(cmd(p,*args,sys.executable,'-I','-c',code,data=b))
    check(namespace != os.readlink('/proc/self/ns/net') and digest == sha(b))
    if inspect_network:
        check([name for _,name in interfaces] == ['lo'])
    return digest


def dns(p,b):
    # No upstream resolvers. Serve a private test zone only on loopback.
    with socket.socket(socket.AF_INET,socket.SOCK_DGRAM) as s:
        s.bind(('127.0.0.1',0))
        port = str(s.getsockname()[1])
    address = '127.0.0.'+str(2+b[0]%240)
    args = ['dnsmasq','--user=','--group=','--no-daemon','--conf-file=/dev/null',
            '--no-resolv','--no-hosts','--port='+port,'--listen-address=127.0.0.1',
            '--bind-interfaces','--address=/app.test/'+address]
    with subprocess.Popen(args,cwd=p,stderr=subprocess.PIPE) as proc:
        try:
            for i in range(20):
                time.sleep(.01)
                check(proc.poll() is None)
                try:
                    result = cmd(p,'dig','@127.0.0.1','-p',port,'app.test','+short','+tries=1','+time=1')
                    check(result.strip().decode()==address)
                    return address
                except subprocess.CalledProcessError:
                    continue
            raise RuntimeError('DNS unavailable')
        finally:
            proc.terminate()
            proc.wait(timeout=3)


def forward(p,b,balanced):
    from contextlib import ExitStack
    def receive(s):
        s.settimeout(3)
        with s.makefile('rb') as stream:
            return stream.read(len(b))

    def backend(server,index):
        with server.accept()[0] as peer:
            body = receive(peer)
            (p/str(index)).write_bytes(body)
            peer.sendall(sha(body).encode())

    def route(front,targets):
        for i in range(len(targets)):
            with front.accept()[0] as client, socket.create_connection(targets[i%len(targets)],3) as upstream:
                upstream.sendall(receive(client))
                client.sendall(upstream.makefile('rb').read(64))

    with ExitStack() as stack:
        def listener():
            s = stack.enter_context(socket.socket())
            s.settimeout(3)
            s.bind(('127.0.0.1',0))
            s.listen()
            return s
        front = listener()
        back = [listener() for _ in range(2 if balanced else 1)]
        pool = stack.enter_context(ThreadPoolExecutor(3))
        jobs = [pool.submit(backend,s,i) for i,s in enumerate(back)]
        jobs.append(pool.submit(route,front,[s.getsockname() for s in back]))
        for i in range(len(back)):
            with socket.create_connection(front.getsockname(),3) as client:
                client.sendall(b)
                check(client.makefile('rb').read(64)==sha(b).encode())
        for job in jobs:
            job.result()
        for i in range(len(back)):
            check((p/str(i)).read_bytes()==b)
    return sha(b)


def network(n,p,b,rows):
    if n in (6,8):
        return private_network(p,n)
    if n == 1:
        return container(p,b,True)
    if n == 2:
        # Allocate a loopback endpoint from the local 127/8 pool.
        with socket.socket() as s:
            address = '127.0.0.'+str(2+int(sha(b)[:2],16)%240)
            s.bind((address,0))
            s.listen()
            with socket.create_connection(s.getsockname(),3) as client, s.accept()[0] as peer:
                check(client.getpeername()[0]==address)
                client.sendall(b)
                check(peer.makefile('rb').read(len(b))==b)
            return address
    if n == 3:
        return dns(p,b)
    if n in (4,5):
        return forward(p,b,n==5)
    class Handler(BaseHTTPRequestHandler):
        def log_message(self,*args):
            pass

        def do_POST(self):
            body = self.rfile.read(int(self.headers['Content-Length']))
            (p/'received').write_bytes(body)
            if n == 12:
                (p/'webhook.sha').write_text(worker(p,body))
            self.send_response(201)
            self.end_headers()
            self.wfile.write(sha(body).encode())

        def do_GET(self):
            self.send_response(200)
            self.end_headers()
            self.wfile.write((p/'received').read_bytes())

    with HTTPServer(('127.0.0.1',0),Handler) as server:
        server.timeout = 3
        url = 'http://127.0.0.1:%s/data' % server.server_port
        if n == 7:
            check(server.socket.getsockopt(socket.SOL_SOCKET,socket.SO_ACCEPTCONN))
        for body in ((b,None,None,None) if n == 17 else (b,None)):
            t = threading.Thread(target=server.handle_request)
            t.start()
            try:
                with build_opener(ProxyHandler({})).open(Request(url,data=body),timeout=3) as r:
                    response = r.read()
                    check(response == (sha(b).encode() if body else b))
            finally:
                t.join()
    if n == 12:
        check((p/'webhook.sha').read_text() == sha(b))
    if n == 19:
        with socket.socket() as probe:
            probe.settimeout(1)
            check(probe.connect_ex(server.server_address) != 0)
    check((p/'received').read_bytes() == b and server.fileno() == -1)
    return sha(response)


def worker(p,b):
    return cmd(p,'sha256sum',data=b).split()[0].decode()


def compute(n,p,b,rows):
    if n in (4,5):
        from .hardware import gpu, invoke
        return gpu() if n == 4 else invoke(b)
    if n==1:
        return virtual_machine(p,False)
    if n == 2:
        return container(p,b)
    chunks = [b[i::4] for i in range(4)]
    if n == 3:
        script = """import os,resource,sys,hashlib
os.sched_setaffinity(0,{min(os.sched_getaffinity(0))})
resource.setrlimit(resource.RLIMIT_AS,(67108864,67108864))
print(len(os.sched_getaffinity(0)),resource.getrlimit(resource.RLIMIT_AS)[0],
      hashlib.sha256(sys.stdin.buffer.read()).hexdigest())"""
        out = cmd(p,sys.executable,'-I','-c',script,data=b).decode().split()
        check(out == ['1','67108864',sha(b)])
        return out
    if n == 9:
        start = time.monotonic()
        with ThreadPoolExecutor(1) as pool:
            time.sleep(0.01)
            result = pool.submit(worker,p,b).result()
        check(time.monotonic()-start >= .01 and result == sha(b))
        return result
    if n == 6:
        out = [worker(p,x) for x in chunks]
    else:
        with ThreadPoolExecutor(4) as pool:
            if n == 8:
                pool.submit(worker,p,b).result()
                gate = threading.Barrier(4,timeout=3)
                def scaled(x):
                    gate.wait()
                    return worker(p,x)
                out = list(pool.map(scaled,chunks))
            else:
                out = list(pool.map(lambda x: worker(p,x),chunks))
    check(out == list(map(sha,chunks)))
    return out


def integration(n,p,b,rows):
    f = p/'event'
    if n in (1,2):
        return network(12 if n == 2 else 10,p,b,rows)
    if n == 3:
        q = queue.Queue()
        for row in rows:
            q.put(row)
        out = [q.get_nowait() for _ in rows]
        check(out == rows and q.empty())
        return out
    if n == 4:
        event = threading.Event()
        def listener():
            check(event.wait(2))
            f.write_bytes(b)
        with ThreadPoolExecutor(1) as pool:
            future = pool.submit(listener)
            event.set()
            future.result()
    elif n in (5,7):
        return compute(6 if n == 5 else 7,p,b,rows)
    elif n in (6,11):
        f.write_bytes(cmd(p,'gzip','-dc',data=cmd(p,'gzip','-c',data=b)))
    elif n == 8:
        for name in ('gzip','sha256sum'):
            check(shutil.which(name) and name.encode() in cmd(p,name,'--version'))
        return ['gzip','sha256sum']
    elif n == 9:
        try:
            cmd(p,'cp','source','event')
        except subprocess.CalledProcessError:
            (p/'source').write_bytes(b)
            cmd(p,'cp','source','event')
    elif n == 10:
        f.write_text(json.dumps({'status':'complete','digest':worker(p,b)}))
        state = json.loads(f.read_bytes())
        check(state == {'status':'complete','digest':sha(b)})
        return state
    check(f.read_bytes() == b)
    return worker(p,f.read_bytes())


def monitoring(n,p,b,rows):
    log = p/'audit'
    if n == 1:
        return data(1,p,b,rows)
    if n in (2,4,8,10):
        with log.open('ab') as stream:
            for target in ('/proc/self/status','missing'):
                proc = subprocess.run(['stat',target],cwd=p,stderr=subprocess.PIPE,
                                      stdout=subprocess.DEVNULL,timeout=3)
                print_record = [target,proc.returncode,proc.stderr.decode(),sha(b)]
                stream.write(json.dumps(print_record).encode()+b'\n')
        records = [json.loads(line) for line in log.read_text().splitlines()]
        check(records[0][1] == 0 and records[1][1] != 0 and 'No such file' in records[1][2])
        if n == 4:
            return [r for r in records if r[1]]
        if n == 8:
            if records[1][1]:
                (p/'alarm').write_text(records[1][2])
            return (p/'alarm').read_text()
        return records
    if n == 3:
        with subprocess.Popen(['cat'],stdin=subprocess.PIPE,stdout=subprocess.PIPE,cwd=p) as proc:
            check(proc.poll() is None and Path(f'/proc/{proc.pid}/comm').read_text().strip() == 'cat')
            check(proc.communicate(b,timeout=3)[0] == b)
            return proc.returncode
    if n in (5,9):
        result = network(19 if n == 9 else 10,p,b,rows)
        return result
    start = time.perf_counter_ns()
    check(worker(p,b) == sha(b))
    elapsed = time.perf_counter_ns()-start
    check(elapsed > 0)
    return elapsed if n == 6 else {'elapsed_ns':elapsed,'over_1ms':elapsed>1000000}


def continuity(n,p,b,rows):
    f = p/'primary'
    backup = p/'secondary'
    f.write_bytes(b)
    if n == 1:
        for attempt in range(2):
            with subprocess.Popen(['cat'],stdin=subprocess.PIPE,stdout=subprocess.PIPE,cwd=p) as proc:
                if not attempt:
                    proc.terminate()
                    check(proc.wait(timeout=3) != 0)
                else:
                    output = proc.communicate(b,timeout=3)[0]
                    check(output == b and proc.returncode == 0)
                    return sha(output)
    if n == 4:
        cmd(p,'tar','cf','recovery.tar','primary')
        f.unlink()
        cmd(p,'tar','xf','recovery.tar')
    if n in (2,3,5):
        shutil.copyfile(f,backup)
        if n == 2:
            f.write_bytes(b'')
            if worker(p,f.read_bytes()) != sha(b):
                backup.replace(f)
        if n == 3:
            f.unlink()
            try:
                f.read_bytes()
            except FileNotFoundError:
                f = backup
        if n == 5:
            f = backup
    if n == 7:
        return network(17,p,b,rows)
    result = worker(p,f.read_bytes())
    check(result == sha(b))
    return result


def economics(n,p,b,rows):
    if n == 1:
        start = time.process_time_ns()
        for _ in range(100):
            sha(b)
        return {'cpu_ns':time.process_time_ns()-start,
                'rss_kib':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss}
    if n == 4:
        with closing(sqlite3.connect(p/'quota')) as db:
            db.execute('CREATE TABLE files(data BLOB)')
            db.execute('PRAGMA max_page_count=3')
            try:
                db.execute('INSERT INTO files VALUES (zeroblob(65536))')
            except sqlite3.OperationalError as exc:
                check(exc.sqlite_errorcode == sqlite3.SQLITE_FULL)
                return db.execute('SELECT count(*) FROM files').fetchone()[0]
            raise RuntimeError('quota bypassed')
    if n == 7:
        for name in ('used','unused'):
            (p/name).write_bytes(b)
        manifest = {'used'}
        return sorted(x.name for x in p.iterdir() if x.name not in manifest)
    if n == 8:
        import gzip
        compressed = cmd(p,'gzip','-c',data=b)
        check(gzip.decompress(compressed) == b)
        return min(len(compressed),len(b))
    # Explicit local rate in micro-units/GiB, rounded up per batch.
    rate,budget = rows
    charge = (len(b)*rate + 2**30-1)//2**30
    if n == 2:
        return charge
    if n == 5:
        return charge <= budget
    invoice = p/'invoice.csv'
    invoice.write_text(f'bytes,rate_per_GiB,total_micro\n{len(b)},{rate},{charge}\n')
    return invoice.read_text()


def security(n,p,b,rows):
    if n == 9:
        from .hardware import audit
        return audit()
    if n in (1,2,4):
        with closing(sqlite3.connect(p/'access')) as db:
            db.executescript("""CREATE TABLE users(name TEXT PRIMARY KEY, role TEXT);
            INSERT INTO users VALUES ('reader','read'),('owner','write');
            CREATE TABLE content(value BLOB);""")
            db.execute('INSERT INTO content VALUES (?)',(b,))
            def authorize(action,*args):
                if action == sqlite3.SQLITE_DELETE and role == 'read':
                    return sqlite3.SQLITE_DENY
                return sqlite3.SQLITE_OK
            for role, in db.execute('SELECT role FROM users ORDER BY name DESC').fetchall():
                db.set_authorizer(authorize)
                try:
                    db.execute('DELETE FROM content')
                    check(role == 'write')
                except sqlite3.DatabaseError as exc:
                    check(role == 'read' and exc.sqlite_errorcode == sqlite3.SQLITE_AUTH)
                    check(db.execute('SELECT value FROM content').fetchone()[0] == b)
            db.set_authorizer(None)
            db.execute("DELETE FROM users WHERE name='reader'")
            check(db.execute('SELECT * FROM users').fetchall() == [('owner','write')])
            return db.execute('SELECT count(*) FROM content').fetchone()[0]
    if n == 10:
        f = p/'private'
        f.touch(mode=0o600)
        check(cmd(p,'stat','-c','%a','private').strip() == b'600')
        return f.stat().st_mode & 0o777
    if n == 6:
        cmd(p,'openssl','req','-x509','-newkey','ec','-pkeyopt','ec_paramgen_curve:P-256',
            '-nodes','-subj','/CN=localhost','-days','1','-keyout','key','-out','cert',
            '-config','/dev/null')
        cmd(p,'openssl','verify','-CAfile','cert','cert')
        return cmd(p,'openssl','x509','-in','cert','-noout','-subject').decode()
    from cryptography.fernet import Fernet, InvalidToken
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
    if n in (3,5):
        key = Ed25519PrivateKey.generate()
        signature = key.sign(b)
        key.public_key().verify(signature,b)
        from cryptography.exceptions import InvalidSignature
        try:
            Ed25519PrivateKey.generate().public_key().verify(signature,b)
        except InvalidSignature:
            return sha(b)
        raise RuntimeError('authentication failed')
    cipher = Fernet(Fernet.generate_key())
    token = cipher.encrypt(b)
    if n == 8:
        f = p/'vault'
        f.touch(mode=0o600)
        f.write_bytes(token)
        token = f.read_bytes()
    check(token != b and cipher.decrypt(token) == b)
    try:
        Fernet(Fernet.generate_key()).decrypt(token)
    except InvalidToken:
        return sha(cipher.decrypt(token))
    raise RuntimeError('unexpected decryption')


def deployment(n,p,b,rows):
    if n==2:
        return install_dependency(p)
    if n==11:
        return virtual_machine(p,True)
    if n == 1:
        source = Path(__file__)
        shutil.copyfile(source,p/'source.py')
        check(source.read_bytes() == (p/'source.py').read_bytes())
        return sha(source.read_bytes())
    if n == 5:
        return storage(6,p,b,rows)
    if n == 10:
        return cmd(p,sys.executable,'-I','-c','import os;print(os.environ["PAYLOAD_SHA"])',
                   env={'PAYLOAD_SHA':sha(b)}).decode().strip()
    script = 'import hashlib,sys\nprint(hashlib.sha256(sys.stdin.buffer.read()).hexdigest())\n'
    (p/'app.py').write_text(script)
    cmd(p,sys.executable,'-I','-m','py_compile','app.py')
    artifact = next((p/'__pycache__').glob('*.pyc'))
    if n == 4:
        (p/'test.py').write_text('import unittest,hashlib\nclass Test(unittest.TestCase):\n'
            ' def test_hash(self):\n  self.assertEqual(hashlib.sha256(open("input","rb").read()).hexdigest(),'
            +repr(worker(p,b))+')\nunittest.main()\n')
        (p/'input').write_bytes(b)
        cmd(p,sys.executable,'-I','test.py')
    if n in (6,7,8,9):
        repo = p/'releases'
        repo.mkdir()
        shutil.copy(artifact,repo/'v1')
        artifact = p/'current'
        artifact.symlink_to(repo/'v1')
        if n in (8,9):
            (p/'app2.py').write_text(script.replace('print(', 'print("v2",'))
            cmd(p,sys.executable,'-I','-m','py_compile','app2.py')
            shutil.copy(next((p/'__pycache__').glob('app2.*')),repo/'v2')
            for version in (['v2','v1'] if n == 9 else ['v2']):
                (p/'next').symlink_to(repo/version)
                (p/'next').replace(artifact)
                check(cmd(p,sys.executable,'-I',str(artifact),data=b).decode().strip()
                      == ('v2 ' if version == 'v2' else '')+sha(b))
    return cmd(p,sys.executable,'-I',str(artifact),data=b).decode().strip()


def virtual_machine(p,with_disk):
    disk = p/'volume.raw'
    args = ['/opt/tools/bin/qemu-system-x86_64','-machine','pc,accel=tcg',
            '-L','/opt/tools/share/qemu','-bios','/opt/tools/share/seabios/bios.bin',
            '-nodefaults','-display','none','-nic','none','-m','64','-S','-qmp','stdio']
    if with_disk:
        with disk.open('wb') as f:
            f.truncate(16*1024**2)
        args += ['-drive','file=volume.raw,format=raw,if=ide']
    commands = ['qmp_capabilities','cont','query-status','query-block','stop','query-status','quit']
    raw = ''.join(json.dumps({'execute':name,'id':i})+'\n' for i,name in enumerate(commands))
    out = cmd(p,*args,data=raw.encode(),env={'QEMU_MODULE_DIR':'/opt/tools/lib/x86_64-linux-gnu/qemu','LD_LIBRARY_PATH':'/opt/tools/lib/x86_64-linux-gnu'})
    replies = {r['id']:r['return'] for r in map(json.loads,out.splitlines()) if 'id' in r}
    check(replies[2]['running'] and not replies[5]['running'])
    if with_disk:
        check(any(r.get('inserted',{}).get('image',{}).get('virtual-size')==disk.stat().st_size
                  for r in replies[3]))
        disk.unlink()
    return [replies[i]['status'] for i in (2,5)]


def private_network(p,n):
    # CAP_NET_ADMIN exists only inside the new user + network namespace.
    script = """
set -eu
nft add table inet localtest
nft 'add chain inet localtest input { type filter hook input priority 0; policy accept; }'
nft add rule inet localtest input tcp dport 34211 counter drop
nft list table inet localtest
nft delete table inet localtest
""" if n==8 else """
set -eu
umask 077
cd /tmp
for i in 1 2; do
    ip link add wg$i type wireguard
    /wg genkey > key$i
    /wg pubkey < key$i > pub$i
    /wg set wg$i private-key key$i listen-port 4130$i
    ip link set wg$i up
done
/wg set wg1 peer "$(cat pub2)" endpoint 127.0.0.1:41302 allowed-ips 10.66.0.2/32
/wg set wg2 peer "$(cat pub1)" endpoint 127.0.0.1:41301 allowed-ips 10.66.0.1/32
ip addr add 10.66.0.1/32 dev wg1
ip route add 10.66.0.2/32 dev wg1
python3 -c 'import socket,time;s=socket.socket(socket.AF_INET,socket.SOCK_DGRAM);s.sendto(b"probe",("10.66.0.2",31337));time.sleep(.15)'
/wg show wg1 latest-handshakes
/wg show wg2 transfer
"""
    args = ['bwrap','--unshare-all','--die-with-parent','--uid','0','--gid','0',
            '--cap-add','CAP_NET_ADMIN','--ro-bind','/usr','/usr','--symlink','usr/lib','/lib',
            '--symlink','usr/lib64','/lib64','--proc','/proc','--dev','/dev','--tmpfs','/tmp',
            '--ro-bind','/opt/tools/bin/wg','/wg','--chdir','/tmp','/usr/bin/sh','-c',script]
    out = cmd(p,*args).decode()
    if n==8:
        check('34211' in out and 'drop' in out)
        return out
    lines = out.splitlines()
    stats = [int(lines[0].split()[-1]),int(lines[1].split()[1])]
    check(all(stats))
    return stats


def install_dependency(p):
    wheel = next(Path('/opt/tools/share/python-wheels').glob('pip-*.whl'))
    cmd(p,sys.executable,'-m','pip','install','--no-index','--no-deps','--no-compile',
        '--target',str(p/'vendor'),str(wheel),env={'PYTHONPATH':str(wheel),'HOME':str(p)})
    return cmd(p,sys.executable,'-S','-m','pip','--version',
               env={'PYTHONPATH':str(p/'vendor'),'HOME':str(p)}).decode()
