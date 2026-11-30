"""Validate the unreleased 2.1 app template without promoting the catalog."""
from pathlib import Path
import yaml
r=Path(__file__).resolve().parents[1]
c=yaml.safe_load((r/'.github/app-config.21.template.yaml').read_text())
assert c['slug']=='velbus_manager_2_beta' and c['image']=='ghcr.io/dj-jam/velbus-manager2-ha'
assert c['arch']==['amd64','aarch64'] and c['version']=='__VERSION__'
assert c['ingress'] and c['panel_admin'] and c['discovery']==['velbus']
assert c['ports']=={'27015/tcp':None} and c['options']['raw_mode']=='off'
assert c['options']['bus_mode']=='ui' and c['schema']['bus_mode']=='list(ui|usb|tcp)'
for k in ['host_network','full_access','usb','uart','hassio_api','homeassistant_api','auth_api','docker_api']:
    assert c[k] is False
s=(r/'runtime/launch21.sh').read_text()
assert 'exec gosu app "$0" "$@"' in s
assert '127.0.0.1:4201' in s and '/app/Velbus.Signum.Release &' in s
assert 'setup_discovery_identity' in s and 'register_supervisor_discovery' in s
assert 'check_discovery_api_ready' in s and 'trap shutdown_gracefully INT TERM' in s
assert 'python3 /app/ha-app/prepare_config.py' in s
n=(r/'runtime/nginx.conf').read_text()
assert 'allow 172.30.32.2;' in n and 'deny all;' in n
assert 'listen 8098;' in n and '__VELBUS_API_BEARER__' in n
assert 'EXPOSE 8098 8099 27015' in (r/'release/Dockerfile.21').read_text()
h=yaml.safe_load((r/'.github/app-config.21-headless.template.yaml').read_text())
assert h['ingress'] is False and h['discovery']==['velbus']
assert not any(k.startswith(('ingress_', 'panel_')) for k in h)
assert h['slug']==c['slug'] and h['ports']==c['ports']
assert h['options']['bus_mode']=='existing' and h['schema']['bus_mode']=='list(existing|usb|tcp|ui)'
assert all(h[k] is False for k in ['host_network','full_access','usb','uart','hassio_api','homeassistant_api','auth_api','docker_api'])
headless=(r/'runtime/nginx-headless.conf').read_text()
assert 'listen 8099;' not in headless and 'listen 8098;' in headless
assert '__VELBUS_API_BEARER__' in headless and 'location / { return 404; }' in headless
launcher=(r/'runtime/launch21-headless.sh').read_text()
assert '127.0.0.1:4201/velbus/api/v2/gateways' in launcher
assert 'velbus-ui/index.html' not in launcher
assert 'setup_discovery_identity' in launcher and 'register_supervisor_discovery' in launcher
assert 'check_discovery_api_ready' in launcher and 'trap shutdown_gracefully INT TERM' in launcher
docker=(r/'release/Dockerfile.21-headless').read_text()
assert 'EXPOSE 8098 27015' in docker and 'test ! -e /app/wwwroot' in docker
print('PASS Manager 2.1 UI and headless template/security contracts')

simple=yaml.safe_load((r/'.github/app-config.21-simple.template.yaml').read_text())
assert simple['ingress'] is False and simple['ports']=={}
assert simple['discovery']==['velbus'] and simple['slug']==h['slug']
assert simple['options']['clock_sync'] is False
assert simple['schema']['bus_mode']=='list(usb|tcp)'
assert simple['schema']['serial_device']=='device(subsystem=tty)?'
assert set(simple['schema'])=={'bus_mode','serial_device','gateway_host','gateway_port','gateway_tls','gateway_key','clock_sync'}
assert all(simple[k] is False for k in ['host_network','full_access','usb','uart','hassio_api','homeassistant_api','auth_api','docker_api'])
assert 'EXPOSE 8098\n' in (r/'release/Dockerfile.21-simple').read_text()
print('PASS simplified HA configuration profile')

p=yaml.safe_load((r/'.github/app-config.21-portable.template.yaml').read_text())
assert p['options']=={} and p['schema']=={} and p['ports']=={}
assert p['ingress'] and p['panel_admin'] and p['ingress_entry']=='manager-config/index.html'
assert p['uart'] and p['udev'] and not p['usb']
assert p['discovery']==['velbus'] and p['slug']==h['slug']
assert all(p[k] is False for k in ['host_network','full_access','hassio_api','homeassistant_api','auth_api','docker_api'])
n=(r/'runtime/nginx-portable.conf').read_text()
assert 'allow 172.30.32.2;' in n and 'deny all;' in n and 'listen 8098;' in n and 'listen 8099;' in n
assert '$manager_ui_write_denied' in n and '__VELBUS_API_BEARER__' in n
assert 'Cache-Control "no-store"' in n
assert 'unset MANAGER_SERIAL_OPTIONS_FILE' in (r/'runtime/launch21-portable.sh').read_text()
print('PASS portable Ingress configuration, empty options and restricted serial access')

testport=yaml.safe_load((r/'.github/app-config.21-testport.template.yaml').read_text())
assert testport['ports']=={'8098/tcp':None} and testport['options']=={} and testport['schema']=={}
assert testport['panel_admin'] and testport['ingress']
assert all(testport[k] is False for k in ['host_network','full_access','hassio_api','homeassistant_api','auth_api','docker_api'])
n=(r/'runtime/nginx-testport.conf').read_text()
assert n.count('location = /manager-config/api-token')==1
assert n.index('location = /manager-config/api-token')<n.index('listen 8098;')
assert 'allow 172.30.32.2;' in n and 'deny all;' in n
assert 'alias /data/manager-discovery-token;' in n and 'Cache-Control "no-store"' in n
assert 'if ($http_x_velbus_configuration != "1") { return 403; }' in n
assert '__VELBUS_API_BEARER__' in n
print('PASS optional test API mapping and Ingress-only credential display')
