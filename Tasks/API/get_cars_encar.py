import logging
from TG.tg_lib import send_logs_sync as send_tg
import pandas as pd
from xapikorea import XAPIKorea
from Config.config import api_keys, tg
from Config.log_setup import setup_logging
from Lib.s3_lib import load_object_to_s3
from Lib.lib import clean_string, clean_int, clean_float, validate_car
from dataclasses import asdict

REQUIRED_FIELDS = {
        'id',
        'manufacturer',
        'model'
}

OPTIONAL_FIELDS = {
        'price',
        'mileage'
}

FIELD_MAPPING = {
    'car_id': 'id',
    'producer': 'manufacturer',
    'pattern': 'model',
}

logger = logging.getLogger(__name__)

def extract_cars(limit: int = 5) -> list[dict]:
    if limit <= 0:
        raise ValueError("Limit must be greater than 0")

    try:
        with XAPIKorea(api_keys['xapikorea']) as client:
            account = client.me()
            logger.info(f'Connection successful. Email: {account.email}')

            response = client.search(limit=limit)
            cars = response.results

            if cars is None:
                raise ValueError('API returned None instead of results')

            if not cars:
                logger.warning('API returned 0 cars. Maybe the limit is too low or no listings.')
                return []

            logger.info(f'Data successfully extracted. Length: {len(cars)}')
            return [asdict(car) for car in cars]


    except Exception:
        logger.error('Connection failed')
        send_tg(tg['chat_id'], 'Connection failed', 'ERROR')
        raise

def normalize_schema(data: list[dict]) -> list[dict]:
    logger.info('Schema normalization started')
    normalized_data = []
    seen = set()
    for car in data:
        normalized_car = {}
        for key, value in car.items():
            new_key = FIELD_MAPPING.get(key, key)
            normalized_car[new_key] = value
            if key in FIELD_MAPPING and key not in seen:
                logger.warning(f'Field {key} will be changed to {new_key}')
                seen.add(key)
        normalized_data.append(normalized_car)
    logger.info(f'Schema normalization ended. Records processed: {len(normalized_data)}')
    return normalized_data

def validate_schema(data: list[dict]) -> set[str]:
    logger.info('Schema validation started')
    missing_required = set()
    missing_optional = set()
    for car in data:
        fields = set(car.keys())
        missing_required.update(REQUIRED_FIELDS - fields)
        missing_optional.update(OPTIONAL_FIELDS - fields)
    if missing_required:
        logger.error(f'Missing required fields: {missing_required}')
        raise ValueError(f'Missing required fields: {missing_required}')
    if missing_optional:
        logger.warning(f'Missing optional fields: {missing_optional}')
    logger.info(f'Schema validation ended. Records processed: {len(data)}')
    return missing_optional

def transform_cars(data: list[dict]) -> tuple[pd.DataFrame, pd.DataFrame]:
    logger.info('Transforming cars started')
    valid_cars = []
    quarantined_cars = []
    quarantine_reasons = {}
    seen = set()
    valid_count = 0
    invalid_count = 0
    duplicate_count = 0
    for car in data:
        transformed_car = car.copy()
        transformed_car['id'] = clean_int(car.get('id'))
        transformed_car['manufacturer'] = clean_string(car.get('manufacturer'))
        transformed_car['model'] = clean_string(car.get('model'))
        transformed_car['price'] = clean_float(car.get('price'))

        errors = validate_car(transformed_car)
        if errors:
            quarantined_cars.append({
                **transformed_car,
                'errors': errors
            })
            invalid_count += 1
            continue

        if transformed_car['id'] in seen:
            quarantined_cars.append({
                **transformed_car,
                'errors': ['Duplicate ID']
            })
            duplicate_count += 1
            continue
        valid_count += 1
        seen.add(transformed_car['id'])
        valid_cars.append(transformed_car)
    if quarantined_cars:
        for car in quarantined_cars:
            for reason in car['errors']:
                quarantine_reasons[reason] = quarantine_reasons.get(reason, 0) + 1
        for reason, count in quarantine_reasons.items():
            logger.warning(f'{reason}: {count}')
    logger.info(f'Transforming cars ended.'
                f'Total: {len(data)} | Valid: {valid_count} | Invalid: {invalid_count} | Duplicated: {duplicate_count}')
    return pd.DataFrame(valid_cars), pd.DataFrame(quarantined_cars)

def main():
    setup_logging()
    logger.info("ETL pipeline started")

    try:
        data = extract_cars()
        print(data)
        normalized_data = normalize_schema(data)
        missing_optional = validate_schema(normalized_data)
        valid_cars, quarantined_cars = transform_cars(normalized_data)
        load_object_to_s3('json', valid_cars, 'koreaauto', 'raw', 'encar')
        if not quarantined_cars.empty:
            load_object_to_s3(
                'json',
                quarantined_cars,
                'koreaauto',
                'raw',
                'quarantined_encar'
            )
        else:
            logger.info("No quarantined records. Skipping quarantine upload")

        logger.info("ETL pipeline finished")
    except Exception:
        logger.exception('ETL pipeline get_cars_encar.py failed')
        send_tg(tg['chat_id'], 'ETL pipeline failed', 'ERROR')
        raise

if __name__ == '__main__':
    main()