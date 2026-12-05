import io
import pandas as pd
import logging
from minio import Minio
from minio.error import S3Error
from Config.config import log_conf, conf_minio
from datetime import datetime

def load_object_to_s3(load_type: str, dataframe: pd.DataFrame,
                      bucket_name: str, log_name: str, layer: str, source: str):
    try:
        logging.basicConfig(**log_conf)
        logger = logging.getLogger(log_name)
        dt = datetime.now().strftime('%Y%m%d%H%M%S')
        client = Minio(endpoint=conf_minio['endpoint'],
                       access_key=conf_minio['access_key'],
                       secret_key=conf_minio['secret_key'],
                       secure=conf_minio['secure'],
                       region=conf_minio['region'])

        if not client.bucket_exists(bucket_name):
            logger.info(f'Bucket {bucket_name} does not exist. Creating it.')
            client.make_bucket(bucket_name)
            logger.info(f'Bucket {bucket_name} created successfully.')


        object_name = f'{layer}/{source}/{dt}.{load_type.lower()}'
        if load_type.lower() == 'json':
            json_data = dataframe.to_json(orient='records', force_ascii=False)
            json_bytes = json_data.encode('utf-8')

            logger.info(f'Object {object_name} starting to upload to {bucket_name}.')
            client.put_object(
                bucket_name,
                object_name,
                io.BytesIO(json_bytes),
                length=len(json_bytes),
                content_type='application/json'
            )
            logger.info(f'Object {dt}.{load_type.lower()} uploaded successfully. Path: {bucket_name}/{object_name}.')
        elif load_type.lower() == 'csv':
            csv_bytes = dataframe.to_csv(index=False).encode("utf-8")

            logger.info(f'Object {object_name} starting to upload to {bucket_name}.')
            client.put_object(
                bucket_name,
                object_name,
                io.BytesIO(csv_bytes),
                length=len(csv_bytes),
                content_type="text/csv"
            )
            logger.info(f'Object {dt}.{load_type.lower()} uploaded successfully. Path: {bucket_name}/{object_name}.')
        elif load_type.lower() == 'parquet':
            parquet_data = dataframe.to_parquet(engine="pyarrow")

            logger.info(f'Object {object_name} starting to upload to {bucket_name}.')
            client.put_object(
                bucket_name,
                object_name,
                io.BytesIO(parquet_data),
                length=len(parquet_data),
                content_type='application/parquet'
            )
            logger.info(f'Object {dt}.{load_type.lower()} uploaded successfully. Path: {bucket_name}/{object_name}.')
        else:
            raise ValueError(f'load_type {load_type} is not supported. Supported types: json, csv and parquet')

    except S3Error as e:
        logger.warning(f'S3 error while uploading data to Minio: {e!r}')
        raise
    except Exception as e:
        logger.exception(f'Exception while uploading data to Minio: {e}')
        raise