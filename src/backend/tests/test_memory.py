import os

from fastapi.testclient import TestClient

from app.main import app


def test_memory_crud_and_search_flow():
    if os.path.exists('/tmp/nova_memory_test.db'):
        os.remove('/tmp/nova_memory_test.db')

    client = TestClient(app)

    create_response = client.post('/memory', json={
        'text': 'I prefer Python for backend development.',
        'category': 'preference',
        'importance': 85,
        'source': 'conversation',
        'profile': True,
        'sensitive': False,
    })
    assert create_response.status_code == 200
    memory_payload = create_response.json()
    assert memory_payload['success'] is True
    assert 'memory' in memory_payload['data']

    list_response = client.get('/memory')
    assert list_response.status_code == 200
    memories = list_response.json()['data']['memories']
    assert len(memories) >= 1

    search_response = client.post('/memory/search', json={'query': 'favorite programming language', 'limit': 3})
    assert search_response.status_code == 200
    search_payload = search_response.json()
    assert search_payload['success'] is True
    assert 'memories' in search_payload['data']

    stats_response = client.get('/memory/statistics')
    assert stats_response.status_code == 200
    stats_payload = stats_response.json()['data']
    assert 'total_memories' in stats_payload
