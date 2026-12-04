import logging
from TG.tg_lib import send_logs_sync as send_tg, send_log_file
from datetime import datetime
import pandas as pd
from xapikorea import XAPIKorea
from Config.config import api_keys, tg

dt = datetime.now().strftime('%Y%m%d%H%M%S')

logging.basicConfig(
    level=logging.INFO,
    encoding="utf-8",
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger('encar_cars_api')

try:
    with XAPIKorea(api_keys['xapikorea']) as client:
        account = client.me()
        logger.info(f'Connection successful. Email: {account.email}')
        send_tg(tg['chat_id'], f'Connection successful. Email: {account.email}', 'INFO')

        cars = client.search(limit=5)

        if not cars.results:
            logger.warning('API returned 0 cars. Maybe the limit is too low or no listings.')
            send_tg(tg['chat_id'], 'API returned 0 cars. Maybe the limit is too low or no listings.', 'WARN')
            raise ValueError("API returned empty data")

        logger.info(f'Data successfully extracted. Length: {len(cars.results)}')
        send_tg(tg['chat_id'], f'Data successfully extracted. Length: {len(cars.results)}', 'INFO')

        df = pd.DataFrame(cars.results)
        if df.empty:
            logger.error('DataFrame is empty after conversion!')
            send_tg(tg['chat_id'], 'DataFrame is empty after conversion!', 'ERROR')
            raise ValueError('Data conversion error')

        logger.info(f'Data successfully converted. IDs cars: {df["id"].tolist()}')
        send_tg(tg['chat_id'], f'Data successfully converted. IDs cars: {df["id"].tolist()}', 'INFO')

        output_file = f'encar_cars_{dt}.json'
        df.to_json(output_file, orient='records')
        logger.info(f'Data successfully saved. File: {output_file}')
        send_tg(tg['chat_id'], f'Data successfully saved. File: {output_file}', 'INFO')

except Exception as e:
    logger.exception(f"Pipeline failed with error: {e}")
    send_tg(tg['chat_id'], f'Pipeline failed with error: {e}', 'EXCEPTION')
    raise
