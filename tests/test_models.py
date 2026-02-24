# Author: Matheus C. Pestana

import pytest

from ingest.models import get_model_type, get_table_for_sheet, is_data_file


def test_get_model_type_general():
    assert get_model_type("APL000001_APPLE_CONFIDENTIAL.xlsx") == "general"
    assert get_model_type("APL000001_APPLE_CONFIDENTIAL (2).xlsx") == "general"


def test_get_model_type_nuvem():
    assert get_model_type("APL000001_APPLE_CONFIDENTIAL_MODELO_NUVEM.xlsx") == "nuvem"


def test_get_model_type_cadastro():
    assert get_model_type("APL000001_APPLE_CONFIDENTIAL_MODELO_CADASTRO.xlsx") == "cadastro"


def test_is_data_file_accepts_confidential():
    assert is_data_file("APL000001_APPLE_CONFIDENTIAL.xlsx") is True
    assert is_data_file("APL000001_APPLE_CONFIDENTIAL_MODELO_NUVEM.xlsx") is True


def test_is_data_file_rejects_data_guide():
    assert is_data_file("202200016836_314416_Data_Guide.xlsx") is False
    assert is_data_file("NUVEM_Data_Guide.xlsx") is False
    assert is_data_file("CADASTRO _Data_Guide.xlsx") is False


def test_get_table_for_sheet():
    assert get_table_for_sheet("GCRM_Account") == "gcrm_account"
    assert get_table_for_sheet("AMS Transactions_Account") == "ams_transactions_account"
    assert get_table_for_sheet("Device Key") == "device_key"
    assert get_table_for_sheet("Unknown_Sheet") is None
