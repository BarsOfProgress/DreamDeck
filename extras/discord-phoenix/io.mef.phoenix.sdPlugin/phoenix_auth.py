"""Discord RPC authorisation. Credentials never enter the inspector WebSocket."""
import json
import subprocess
import time
import urllib.error
import urllib.parse
import urllib.request

SCOPES = ['rpc', 'identify', 'rpc.voice.read', 'rpc.voice.write',
          'rpc.video.read', 'rpc.video.write', 'rpc.screenshare.read',
          'rpc.screenshare.write']
ATTRS = ['application', 'io.mef.phoenix.sdPlugin', 'service', 'discord-oauth']


class AuthError(Exception):
    pass


def keyring(command, data=None):
    try:
        proc = subprocess.run(['/usr/bin/secret-tool', *command, *ATTRS],
                              input=data, capture_output=True, timeout=60)
    except (OSError, subprocess.TimeoutExpired):
        raise AuthError('Install secret-tool and unlock your desktop keyring.') from None
    if proc.returncode:
        if command == ['lookup'] and not proc.stderr:
            raise AuthError('Authorise Discord Phoenix to enable these keys.')
        raise AuthError('Check that your desktop keyring is unlocked.')
    return proc.stdout


def save(credentials):
    keyring(['store', '--label=DreamDeck · Discord Phoenix'], json.dumps(credentials).encode())


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def exchange(client_id, secret, **grant):
    fields = dict(client_id=client_id, client_secret=secret, **grant)
    body = urllib.parse.urlencode(fields).encode()
    request = urllib.request.Request(
        'https://discord.com/api/v10/oauth2/token', data=body,
        headers={'User-Agent': 'DreamDeck (https://github.com/BarsOfProgress/DreamDeck, 0.2.1)',
                 'Content-Type': 'application/x-www-form-urlencoded'})
    try:
        with urllib.request.build_opener(NoRedirect).open(request, timeout=20) as response:
            tokens = json.load(response)
    except urllib.error.HTTPError as e:
        if e.code == 403:
            raise AuthError('Discord blocked the token request (HTTP 403). Check your network and plugin version.') from None
        if e.code == 429 or e.code >= 500:
            raise AuthError('Discord is busy. Try again later.') from None
        try:
            error = json.loads(e.read(8192)).get('error')
        except (ValueError, AttributeError, OSError):
            error = None
        if error == 'invalid_client':
            raise AuthError('Discord rejected the application ID or client secret.') from None
        if error == 'invalid_grant':
            raise AuthError('The Discord grant is invalid or expired. Authorise again.') from None
        raise AuthError(f'Discord could not exchange the token (HTTP {e.code}). Authorise again.') from None
    except (OSError, ValueError):
        raise AuthError('Could not reach Discord. Check your connection.') from None
    return dict(client_id=client_id, secret=secret, access_token=tokens['access_token'],
                refresh_token=tokens.get('refresh_token', grant.get('refresh_token')),
                expires=time.time() + int(tokens.get('expires_in', 0)) if tokens.get('expires_in') else None)


def load():
    credentials = json.loads(keyring(['lookup']))
    if credentials.get('expires') and credentials['expires'] <= time.time() + 60:
        if not credentials.get('refresh_token'):
            raise AuthError('Session expired. Authorise Discord Phoenix again.')
        credentials = exchange(credentials['client_id'], credentials['secret'],
                               grant_type='refresh_token', refresh_token=credentials['refresh_token'])
        save(credentials)
    return credentials


def authorise(rpc, client_id, secret):
    rpc.connect(client_id)
    result = rpc.call('AUTHORIZE', dict(client_id=client_id, scopes=SCOPES))
    credentials = exchange(client_id, secret, grant_type='authorization_code', code=result['code'])
    rpc.call('AUTHENTICATE', dict(access_token=credentials['access_token']))
    save(credentials)
