from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.db_models import Client, Message


async def get_or_create_client(
    session: AsyncSession,
    channel: str,
    external_id: str,
    name: str | None = None,
) -> Client:
    result = await session.execute(
        select(Client).where(
            Client.channel == channel,
            Client.external_id == external_id,
        )
    )
    client = result.scalar_one_or_none()

    if client is None:
        client = Client(channel=channel, external_id=external_id, name=name)
        session.add(client)
        await session.flush()
    elif name and client.name != name:
        client.name = name
        await session.flush()

    return client


async def save_message(
    session: AsyncSession,
    client_id: int,
    role: str,
    content: str,
) -> Message:
    message = Message(client_id=client_id, role=role, content=content)
    session.add(message)
    await session.flush()
    return message


async def get_history(
    session: AsyncSession,
    client_id: int,
    limit: int = 10,
) -> list[dict]:
    result = await session.execute(
        select(Message)
        .where(Message.client_id == client_id)
        .order_by(Message.created_at.desc())
        .limit(limit)
    )
    messages = list(reversed(result.scalars().all()))
    return [{"role": m.role, "content": m.content} for m in messages]


async def mark_needs_human(session: AsyncSession, client_id: int) -> None:
    result = await session.execute(select(Client).where(Client.id == client_id))
    client = result.scalar_one()
    client.needs_human = True
    await session.flush()
