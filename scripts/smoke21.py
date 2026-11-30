#!/usr/bin/env python3
"""App smoke tests, on an isolated network with a synthetic loopback bus only."""
import base64, json, os, pathlib, shutil, socket, ssl, subprocess, threading, time, urllib.error, urllib.request, struct

DATA=pathlib.Path('/data')
APP=pathlib.Path('/app')
PORT=37015
KEY='local-synthetic-qa-key-2026'
KEY_WRONG='x'*len(KEY)
ADDR=0x23

def frame(payload=b'', rtr=False, address=ADDR):
    b=bytes([0x0f,0xfb,address,len(payload)|(0x40 if rtr else 0)])+payload
    return b+bytes([(-sum(b))&255,4])

IDENTITY=frame(bytes.fromhex('ff 26 80 69 01 25 42 20'))
STATUS=frame(bytes.fromhex('fb 00 00 00 00 00 00 d5'))
REQUEST=frame(bytes.fromhex('fa ff'))
def exact(s,n):
    out=b''
    while len(out)<n:
        b=s.recv(n-len(out))
        if not b: raise EOFError('closed')
        out+=b
    return out

class SyntheticBus:
    def __init__(self):
        self.socket=socket.socket()
        self.socket.setsockopt(socket.SOL_SOCKET,socket.SO_REUSEADDR,1)
        self.socket.bind(('127.0.0.1',PORT)); self.socket.listen(4)
        self.socket.settimeout(.2)
        self.clients=[];self.seen=[];self.closed=False
        threading.Thread(target=self.accept,daemon=True).start()
    def accept(self):
        while not self.closed:
            try: c,_=self.socket.accept()
            except socket.timeout: continue
            except OSError: break
            self.clients.append(c)
            threading.Thread(target=self.handle,args=(c,),daemon=True).start()
    def handle(self,c):
        try:
            while not self.closed:
                h=exact(c,4);f=h+exact(c,(h[3]&15)+2)
                if f[0]!=15 or f[-1]!=4 or sum(f[:-1])%256: raise AssertionError('bad upstream frame')
                self.seen.append(f)
                if h[2]==ADDR and h[3]&64:
                    c.sendall(IDENTITY)
                if f==REQUEST:
                    c.sendall(STATUS)
        except (OSError, EOFError): pass
        finally: c.close()
    def close(self):
        self.closed=True;self.socket.close()
        for c in self.clients:
            try:c.shutdown(socket.SHUT_RDWR);c.close()
            except OSError:pass

def req(path,body=None,port=4201,headers=None,method=None,raw_body=None):
    r=urllib.request.Request('http://127.0.0.1:'+str(port)+path,
       data=raw_body if raw_body is not None else (None if body is None else json.dumps(body).encode()),
       headers={'Content-Type':'application/json', **(headers or {})},method=method)
    try:
        with urllib.request.urlopen(r,timeout=2) as x:return x.status,x.read()
    except urllib.error.HTTPError as e:return e.code,e.read()

def eventually(fn,seconds=12):
    until=time.monotonic()+seconds
    last=None
    while time.monotonic()<until:
        try:
            result=fn()
            if result:return result
        except (OSError,urllib.error.URLError,ValueError) as e:last=e
        time.sleep(.15)
    raise AssertionError('condition did not pass: '+str(last))

def gateways():
    status,raw=req('/velbus/api/v2/gateways')
    return json.loads(raw) if status==200 else []

def assert_closed(s):
    s.settimeout(3)
    try: r=s.recv(1); assert r==b'',r
    except (ssl.SSLError,ConnectionResetError,BrokenPipeError,EOFError):pass

def ws_handshake(port=4201, bearer=None, expected=101):
    s=socket.create_connection(('127.0.0.1',port),timeout=3)
    try:
        key=base64.b64encode(os.urandom(16)).decode()
        s.sendall(('GET /velbus/api/v2/ws HTTP/1.1\r\nHost: localhost\r\nConnection: Upgrade\r\nUpgrade: websocket\r\nSec-WebSocket-Version: 13\r\nSec-WebSocket-Key: '+key+'\r\n'+(('Authorization: Bearer '+bearer+'\r\n') if bearer else '')+'\r\n').encode())
        buf=b''
        while b'\r\n\r\n' not in buf:
            data=s.recv(2048)
            assert data, 'WebSocket connection closed before upgrade'
            buf+=data
        assert (' '+str(expected)+' ').encode() in buf.split(b'\r\n')[0],buf[:150]
    finally:s.close()

def tls_client(key=KEY):
    cert=DATA/'.manager-runtime/raw-cert.pem'
    ctx=ssl.create_default_context(cafile=str(cert));ctx.check_hostname=False
    s=ctx.wrap_socket(socket.create_connection(('127.0.0.1',27015),timeout=3),server_hostname='Velbus Manager')
    s.settimeout(3)
    s.sendall(key.encode())
    return s

def stop(p):
    p.terminate()
    try:
        p.wait(10)
        assert p.returncode==0, ('graceful stop',p.returncode)
    except subprocess.TimeoutExpired:p.kill();p.wait(3)

def start(mode,raw,clock=False):
    opts={'bus_mode':mode,'gateway_host':'127.0.0.1','gateway_port':PORT,'gateway_tls':False,
        'gateway_key':'','serial_devices':[],'replace_transport':False,'raw_mode':raw,
        'raw_key':KEY if raw!='off' else '', 'log_level':'Warning', 'clock_sync':clock}
    # Synthetic test only: the app gets the same options structure Supervisor writes.
    (DATA/'options.json').write_text(json.dumps(opts))
    log=open('/tmp/manager-app-'+mode+'-'+raw+'.log','wb')
    p=subprocess.Popen([str(APP/'ha-app/launch.sh')],stdout=log,stderr=subprocess.STDOUT,start_new_session=True,env={**os.environ,'TZ':'Europe/Brussels'})
    try:
        eventually(lambda:req('/velbus/api/v2/gateways')[0]==200)
        eventually(lambda:req('/velbus/api/v2/gateways',port=8098)[0]==401)
        if (APP/'wwwroot/manager-config/index.html').is_file():
            assert req('/manager-config/index.html')[0]==200
            assert req('/manager-config/app.js')[0]==200
            assert req('/manager-config/app.css')[0]==200
            assert req('/velbus-ui/index.html')[0]==404
            eventually(lambda:req('/manager-config/index.html',port=8099)[0]==403)
        elif (APP/'wwwroot/velbus-ui/index.html').is_file():
            assert req('/velbus-ui/index.html')[0]==200
            eventually(lambda:req('/',port=8099)[0]==403)
        else:
            assert not (APP/'wwwroot').exists()
            assert req('/velbus-ui/index.html')[0]==404
            try:
                s=socket.create_connection(('127.0.0.1',8099),timeout=1)
            except ConnectionRefusedError:pass
            else:s.close();raise AssertionError('headless app must not listen on Ingress port')
            assert req('/',port=8098)[0]==404
        if mode=='tcp':
            eventually(lambda:next((g for g in gateways() if g.get('state')=='Connected'),None))
        return p,log
    except Exception:
        stop(p);log.close()
        print(pathlib.Path(log.name).read_text(errors='replace')[-6000:])
        raise

def check_single_file():
    f=APP/'Velbus.Signum.Release'
    assert f.read_bytes()[:4]==b'\x7fELF'
    assert not list(APP.glob('Velbus.*.dll')),'Separate Manager DLLs unexpectedly shipped'

bus=SyntheticBus()
try:
    check_single_file()
    # Simulate root-owned existing HA volume, preserving the persisted identity.
    DATA.mkdir(exist_ok=True)
    (DATA/'velbus').mkdir(exist_ok=True)
    (DATA/'velbus/.upgrade-test').write_text('preserve')
    p,log=start('usb' if os.environ.get('VELBUS_APP_PROFILE')=='simple' else 'ui','off')
    try:
        assert gateways()==[]
        s,b=req('/velbus/api/v2/module-profiles/VMB4RYLD-20/0x2542/manager21')
        assert s==200 and json.loads(b)['operations']
        ws_handshake()
        api_token=(DATA/'manager-discovery-token').read_text().strip()
        manager_id=(DATA/'manager-discovery-id').read_text().strip()
        assert len(api_token)==64 and len(manager_id)==36
        assert req('/velbus/api/v2/gateways',port=8098,headers={'Authorization':'Bearer '+api_token})[0]==200
        assert req('/velbus/api/v2/gateways',port=8098,headers={'Authorization':'Bearer wrong'})[0]==401
        assert req('/velbus-ui/index.html',port=8098,headers={'Authorization':'Bearer '+api_token})[0]==404
        if (APP/'wwwroot/manager-config/index.html').is_file():
            assert req('/manager-config/api-token',port=8098,headers={'Authorization':'Bearer '+api_token,'X-Velbus-Configuration':'1'})[0]==404
            assert req('/manager-config/api-token',port=8099,headers={'X-Velbus-Configuration':'1'})[0] in (403,404)

        ws_handshake(8098,api_token,101)
        ws_handshake(8098,None,401)
        assert (DATA/'velbus/.upgrade-test').read_text()=='preserve'
        print('PASS existing internal bearer API, WebSocket authorization and HA data')
        try:
            s=socket.create_connection(('127.0.0.1',27015),timeout=1)
        except ConnectionRefusedError:pass
        else:s.close();raise AssertionError('raw port must default off')
        print('PASS default raw off; API, embedded profiles, expected UI profile and WS authentication')
    finally:stop(p);log.close()
    if os.environ.get('VELBUS_APP_PROFILE')=='portable':
        import datetime
        from zoneinfo import ZoneInfo
        auth={'Authorization':'Bearer '+api_token}
        def secure(path,body=None,method=None,raw_body=None,extra=None):
            return req('/velbus/api/v2/'+path,body,8098,{**auth,**(extra or {})},method,raw_body)
        def decoded(body):
            x=json.loads(body)
            return json.loads(x) if isinstance(x,str) else x
        def clock_packets():
            return [f[4:-2] for f in bus.seen if f[2]==0 and len(f)>6 and f[4] in (0xD8,0xB7,0xAF)]
        p,log=start('ui','off')
        try:
            status,body=secure('gateways/serial-devices')
            assert status==200 and isinstance(decoded(body),list)
            assert all(not x.startswith('/dev/ttyS') for x in decoded(body))
            assert secure('manager/clock')[0]==200
            assert decoded(secure('manager/clock')[1])['gateways']==[]
            assert secure('gateways',{'name':'Invalid','connectionType':'usb','serialDevice':'/dev/mem'})[0]==400
            assert secure('gateways',{'name':'Invalid','connectionType':'tcp','address':'127.0.0.1','port':PORT,'hasSSL':False,'authenticationKey':'fixture'})[0]==400
            conf={'name':'Isolated test bus','connectionType':'tcp','address':'127.0.0.1','port':PORT,'hasSSL':False}
            status,body=secure('gateways',conf)
            assert status==201,(status,body[:300])
            gid=decoded(body)['id']
            eventually(lambda:any(g['id']==gid and g.get('state')=='Connected' for g in gateways()))
            assert secure('gateways/'+gid+'/test',conf)[0] in (200,204)
            metadata=decoded(secure('things/'+gid)[1])
            assert '"Scan"' in json.dumps(metadata['actions'])
            assert decoded(secure('manager/clock')[1])['gateways'][0]['enabled'] is False
            time.sleep(6)
            assert not clock_packets()
            # A real multipart upload to the existing VLP endpoint, with synthetic data.
            boundary='velbus-portable-test-boundary'
            xml=b'<?xml version="1.0"?><VelbusLink><Settings><Name>Isolated fixture</Name></Settings><Modules/></VelbusLink>'
            data=('--'+boundary+'\r\nContent-Disposition: form-data; name="file"; filename="fixture.vlp"\r\nContent-Type: application/xml\r\n\r\n').encode()+xml+('\r\n--'+boundary+'--\r\n').encode()
            status,body=secure('vlp/upload?gatewayId='+gid,method='POST',raw_body=data,extra={'Content-Type':'multipart/form-data; boundary='+boundary})
            assert status==201,(status,body[:300])
            eventually(lambda:secure('vlp/download')[0]==200)
            print('PASS portable serial list, TCP configuration, authenticated VLP upload/download and scan metadata')
            status,body=secure('manager/clock/'+gid,{'enabled':True},method='PUT')
            assert status==200,(status,body[:300])
            eventually(lambda:len(clock_packets())>=3,seconds=18)
            packets=clock_packets()
            zone=ZoneInfo('Europe/Brussels')
            now=datetime.datetime.now(zone)
            valid=[now,now-datetime.timedelta(minutes=1)]
            expected=[(bytes([0xD8,t.weekday(),t.hour,t.minute]),bytes([0xB7,t.day,t.month,t.year>>8,t.year&255]),bytes([0xAF,int(bool(t.dst()))])) for t in valid]
            assert tuple(packets[:3]) in expected,(packets[:3],expected)
            assert decoded(secure('manager/clock')[1])['gateways'][0]['lastSyncUtc']
            print('PASS clock opt-in and actual timezone-correct clock frames')
        finally:stop(p);log.close()
        p,log=start('ui','off')
        try:
            eventually(lambda:any(g['id']==gid and g.get('state')=='Connected' for g in gateways()))
            assert decoded(secure('manager/clock')[1])['gateways'][0]['enabled'] is True
            assert (DATA/'manager-discovery-id').read_text().strip()==manager_id
            assert (DATA/'manager-discovery-token').read_text().strip()==api_token
            assert secure('manager/clock/'+gid,{'enabled':False},method='PUT')[0]==200
            before=len(bus.seen)
            status,body=secure('things/'+gid+'/actions/Scan',{'Scan':{'input':{}}})
            assert status==201,(status,body[:300])
            eventually(lambda:len(bus.seen)>before,seconds=15)
            print('PASS clock settings and identity persist, scan command reaches synthetic bus')
        finally:stop(p);log.close()
        print('APP_SMOKE_PASS')
        raise SystemExit(0)
    if os.environ.get('VELBUS_APP_PROFILE')=='simple':
        import datetime
        from zoneinfo import ZoneInfo
        def clock_packets():
            return [f[4:-2] for f in bus.seen if f[2]==0 and len(f)>6 and f[4] in (0xD8,0xB7,0xAF)]
        p,log=start('tcp','off')
        try:
            gw=gateways()[0];gid=gw['id']
            # /actions lists in-flight commands; the thing resource advertises capabilities.
            status,body=req('/velbus/api/v2/things/'+gid,port=8098,
                            headers={'Authorization':'Bearer '+api_token})
            assert status==200, status
            metadata=json.loads(body)
            if isinstance(metadata,str): metadata=json.loads(metadata)
            capabilities=json.dumps(metadata.get('actions',{}))
            assert '"Scan"' in capabilities and '"Quickscan"' in capabilities, capabilities[:300]
            time.sleep(6)
            assert not clock_packets(), 'Clock messages with synchronization disabled'
            try:
                raw_socket=socket.create_connection(('127.0.0.1',27015),timeout=1)
            except ConnectionRefusedError:pass
            else:raw_socket.close();raise AssertionError('raw bus must not listen')
            print('PASS scan actions available, clock opt-in and raw listener disabled')
        finally:stop(p);log.close()
        p,log=start('tcp','off',True)
        try:
            assert gateways()[0]['id']==gid
            assert (DATA/'manager-discovery-id').read_text().strip()==manager_id
            assert (DATA/'manager-discovery-token').read_text().strip()==api_token
            eventually(lambda:len(clock_packets())>=3,seconds=18)
            packets=clock_packets()
            assert len(packets)==3, packets
            assert [x[0] for x in packets]==[0xD8,0xB7,0xAF], packets
            zone=ZoneInfo('Europe/Brussels')
            now=datetime.datetime.now(zone)
            valid=[now,now-datetime.timedelta(minutes=1)]
            expected=[(bytes([0xD8,t.weekday(),t.hour,t.minute]),bytes([0xB7,t.day,t.month,t.year>>8,t.year&255]),bytes([0xAF,int(bool(t.dst()))])) for t in valid]
            assert tuple(packets) in expected, (packets,expected)
            assert req('/velbus/api/v2/gateways',port=8098,headers={'Authorization':'Bearer '+api_token})[0]==200
            ws_handshake(8098,api_token,101)
            print('PASS timezone-correct time/date/DST broadcasts over synthetic TCP, stable identities and authenticated API')
            # Start a real scan via the authenticated API on the isolated fixture.
            before=len(bus.seen)
            status,body=req('/velbus/api/v2/things/'+gid+'/actions/Scan',{'Scan':{'input':{}}},
                            port=8098,headers={'Authorization':'Bearer '+api_token})
            assert status==201, (status,body[:300])
            eventually(lambda:len(bus.seen)>before,seconds=15)
            print('PASS Scan API accepted and emitted packets to the isolated bus')
        finally:stop(p);log.close()
        print('APP_SMOKE_PASS')
        raise SystemExit(0)
    p,log=start('tcp','read_only')
    try:
        gw=gateways()[0];gid=gw['id']
        assert (DATA/'manager-discovery-id').read_text().strip()==manager_id
        assert (DATA/'manager-discovery-token').read_text().strip()==api_token
        assert req('/velbus/api/v2/gateways',port=8098,headers={'Authorization':'Bearer '+api_token})[0]==200
        print('PASS discovery ID and internal API token preserved after restart')
        # First confirm wrong key and plaintext never reach the mock upstream.
        before=len(bus.seen)
        with tls_client(KEY_WRONG) as wrong:
            assert_closed(wrong)
        assert len(bus.seen)==before
        with socket.create_connection(('127.0.0.1',27015),timeout=2) as plain:
            plain.sendall(REQUEST);plain.shutdown(socket.SHUT_WR)
            try:
                reply=plain.recv(1024)
                assert reply!=STATUS, 'Plaintext obtained a raw bus response'
            except (ConnectionResetError,BrokenPipeError):pass
        assert len(bus.seen)==before
        # Both independent, authenticated clients observe the synthetic status.
        with tls_client() as one,tls_client() as two:
            time.sleep(.2)
            before=len(bus.seen);one.sendall(REQUEST[:3]);one.sendall(REQUEST[3:])
            assert exact(one,len(STATUS))==STATUS
            assert exact(two,len(STATUS))==STATUS
            assert bus.seen[before:]==[REQUEST]
            # Invalid CRC: no packet accepted by the upstream.
            bad=bytearray(REQUEST);bad[-2]^=1
            one.sendall(bad);assert_closed(one)
            assert len(bus.seen)==before+1
        print('PASS TLS key, plaintext rejection, fragmented frame, two clients, CRC guard, raw response')
    finally:stop(p);log.close()
    p,log=start('tcp','maintenance')
    try:
        assert gateways()[0]['id']==gid
        assert req('/velbus/api/v2/things/'+gid+'/actions/RequestModuleStatus',{'RequestModuleStatus':{'input':{}}})[0]==409
        with tls_client() as one:
            time.sleep(.2)
            one.sendall(REQUEST)
            assert exact(one,len(STATUS))==STATUS
            try:
                second=tls_client()
            except (OSError,ssl.SSLError):pass
            else:
                second.close()
                raise AssertionError('second maintenance client not rejected')
        print('PASS persistent gateway identity, maintenance single client and REST write guard')
    finally:stop(p);log.close()
    print('APP_SMOKE_PASS')
finally:bus.close()
