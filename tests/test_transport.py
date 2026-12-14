"""Loopback integration against an HTTP test double, not a language model."""
import json, threading, unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from aicourt.engine import Ollama
class Handler(BaseHTTPRequestHandler):
    def log_message(self,*a):pass
    def do_POST(self):
        self.server.received=json.loads(self.rfile.read(int(self.headers['Content-Length'])))
        if self.server.mode=='redirect':
            self.send_response(302);self.send_header('Location','http://example.com/');self.end_headers();return
        body=json.dumps({'done':self.server.mode=='ok','message':{'content':'{"test":true}'}}).encode()
        self.send_response(200);self.send_header('Content-Type','application/json');self.send_header('Content-Length',str(len(body)));self.end_headers();self.wfile.write(body)
class TransportTests(unittest.TestCase):
    def setUp(self):
        self.s=ThreadingHTTPServer(('127.0.0.1',0),Handler);self.s.mode='ok';self.thread=threading.Thread(target=self.s.serve_forever,daemon=True);self.thread.start();self.p=Ollama('test-model',self.s.server_port,2)
    def tearDown(self):self.s.shutdown();self.s.server_close();self.thread.join()
    def test_request_contract(self):
        m=[{'role':'user','content':'test'}];self.assertEqual(self.p(m),'{"test":true}');self.assertEqual(self.s.received['messages'],m);self.assertEqual(self.s.received['model'],'test-model');self.assertFalse(self.s.received['stream'])
    def test_structured_response_contract(self):
        self.p([])
        schema=self.s.received['format']
        self.assertEqual(set(schema['required']),{'vote','rationale','citations','blockers','unknowns','corrections'})
        self.assertEqual(set(schema['properties']),set(schema['required']))
        self.assertFalse(schema['additionalProperties'])
        self.assertEqual(set(schema['properties']['vote']['enum']),{'approve','revise','reject','insufficient'})
    def test_correction_schema_is_restricted_and_isolated(self):
        self.p.correct([])
        self.assertEqual(set(self.s.received['format']['properties']['vote']['enum']),{'revise','reject','insufficient'})
        self.p([])
        self.assertIn('approve',self.s.received['format']['properties']['vote']['enum'])
    def test_redirect_disabled(self):
        from urllib.error import HTTPError
        self.s.mode='redirect'
        with self.assertRaises(HTTPError):self.p([])
    def test_incomplete(self):
        self.s.mode='incomplete'
        with self.assertRaises(ValueError):self.p([])
