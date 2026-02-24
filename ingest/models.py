# Author: Matheus C. Pestana
# Mapeamento: nome do arquivo -> modelo (general|nuvem|cadastro); nome da aba -> tabela SQLite.

import re

# Arquivos que contêm dados (não são Data Guide)
CONFIDENTIAL_PATTERN = re.compile(
    r"APL000001_APPLE_CONFIDENTIAL.*\.xlsx$",
    re.IGNORECASE,
)
EXCLUDE_DATA_GUIDE = re.compile(r"Data_Guide|Data Guide", re.IGNORECASE)


def get_model_type(filename: str) -> str:
    """Retorna 'nuvem', 'cadastro' ou 'general' conforme o nome do arquivo."""
    name = filename.lower()
    if "modelo_nuvem" in name or "nuvem" in name:
        return "nuvem"
    if "modelo_cadastro" in name or "cadastro" in name:
        return "cadastro"
    return "general"


# Nome exato da aba no Excel -> nome da tabela no SQLite
SHEET_TO_TABLE = {
    "GCRM_Account": "gcrm_account",
    "Registrations_Account": "registrations_account",
    "AMS Subscriber_Account": "ams_subscriber_account",
    "AMS Transactions_Account": "ams_transactions_account",
    "AMS Updates_Account": "ams_updates_account",
    "iTunes Match_Account": "itunes_match_account",
    "iDMS Signons_Account": "idms_signons_account",
    "My AppleID and iForgot_Account": "my_appleid_account",
    "Game Center_Account": "game_center_account",
    "Account Key": "account_key",
    "GCRM_Device": "gcrm_device",
    "Registrations_Device": "registrations_device",
    "AMS Subscriber_Device": "ams_subscriber_device",
    "Device Key": "device_key",
}


def get_table_for_sheet(sheet_name: str) -> str | None:
    """Retorna o nome da tabela SQLite para a aba, ou None se não mapeada."""
    return SHEET_TO_TABLE.get(sheet_name.strip())


def is_data_file(filename: str) -> bool:
    """True se o arquivo for um modelo de dados (APPLE_CONFIDENTIAL) e não um Data Guide."""
    # Ignorar arquivos temporários/bloqueio do Excel (ex.: "~$APL000001_APPLE_CONFIDENTIAL.xlsx")
    if filename.startswith("~$"):
        return False
    if not CONFIDENTIAL_PATTERN.search(filename):
        return False
    if EXCLUDE_DATA_GUIDE.search(filename):
        return False
    return True
