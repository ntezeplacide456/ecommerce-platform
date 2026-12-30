import pytest
from channels.testing import WebsocketCommunicator

from config.asgi import application


@pytest.mark.asyncio
async def test_health_websocket_ping_pong():
    communicator = WebsocketCommunicator(application, "/ws/health/")
    connected, _ = await communicator.connect()
    assert connected
    await communicator.send_json_to({"type": "ping"})
    response = await communicator.receive_json_from(timeout=2)
    assert response == {"type": "pong"}
    await communicator.disconnect()
