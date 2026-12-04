import logging
from minio import Minio
from minio.error import S3Error
import io
from TG.tg_lib import send_logs_sync as send_tg, send_log_file
from datetime import datetime
import pandas as pd
from xapikorea import XAPIKorea
from Config.config import api_keys, tg, log_conf, conf_minio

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

try:
    json_data = df.to_json(orient='records', force_ascii=False)
    json_bytes = json_data.encode('utf-8')

    bucket_name = 'koreaauto'
    source = 'encar'
    client = Minio(endpoint=conf_minio['endpoint'],
                   access_key=conf_minio['access_key'],
                   secret_key=conf_minio['secret_key'],
                   secure=conf_minio['secure'],
                   region=conf_minio['region'])

    if not client.bucket_exists(bucket_name):
        logger.info(f'Bucket {bucket_name} does not exist. Creating it.')
        client.make_bucket(bucket_name)
        logger.info(f'Bucket {bucket_name} created successfully.')
    object_name = f'raw/{source}/encar_cars_{dt}.json'

    logger.info(f'Object {object_name} starting to upload to {bucket_name}.')
    client.put_object(
        bucket_name,
        object_name,
        io.BytesIO(json_bytes),
        length=len(json_bytes),
        content_type='application/json'
    )
    logger.info(f'Object {object_name} uploaded successfully. Path: {bucket_name}/{object_name}.')

except S3Error as e:
    logger.warning(f'S3 error while uploading data to Minio: {e!r}')
    raise
except Exception as e:
    logger.exception(f'Exception while uploading data to Minio: {e}')
    raise