from abc import ABC, abstractmethod


class ChannelAdapter(ABC):
    @abstractmethod
    async def handle_incoming(self, *args, **kwargs) -> None:
        """Обработка входящего события канала."""

    @abstractmethod
    async def send_message(self, external_id: str, text: str) -> None:
        """Отправка текстового ответа пользователю."""
