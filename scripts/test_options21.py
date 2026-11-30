import importlib.util
import pathlib
import unittest
APP=pathlib.Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('prepare_config',APP/'runtime/prepare_config.py')
module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
class Options(unittest.TestCase):
    def good(self, opts):
        return module.build_config(opts)['HaApp']
    def invalid(self, opts):
        with self.assertRaises(ValueError):self.good(opts)
    def test_ui_default(self):
        c=self.good({});self.assertEqual(c['BusMode'],'ui');self.assertEqual(c['Raw']['Mode'],'off')
    def test_existing_and_legacy_alias(self):
        self.assertEqual(self.good({"bus_mode":"existing"}),self.good({"bus_mode":"ui"}))
    def test_existing_raw_rejected(self):self.invalid({"bus_mode":"existing","raw_mode":"read_only","raw_key":"synthetic-fixture-key"})
    def test_usb(self):
        self.assertEqual(self.good({'bus_mode':'usb','serial_device':'/dev/serial/by-id/usb-fixture'})['SerialDevice'],'/dev/serial/by-id/usb-fixture')
    def test_usb_missing(self):self.invalid({'bus_mode':'usb'})
    def test_usb_disallowed(self):self.invalid({'bus_mode':'usb','serial_device':'/dev/mem'})
    def test_tcp(self):self.assertTrue(self.good({'bus_mode':'tcp','gateway_host':'192.0.2.10'})['GatewayTls'])
    def test_tcp_invalid(self):self.invalid({'bus_mode':'tcp','gateway_host':'invalid'})
    def test_port(self):self.invalid({'bus_mode':'tcp','gateway_host':'192.0.2.10','gateway_port':0})
    def test_cleartext_key(self):self.invalid({'bus_mode':'tcp','gateway_host':'192.0.2.10','gateway_tls':False,'gateway_key':'fixture'})
    def test_raw_no_key(self):self.invalid({'bus_mode':'usb','serial_device':'/dev/ttyACM0','raw_mode':'read_only'})
    def test_raw_valid(self):self.assertEqual(self.good({'bus_mode':'usb','serial_device':'/dev/ttyACM0','raw_mode':'read_only','raw_key':'synthetic-fixture-key'})['Raw']['Mode'],'read_only')
    def test_raw_ui(self):self.invalid({'raw_mode':'maintenance','raw_key':'synthetic-fixture-key'})
    def test_raw_loopback(self):self.invalid({'bus_mode':'tcp','gateway_host':'127.0.0.1','raw_mode':'read_only','raw_key':'synthetic-fixture-key'})
    def test_private_defaults(self):
        c=module.build_config({})
        self.assertFalse(c['Manager']['Testing']['Passwordless'])
        self.assertFalse(c['Manager']['Source20']['EnableHardwareMemoryTests'])
if __name__=='__main__':unittest.main(verbosity=2)
