import requests
import logging
from Config.config import tg

logger = logging.getLogger(__name__)

def send_logs_sync(channels: int | list[int], text: str, level: str = 'INFO') -> None:
    prefix = {'INFO': 'ℹ️', 'WARN': '⚠️', 'ERROR': '❌', 'EXCEPTION': '🛑'}.get(level, '•')
    url = f'https://api.telegram.org/bot{tg["token"]}/sendMessage'
    channels = [channels] if isinstance(channels, int) else channels
    try:
        for chanel in channels:
            logger.info(f'Sending logs to the channel: {channels}')
            response = requests.post(
                url,
                json={'chat_id': chanel, 'text': f'{prefix} {text}'},
                timeout=30
            )
            response.raise_for_status()
            logger.info(f'Logs send successfully. Status code: {response.status_code}')
    except Exception as e:
        raise RuntimeError('Cant send logs.') from e

def send_log_file(channels: int | list[int], path: str) -> None:
        url = f'https://api.telegram.org/bot{tg["token"]}/sendDocument'
        channels = [channels] if isinstance(channels, int) else channels
        try:
            for chanel in channels:
                with open(path, 'rb') as file:
                    files = {'document': file}
                    logger.info(f'Sending logs file to the channel: {channels}')
                    data = {'chat_id': chanel}
                    response = requests.post(url, data=data, files=files, timeout=30)
                    response.raise_for_status()
                    logger.info(f'Logs file send successfully. Status code: {response.status_code}')
        except Exception as e:
            raise RuntimeError('Cant send logs file.') from e
