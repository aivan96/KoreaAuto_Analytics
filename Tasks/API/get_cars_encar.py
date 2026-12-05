import logging
from TG.tg_lib import send_logs_sync as send_tg
from datetime import datetime
import pandas as pd
from xapikorea import XAPIKorea
from Config.config import api_keys, tg, log_conf
from Lib.s3_lib import load_object_to_s3

dt = datetime.now().strftime('%Y%m%d%H%M%S')

logging.basicConfig(**log_conf)
logger = logging.getLogger('encar_cars_api')
df = None

try:
    with XAPIKorea(api_keys['xapikorea']) as client:
        account = client.me()
        logger.info(f'Connection successful. Email: {account.email}')

        cars = client.search(limit=5)

        if not cars.results:
            logger.warning('API returned 0 cars. Maybe the limit is too low or no listings.')
            send_tg(tg['chat_id'], 'API returned 0 cars. Maybe the limit is too low or no listings.', 'WARN')
            raise ValueError("API returned empty data")

        logger.info(f'Data successfully extracted. Length: {len(cars.results)}')

        df = pd.DataFrame(cars.results)
        if df.empty:
            logger.error('DataFrame is empty after conversion!')
            send_tg(tg['chat_id'], 'DataFrame is empty after conversion!', 'ERROR')
            raise ValueError('Data conversion error')

        logger.info(f'Data successfully converted. IDs cars: {df["id"].tolist()}')
except Exception as e:
    logger.exception(f"Pipeline failed with error: {e}")
    send_tg(tg['chat_id'], f'Pipeline failed with error: {e}', 'EXCEPTION')
    raise

load_object_to_s3('json', df, 'koreaauto', 'encar_cars_api', 'raw', 'encar')
