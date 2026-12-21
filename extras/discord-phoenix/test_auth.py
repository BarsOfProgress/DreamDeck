"""Offline tests. Never contact Discord or the desktop keyring."""
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import Mock, patch, call

sys.path.insert(0, str(Path(__file__).parent / 'io.mef.phoenix.sdPlugin'))
import phoenix_auth as auth
import deck


class Authorization(unittest.TestCase):
    @patch.object(auth, 'save')
    @patch.object(auth, 'exchange', return_value={'access_token': 'test'})
    def test_authorise(self, exchange, save):
        rpc = Mock()
        rpc.call.return_value = {'code': 'approved'}
        auth.authorise(rpc, '123', 'secret')
        self.assertEqual(rpc.mock_calls, [
            call.connect('123'),
            call.call('AUTHORIZE', {'client_id':'123', 'scopes':auth.SCOPES}),
            call.call('AUTHENTICATE', {'access_token':'test'})])
        exchange.assert_called_once_with('123', 'secret', grant_type='authorization_code', code='approved')
        save.assert_called_once_with(exchange.return_value)

    @patch.object(auth, 'save')
    @patch.object(auth, 'exchange', return_value={'access_token':'invalid'})
    def test_rejection_does_not_replace_credentials(self, exchange, save):
        rpc = Mock()
        rpc.call.side_effect = [{'code':'approved'}, deck.Rejected()]
        with self.assertRaises(deck.Rejected):
            auth.authorise(rpc, '123', 'secret')
        save.assert_not_called()

    @patch.object(auth, 'keyring')
    @patch.object(auth, 'exchange', return_value={'access_token':'renewed'})
    def test_expiry(self, exchange, keyring):
        keyring.return_value = json.dumps(dict(client_id='123', secret='secret', expires=1, refresh_token='renew'))
        self.assertEqual(auth.load(), exchange.return_value)
        exchange.assert_called_once_with('123', 'secret', grant_type='refresh_token', refresh_token='renew')
        self.assertEqual(json.loads(keyring.call_args.args[1]), exchange.return_value)

    @patch.object(auth.urllib.request, 'build_opener')
    def test_token_request(self, opener):
        import io
        transport = opener.return_value.open
        transport.return_value = io.BytesIO(b'{"access_token":"test"}')
        auth.exchange('123', 'secret', grant_type='authorization_code', code='approved')
        request = transport.call_args.args[0]
        self.assertTrue(request.get_header('User-agent').startswith('DreamDeck ('))
        self.assertEqual(request.full_url, 'https://discord.com/api/v10/oauth2/token')
        self.assertEqual(request.get_method(), 'POST')
        transport.side_effect = auth.urllib.error.HTTPError(request.full_url, 403, '', {}, io.BytesIO())
        with self.assertRaisesRegex(auth.AuthError, 'HTTP 403'):
            auth.exchange('123', 'secret', grant_type='refresh_token', refresh_token='test')

    @patch.object(deck, 'send')
    def test_status_reply(self, send):
        deck.message(None, json.dumps(dict(event='sendToPlugin',context='key',payload={'account':'status'})))
        self.assertEqual(send.call_args.args, ('sendToPropertyInspector','key'))
        self.assertEqual(set(send.call_args.kwargs), {'pending','accountStatus','connected'})


if __name__ == '__main__':
    unittest.main()
