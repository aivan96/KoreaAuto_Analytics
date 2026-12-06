import logging
from TG.tg_lib import send_logs_sync as send_tg
import pandas as pd
from xapikorea import XAPIKorea
from Config.config import api_keys, tg
from Config.log_setup import setup_logging
from Lib.s3_lib import load_object_to_s3

logger = logging.getLogger(__name__)

def run_pipeline(limit: int = 5) -> pd.DataFrame:
    try:
        with XAPIKorea(api_keys['xapikorea']) as client:
            account = client.me()
            logger.info(f'Connection successful. Email: {account.email}')

            cars = client.search(limit=limit)

            if not cars.results:
                logger.warning('API returned 0 cars. Maybe the limit is too low or no listings.')
                raise ValueError("API returned empty data")

            logger.info(f'Data successfully extracted. Length: {len(cars.results)}')

            df = pd.DataFrame(cars.results)
            if df.empty:
                logger.error('DataFrame is empty after conversion!')
                send_tg(tg['chat_id'], 'DataFrame is empty after conversion!', 'ERROR')
                raise ValueError('Data conversion error')

            logger.info(f'Data successfully converted. IDs cars: {df["id"].tolist()}')
    except Exception:
        logger.exception("Pipeline failed with error")
        try:
            send_tg(tg['chat_id'], 'Pipeline failed with error', 'EXCEPTION')
        except Exception:
            logger.error("Cant send message to Telegram")
        raise
    return df

def main():
    setup_logging()
    df = run_pipeline()
    load_object_to_s3('json', df, 'koreaauto', 'raw', 'encar')
    logger.info("Done")

if __name__ == '__main__':
    main()