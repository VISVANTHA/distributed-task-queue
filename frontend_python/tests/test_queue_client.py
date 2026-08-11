from frontend.queue_client import BackendUnavailableError, QueueClient


def test_client_defaults():
    client = QueueClient()
    assert client.base_url.startswith("http://")


def test_backend_unavailable(monkeypatch):
    client = QueueClient("http://127.0.0.1:59999")

    def boom(*_args, **_kwargs):
        raise BackendUnavailableError("Backend unavailable")

    monkeypatch.setattr(client, "_request", boom)
    assert client.is_connected() is False
