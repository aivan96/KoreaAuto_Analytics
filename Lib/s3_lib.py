import io
import pandas as pd
import logging
from minio import Minio
from minio.error import S3Error
from Config.config import conf_minio
from datetime import datetime

logger = logging.getLogger(__name__)

_minio_client = None
def get_minio_client() -> Minio:
    global _minio_client
    if _minio_client is None:
        _minio_client = Minio(endpoint=conf_minio['endpoint'],
                       access_key=conf_minio['access_key'],
                       secret_key=conf_minio['secret_key'],
                       secure=conf_minio['secure'],
                       region=conf_minio['region'])
    return _minio_client

def load_object_to_s3(load_type: str, dataframe: pd.DataFrame,
                      bucket_name: str, layer: str, source: str):
    dt = datetime.now().strftime('%Y%m%d%H%M%S')
    client = get_minio_client()
    try:
        if not client.bucket_exists(bucket_name):
            logger.info(f'Bucket {bucket_name} does not exist. Creating it.')
            client.make_bucket(bucket_name)
            logger.info(f'Bucket {bucket_name} created successfully.')

        object_name = f'{layer}/{source}/{dt}.{load_type.lower()}'

        if load_type.lower() == 'json':
            data = dataframe.to_json(orient='records', force_ascii=False).encode("utf-8")
            content_type = 'application/json'
        elif load_type.lower() == 'csv':
            data = dataframe.to_csv(index=False).encode("utf-8")
            content_type = 'text/csv'
        elif load_type.lower() == 'parquet':
            data = dataframe.to_parquet(engine="pyarrow")
            content_type = 'application/parquet'
        else:
            raise ValueError(f'load_type {load_type} is not supported. Supported types: json, csv and parquet')

        if data is not None:
            logger.info(f'Object {object_name} starting to upload to {bucket_name}.')
            client.put_object(
                bucket_name,
                object_name,
                io.BytesIO(data),
                length=len(data),
                content_type=content_type
            )
            logger.info(f'Object {dt}.{load_type.lower()} uploaded successfully. Path: {bucket_name}/{object_name}.')

    except S3Error as e:
        logger.warning(f'S3 error while uploading data to Minio: {e!r}')
        raise
    except Exception:
        logger.exception('Exception while uploading data to Minio')
        raise