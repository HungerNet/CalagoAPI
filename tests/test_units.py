'''Tests for helpers that do not need the fake panel.'''
import pytest

from calagoapi import Page, convert, formatBytes, formatDuration, triggers, actions, variable
from calagoapi.account.models import CommandSnippet, eggsMatcher
from calagoapi.api.client import clean, segment
from calagoapi.api.files import FilesAPI
from calagoapi.files import splitPath, joinPath
from calagoapi.users.activity import Activity
from calagoapi.utils.model import Model, idOf


def test_page():
    page = Page([1, 2], total=5, page=1, per_page=2)
    assert len(page) == 2 and page.getPageCount() == 3 and page.hasNextPage()
    doubled = page.map(lambda x: x * 2)
    assert list(doubled) == [2, 4] and doubled.getTotal() == 5


@pytest.mark.parametrize('per_page', [None, 30, 500])
def test_list_files_stays_within_panel_page_limit(per_page):
    # the panel answers 400 "per_page: greater than 100" above 100 (issue #1)
    names = [f'file{i}' for i in range(250)]

    class Client:
        def get(self, path, params):
            size = params['per_page']
            assert size <= 100
            start = (params['page'] - 1) * size
            return {'entries': {'data': names[start:start + size], 'total': len(names), 'page': params['page'], 'per_page': size}}

    _, entries = FilesAPI(Client()).list('server', '/', per_page=per_page)
    assert list(entries) == names


@pytest.mark.parametrize('permanent, sent', [(None, {}), (True, {'permanent': True}), (False, {'permanent': False})])
def test_delete_only_mentions_the_trash_when_asked(permanent, sent):
    class Client:
        def post(self, path, json=None):
            self.body = clean(json)

    client = Client()
    FilesAPI(client).delete('server', '/logs', ['old.log'], permanent)
    assert client.body == {'root': '/logs', 'files': ['old.log'], **sent}


def test_id_of():
    assert idOf('abc') == 'abc'
    assert idOf(Model(None, {'uuid': 'u1'})) == 'u1'
    assert idOf(None) is None


def test_clean_drops_none():
    assert clean({'a': 1, 'b': None, 'c': False}) == {'a': 1, 'c': False}


def test_segment_encodes_slashes():
    assert segment('logs/wings.log') == 'logs%2Fwings.log'


def test_paths():
    assert splitPath('/plugins/config.yml') == ('/plugins', 'config.yml')
    assert splitPath('server.jar') == ('/', 'server.jar')
    assert joinPath('/plugins/', 'a.jar') == '/plugins/a.jar'


def test_convert():
    assert convert.byte(2048, 'mib', 'gib') == 2.0
    assert convert.time(90_000, 'ms', 'min') == 1.5
    assert formatBytes(1536) == '1.5 KiB'
    assert formatDuration(3_900_000) == '1h 5m'
    with pytest.raises(ValueError):
        convert.byte(1, 'b', 'parsecs')


def test_builders_accept_variable_names():
    assert triggers.consoleLine('x', output_into='line')['output_into'] == {'variable': 'line'}
    assert triggers.consoleLine('x', output_into=variable('line'))['output_into'] == {'variable': 'line'}
    assert actions.matchRegex('a', '(.)', ['x', None])['output_into'] == [{'variable': 'x'}, None]
    assert actions.renameFiles('/', [('a', 'b')])['files'] == [{'from': 'a', 'to': 'b'}]


def test_eggs_matcher():
    # an empty egg list meant every egg before matchers, the panel migrated it the same way
    assert eggsMatcher() == eggsMatcher([]) == {'type': 'all'}
    assert eggsMatcher([Model(None, {'uuid': 'e1'}), 'e2']) == {'type': 'eggs', 'eggs': ['e1', 'e2']}


def test_command_snippet_eggs():
    eggs = lambda data: CommandSnippet(None, data).getEggs()
    assert eggs({'matcher': {'type': 'all'}}) == []
    assert eggs({'matcher': {'type': 'eggs', 'eggs': ['e1']}}) == ['e1']
    assert eggs({'matcher': {'type': 'never'}}) is None
    assert eggs({'matcher': {'type': 'not', 'matcher': {'type': 'eggs', 'eggs': ['e1']}}}) is None
    assert eggs({'eggs': ['e1']}) == ['e1']    # panels before matchers


def test_activity_is_api():
    is_api = lambda data: Activity(None, data).isApi()
    assert is_api({'api_key': {'uuid': 'k1', 'name': 'bot'}})
    assert is_api({'api_key': None, 'admin_api_key': {'uuid': 'k1', 'name': 'bot'}})
    assert not is_api({'api_key': None, 'admin_api_key': None})
    assert is_api({'is_api': True}) and not is_api({'is_api': False})    # older panels
