import pandas as pd
import requests as rq
# from hermes.sources.custom import CustomSourceExtractor
# from hermes.connectors import get_connector
from custom_source.connector import CustomSourceExtractor

OUTPUT_NAME = "float_rates"


class FloatRatesSourceExtractor(CustomSourceExtractor):
    def extract(self, endpoint, last_date=None, **kwargs):
        if last_date:
            ...
        response = rq.get(endpoint)
        raw_data = response.json()
        return {OUTPUT_NAME: raw_data}

    def to_tabular(self, raw_data: dict) -> list[dict]:
        return list(raw_data.values())

    def process_data(self, output_dc: dict) -> pd.DataFrame:
        return pd.DataFrame(self.to_tabular(output_dc[OUTPUT_NAME]))
