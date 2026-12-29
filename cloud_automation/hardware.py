"""Bounded AMD VRAM allocation, local Functions Framework and package audit."""
import ctypes as ct
import os


def gpu():
    class Request(ct.Structure):
        _fields_ = [('size',ct.c_uint64), ('alignment',ct.c_uint64),
                    ('heap',ct.c_uint32), ('flags',ct.c_uint64)]

    def checked(code):
        if code:
            raise OSError(-code,os.strerror(-code))

    drm = ct.CDLL('libdrm_amdgpu.so.1')
    device, buffer = ct.c_void_p(),ct.c_void_p()
    major,minor,handle = ct.c_uint(),ct.c_uint(),ct.c_uint()
    size = 1048576
    with open('/dev/dri/renderD128','r+b',buffering=0) as node:
        checked(drm.amdgpu_device_initialize(node.fileno(),ct.byref(major),ct.byref(minor),ct.byref(device)))
        try:
            req = Request(size,4096,4,0)
            checked(drm.amdgpu_bo_alloc(device,ct.byref(req),ct.byref(buffer)))
            try:
                checked(drm.amdgpu_bo_export(buffer,2,ct.byref(handle)))
                try:
                    actual = os.lseek(handle.value,0,os.SEEK_END)
                    if actual != size:
                        raise RuntimeError('unexpected GPU buffer length')
                    return actual
                finally:
                    os.close(handle.value)
            finally:
                checked(drm.amdgpu_bo_free(buffer))
        finally:
            checked(drm.amdgpu_device_deinitialize(device))


def invoke(payload):
    import subprocess
    import sys
    from pathlib import Path
    entry = Path(__file__).with_name('function_entry.py')
    code = """
import functions_framework, sys, threading, http.client
from werkzeug.serving import make_server
app = functions_framework.create_app('total_power', source=sys.argv[1], signature_type='http')
with make_server('127.0.0.1',0,app) as server:
    server.timeout = 5
    thread = threading.Thread(target=server.handle_request)
    thread.start()
    conn = http.client.HTTPConnection('127.0.0.1',server.server_port,timeout=5)
    conn.request('POST','/',sys.stdin.buffer.read(),{'Content-Type':'application/json'})
    result = conn.getresponse()
    if result.status != 200:
        raise RuntimeError(result.status)
    sys.stdout.buffer.write(result.read())
    conn.close()
    thread.join()
"""
    import json
    response = subprocess.run([sys.executable,'-B','-S','-c',code,str(entry)],
        input=payload,env={'PYTHONPATH':'/opt/tools/faas','HOME':'/tmp'},
        capture_output=True,timeout=15,check=True)
    return json.loads(response.stdout)


def audit():
    import json
    import re
    from pathlib import Path
    from importlib.metadata import distributions
    feed = json.loads(Path('/opt/tools/advisories.json').read_bytes())
    index = {(name,version):ids for name,version,url,ids in feed['rows']}
    items = {}
    for dist in distributions(path=['/opt/tools/faas']):
        key = re.sub('[-_.]+','-',dist.metadata['Name']).lower()
        items[key] = (dist.version,index[key,dist.version])
    if not items or len(items)!=len(index):
        raise RuntimeError('incomplete advisory coverage')
    return {'snapshot':feed['date'],'packages':items}
