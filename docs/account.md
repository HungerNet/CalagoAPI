# Account and authentication

## Your account

`panel.account` is the user that owns the API key.

```python
account = panel.account
print(account.getUsername(), account.getEmail(), account.getName())
account.isAdmin()
account.hasTwoFactor()
account.isEmailVerified()

account.setName('Alex', 'Rivera')
account.setLanguage('de')
account.setAvatar('avatar.png')
account.removeAvatar()

account.getActivity(page=1, per_page=20)
account.getSettings()
account.updateSettings({...})
account.refresh()
```

### Actions that need a login session

Calagopus newer than 1.2.11 only allows these from a login session that recently confirmed
its password, never with an API key:

- changing the password or email, and turning password login on or off
- adding or removing security keys, and turning two-factor (TOTP or email) on or off
- unlinking OAuth accounts

With an API key the panel refuses them and CalagoAPI raises `PermissionDeniedError`, so do
them in the panel website. Older panels accept them with an API key and your current password:

```python
account.changePassword('old', 'new')
account.changeEmail('new@example.com', password='...')
```

### Permissions

```python
permissions = panel.account.getPermissions()
permissions['server_permissions']    # every server permission, e.g. for subusers and API keys
permissions['admin_permissions']
permissions['user_permissions']
```

## API keys

The secret is only returned once, right after creation.

```python
key = panel.account.createApiKey(
    'backup-bot',
    server_permissions=['backup.*', 'control.console'],
    allowed_ips=['203.0.113.10/32'],
    expires='2027-01-01T00:00:00Z',
)
print(key.getKey())    # store it now

for key in panel.account.getApiKeys():
    print(key.getName(), key.getKeyStart(), key.getLastUsed(), key.isEnabled())

key.disable()
key.update(server_permissions=['backup.read'])
new_secret = key.recreate()
key.duplicate('backup-bot-2')
key.delete()
```

## SSH keys

```python
panel.account.addSshKey('laptop', 'ssh-ed25519 AAAA... me@laptop')
panel.account.importSshKeys('github', 'octocat')     # github, gitlab or launchpad
for key in panel.account.getSshKeys():
    print(key.getName(), key.getFingerprint())
```

## Security keys (passkeys)

Registration needs a WebAuthn-capable client, so CalagoAPI exposes both halves. Registering
and deleting keys needs a login session on Calagopus newer than 1.2.11
([details](#actions-that-need-a-login-session)).

```python
pending = panel.account.startSecurityKeyRegistration('YubiKey', password='...')
# pass pending['options'] to your authenticator, then:
panel.account.finishSecurityKeyRegistration(pending['security_key'], credential)

panel.account.getSecurityKeys()
```

## Two-factor authentication

Turning two-factor on or off needs a login session on Calagopus newer than 1.2.11
([details](#actions-that-need-a-login-session)).

```python
setup = panel.account.getTwoFactorSetup()      # {'secret': ..., 'otp_url': ...}
codes = panel.account.enableTwoFactor('123456', password='...')
panel.account.disableTwoFactor('123456', password='...')

panel.account.enableEmailTwoFactor(password='...')
```

## Sessions and OAuth links

```python
for session in panel.account.getSessions():
    print(session.getIP(), session.getUserAgent(), session.isCurrent())
panel.account.logoutOtherSessions()

for link in panel.account.getOAuthLinks():
    print(link.getProvider()['name'], link.getIdentifier())
```

## Command snippets

Saved console commands, shown on the servers whose egg the snippet's matcher selects
(Calagopus 1.2.10 and newer).

```python
snippet = panel.account.createCommandSnippet('Day', 'time set day')              # every egg
snippet = panel.account.createCommandSnippet('Day', 'time set day', eggs=[egg])  # only these eggs
snippet = panel.account.createCommandSnippet('Day', 'time set day', matcher={    # every egg but one
    'type': 'not', 'matcher': {'type': 'eggs', 'eggs': [egg_uuid]},
})
snippet.getMatcher()       # {'type': 'all'}, {'type': 'eggs', 'eggs': [...]}, ...
snippet.update(eggs=[])    # back to every egg
snippet.runOn(server)
panel.account.getCommandSnippets()
panel.servers.getCommandSnippets(egg)      # snippets for one egg
```

## Public endpoints

`panel.auth` wraps endpoints that work without an API key.

```python
panel.auth.forgotPassword('user@example.com')
panel.auth.resetPassword(token, 'new-password')
panel.auth.verifyEmail(token)
panel.auth.register('alex', 'alex@example.com', 'password')

for provider in panel.auth.getOAuthProviders():
    print(f'{provider["name"]}: {panel.auth.getOAuthLoginUrl(provider)}')

result = panel.auth.login('alex', 'password')
if result['type'] == 'two_factor_required':
    panel.auth.completeTwoFactor('123456', result['token'])
```

Panel information:

```python
panel.getSettings()['app']['name']
panel.getLanguages()
panel.getAnnouncements()
```
