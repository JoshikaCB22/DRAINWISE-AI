import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient
import accounts
from api import app


class Bootstrap(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        for key, value in [('DB', Path(temp.name)/'accounts.sqlite'),('_setup', None)]:
            ctx = patch.object(accounts,key,value)
            ctx.start()
            self.addCleanup(ctx.stop)
        self.client = TestClient(app)
        self.addCleanup(self.client.close)

    def test_first_launch_and_restart(self):
        self.assertFalse(self.client.get('/api/setup').json()['required'])
        code = accounts.enable_setup()
        self.assertTrue(self.client.get('/api/setup').json()['required'])
        item = dict(code=code,password='temporary-test-only')
        self.assertEqual(self.client.post('/api/setup',json=item|{'code':'wrong'}).status_code,403)
        self.assertEqual(self.client.post('/api/setup',json=item).status_code,200)
        self.assertEqual(self.client.post('/api/setup',json=item).status_code,403)
        self.assertIsNone(accounts.enable_setup())
        login = dict(name='admin',password=item['password'])
        self.assertEqual(self.client.post('/api/login',json=login).status_code,200)

    def test_expired_code(self):
        code = accounts.enable_setup()
        with patch.object(accounts,'_setup',(accounts.token_hash(code),0)):
            result = self.client.post('/api/setup',json=dict(code=code,password='temporary-test-only'))
            self.assertEqual(result.status_code,403)
