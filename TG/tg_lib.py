import requests
import logging
from aiogram import Bot
from Config.config import tg, log_conf

_bot: Bot | None = None
logging.basicConfig(**log_conf)

def send_logs_sync(channels: int | list[int], text: str, level: str = 'INFO') -> None:
    logger = logging.getLogger('send_logs_sync')
    prefix = {'INFO': 'ℹ️', 'WARN': '⚠️', 'ERROR': '❌', 'EXCEPTION': '🛑'}.get(level, '•')
    url = f'https://api.telegram.org/bot{tg["token"]}/sendMessage'
    try:
        if isinstance(channels, int):
            logger.info(f'Sending logs to the channel: {channels}')
            response = requests.post(
                url,
                json={'chat_id': channels, 'text': f'{prefix} {text}'},
                timeout=5
            )
            response.raise_for_status()
            logger.info(f'Logs send successfully. Status code: {response.status_code}')
        elif isinstance(channels, list):
            for chanel in channels:
                logger.info(f'Sending logs to the channel: {channels}')
                response = requests.post(
                    url,
                    json={'chat_id': chanel, 'text': f'{prefix} {text}'},
                    timeout=5
                )
                response.raise_for_status()
                logger.info(f'Logs send successfully. Status code: {response.status_code}')
    except Exception as e:
        raise Exception(f'Cant send logs. Exception: {e}')

def send_log_file(channels: int | list[int], path: str) -> None:
    with open(path, 'rb') as file:
        logger = logging.getLogger('send_log_file')
        files = {'document': file}
        url = f'https://api.telegram.org/bot{tg["token"]}/sendDocument'
        try:
            if isinstance(channels, int):
                logger.info(f'Sending logs file to the channel: {channels}')
                data = {'chat_id': channels}
                response = requests.post(url, data=data, files=files)
                response.raise_for_status()
                logger.info(f'Logs file send successfully. Status code: {response.status_code}')
            elif isinstance(channels, list):
                for chanel in channels:
                    logger.info(f'Sending logs file to the channel: {channels}')
                    data = {'chat_id': chanel}
                    response = requests.post(url, data=data, files=files)
                    response.raise_for_status()
                    logger.info(f'Logs file send successfully. Status code: {response.status_code}')
        except Exception as e:
            raise Exception(f'Cant send logs file. Exception: {e}')
