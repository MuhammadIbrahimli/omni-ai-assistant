import asyncio
import logging

import pytest

from app.core.llm import generate_reply

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)


@pytest.mark.asyncio
async def test_generate_reply_delivery_question():
    reply = await generate_reply(
        channel="test",
        external_id="12345",
        user_message="Сколько стоит доставка?",
        user_name="Тестовый клиент",
    )

    logger.info("Assistant reply: %s", reply)
    assert reply
    assert len(reply) > 0


if __name__ == "__main__":
    async def _run():
        reply = await generate_reply(
            channel="test",
            external_id="12345",
            user_message="Сколько стоит доставка?",
            user_name="Тестовый клиент",
        )
        logger.info("Assistant reply: %s", reply)

    asyncio.run(_run())
