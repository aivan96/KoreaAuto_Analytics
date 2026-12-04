import requests
from aiogram import Bot
from Config.config import tg

_bot: Bot | None = None

def send_logs_sync(channels: int | list[int], text: str, level: str = 'INFO') -> None:
    prefix = {'INFO': 'ℹ️', 'WARN': '⚠️', 'ERROR': '❌', 'EXCEPTION': '🛑'}.get(level, '•')
    url = f'https://api.telegram.org/bot{tg["token"]}/sendMessage'
    try:
        if isinstance(channels, int):
            requests.post(
                url,
                json={'chat_id': channels, 'text': f'{prefix} {text}'},
                timeout=5
            )
        elif isinstance(channels, list):
            for chanel in channels:
                requests.post(
                    url,
                    json={'chat_id': chanel, 'text': f'{prefix} {text}'},
                    timeout=5
                )
    except Exception as e:
        raise Exception(f'Cant send logs. Exception: {e}')

def send_log_file(channels: int | list[int], path: str) -> None:
    with open(path, 'rb') as file:
        files = {'document': file}
        url = f'https://api.telegram.org/bot{tg["token"]}/sendDocument'
        try:
            if isinstance(channels, int):
                data = {'chat_id': channels}
                requests.post(url, data=data, files=files)
            elif isinstance(channels, list):
                for chanel in channels:
                    data = {'chat_id': chanel}
                    requests.post(url, data=data, files=files)
        except Exception as e:
            raise Exception(f'Cant send logs file. Exception: {e}')
