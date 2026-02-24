# Author: Matheus C. Pestana
# DDL e path do banco SQLite para o projeto Yabloko.

import os
import sqlite3

# Caminho padrão do banco (sobrescrito por YABLOKO_DB_PATH no .env)
DEFAULT_DB_PATH = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "data",
    "yabloko.db",
)


def get_db_path() -> str:
    path = os.environ.get("YABLOKO_DB_PATH", DEFAULT_DB_PATH)
    dirname = os.path.dirname(path)
    if dirname and not os.path.isdir(dirname):
        os.makedirs(dirname, exist_ok=True)
    return path


def _exec_script(conn: sqlite3.Connection, sql: str) -> None:
    conn.executescript(sql)


def ensure_schema(conn: sqlite3.Connection) -> None:
    """Cria todas as tabelas e índices se não existirem."""
    _exec_script(
        conn,
        """
        CREATE TABLE IF NOT EXISTS ingestion_log (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            file_path TEXT NOT NULL,
            model_type TEXT NOT NULL,
            ingested_at TEXT NOT NULL DEFAULT (datetime('now'))
        );

        CREATE TABLE IF NOT EXISTS gcrm_account (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            source_file TEXT NOT NULL,
            source_model TEXT NOT NULL,
            serial_number TEXT,
            marketing_part_number TEXT,
            imei_number TEXT,
            imei_number2 TEXT,
            meid TEXT,
            purchase_date TEXT,
            product_description TEXT,
            customer_name TEXT,
            contact_name TEXT,
            company_name TEXT,
            dsid TEXT,
            apple_logon_id TEXT,
            email_address TEXT,
            phone_number TEXT,
            street_address TEXT,
            city TEXT,
            state TEXT,
            country TEXT,
            postal_code TEXT,
            role TEXT
        );
        CREATE INDEX IF NOT EXISTS idx_gcrm_account_dsid ON gcrm_account(dsid);
        CREATE INDEX IF NOT EXISTS idx_gcrm_account_serial ON gcrm_account(serial_number);
        CREATE INDEX IF NOT EXISTS idx_gcrm_account_email ON gcrm_account(email_address);

        CREATE TABLE IF NOT EXISTS registrations_account (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            source_file TEXT NOT NULL,
            source_model TEXT NOT NULL,
            serial_number TEXT,
            ethernet_address TEXT,
            imei_number TEXT,
            imei_number2 TEXT,
            date_activation_unbrick TEXT,
            date_reg_received TEXT,
            registration_source TEXT,
            product_description TEXT,
            part_number TEXT,
            purchase_date TEXT,
            ds_id TEXT,
            purchase_location TEXT,
            first_name TEXT,
            last_name TEXT,
            email_address TEXT,
            name_prefix TEXT,
            middle_name TEXT,
            company_name TEXT,
            business_title TEXT,
            mail_address1 TEXT,
            mail_address2 TEXT,
            mail_address3 TEXT,
            mail_city TEXT,
            mail_state_province TEXT,
            mail_region TEXT,
            mail_postal TEXT,
            mail_postal_zip4 TEXT,
            phone_country_code TEXT,
            home_phone_country_cd TEXT,
            home_phone_area_cd TEXT,
            home_phone_nr TEXT,
            business_phone_country_cd TEXT,
            business_phone_area_cd TEXT,
            business_phone_nr TEXT,
            business_phone_extension_nr TEXT,
            mobile_phone_country_cd TEXT,
            mobile_phone_area_cd TEXT,
            mobile_phone_nr TEXT,
            fax_phone_country_cd TEXT,
            fax_phone_area_cd TEXT,
            fax_phone_nr TEXT
        );
        CREATE INDEX IF NOT EXISTS idx_reg_account_ds_id ON registrations_account(ds_id);
        CREATE INDEX IF NOT EXISTS idx_reg_account_serial ON registrations_account(serial_number);

        CREATE TABLE IF NOT EXISTS ams_subscriber_account (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            source_file TEXT NOT NULL,
            source_model TEXT NOT NULL,
            person_id TEXT,
            signup_ts TEXT,
            email_addr_txt TEXT,
            first_name TEXT,
            last_name TEXT,
            street_1_name TEXT,
            street_2_name TEXT,
            street_3_name TEXT,
            city_name TEXT,
            state_name TEXT,
            postal_cd TEXT,
            country_cd TEXT,
            area_cd TEXT,
            phone_nr TEXT,
            credit_card_name TEXT,
            billing_profile_create_ts TEXT,
            billing_profile_create_ip TEXT
        );
        CREATE INDEX IF NOT EXISTS idx_ams_sub_account_person ON ams_subscriber_account(person_id);
        CREATE INDEX IF NOT EXISTS idx_ams_sub_account_email ON ams_subscriber_account(email_addr_txt);

        CREATE TABLE IF NOT EXISTS ams_transactions_account (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            source_file TEXT NOT NULL,
            source_model TEXT NOT NULL,
            purch_line_item_id TEXT,
            global_unique_id TEXT,
            web_order_id TEXT,
            store_front_name TEXT,
            create_ts TEXT,
            email_addr_txt TEXT,
            first_name TEXT,
            last_name TEXT,
            street_1_name TEXT,
            street_2_name TEXT,
            street_3_name TEXT,
            city_name TEXT,
            state_name TEXT,
            postal_cd TEXT,
            country_cd TEXT,
            area_cd TEXT,
            phone_nr TEXT,
            credit_card_name TEXT,
            ip_addr_txt TEXT,
            person_id TEXT,
            signup_ts TEXT,
            adam_id TEXT,
            parent_adam_id TEXT,
            actl_price_amt TEXT,
            cust_currency_cd TEXT,
            provider_name TEXT,
            content_group TEXT,
            artist_name TEXT,
            content_name TEXT,
            platform_name TEXT,
            platform_version_nr TEXT,
            client_version_nr TEXT,
            card_last_four TEXT,
            card_expiration TEXT,
            card_type TEXT,
            card_bank_name TEXT,
            card_issuer_country TEXT,
            app_adam_id TEXT,
            estimated_total_amt TEXT,
            purchase_gift_card TEXT
        );
        CREATE INDEX IF NOT EXISTS idx_ams_tx_person ON ams_transactions_account(person_id);
        CREATE INDEX IF NOT EXISTS idx_ams_tx_guid ON ams_transactions_account(global_unique_id);
        CREATE INDEX IF NOT EXISTS idx_ams_tx_create_ts ON ams_transactions_account(create_ts);
        CREATE INDEX IF NOT EXISTS idx_ams_tx_ip ON ams_transactions_account(ip_addr_txt);

        CREATE TABLE IF NOT EXISTS ams_updates_account (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            source_file TEXT NOT NULL,
            source_model TEXT NOT NULL,
            purch_line_item_id TEXT,
            global_unique_id TEXT,
            device_version_nr TEXT,
            store_front_name TEXT,
            create_ts TEXT,
            email_addr_txt TEXT,
            first_name TEXT,
            last_name TEXT,
            street_1_name TEXT,
            street_2_name TEXT,
            street_3_name TEXT,
            city_name TEXT,
            state_name TEXT,
            postal_cd TEXT,
            country_cd TEXT,
            area_cd TEXT,
            phone_nr TEXT,
            ip_addr_txt TEXT,
            person_id TEXT,
            client_name TEXT,
            asset_flavor_desc TEXT,
            adam_id TEXT,
            content_name TEXT,
            platform_name TEXT,
            platform_version_nr TEXT,
            client_version_nr TEXT
        );
        CREATE INDEX IF NOT EXISTS idx_ams_upd_person ON ams_updates_account(person_id);
        CREATE INDEX IF NOT EXISTS idx_ams_upd_create_ts ON ams_updates_account(create_ts);

        CREATE TABLE IF NOT EXISTS itunes_match_account (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            source_file TEXT NOT NULL,
            source_model TEXT NOT NULL,
            global_unique_id TEXT,
            device_version_nr TEXT,
            store_front_name TEXT,
            create_ts TEXT,
            email_addr_txt TEXT,
            first_name TEXT,
            last_name TEXT,
            ip_addr_txt TEXT,
            person_id TEXT,
            client_name TEXT,
            asset_flavor_desc TEXT,
            content_name TEXT,
            platform_name TEXT,
            platform_version_nr TEXT,
            client_version_nr TEXT
        );
        CREATE INDEX IF NOT EXISTS idx_itunes_person ON itunes_match_account(person_id);

        CREATE TABLE IF NOT EXISTS idms_signons_account (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            source_file TEXT NOT NULL,
            source_model TEXT NOT NULL,
            signon_ts TEXT,
            person_id TEXT,
            app_name TEXT,
            signup_ts TEXT,
            failed_signon_ind TEXT,
            customer_name TEXT,
            email_addr_txt TEXT,
            street_address TEXT,
            city TEXT,
            state TEXT,
            postal_cd TEXT,
            country TEXT,
            phone_nr TEXT,
            login_machine_ip_addr_txt TEXT,
            login_machine_guid_nr TEXT,
            login_store_front_name TEXT
        );
        CREATE INDEX IF NOT EXISTS idx_idms_person ON idms_signons_account(person_id);
        CREATE INDEX IF NOT EXISTS idx_idms_signon_ts ON idms_signons_account(signon_ts);
        CREATE INDEX IF NOT EXISTS idx_idms_failed ON idms_signons_account(failed_signon_ind);
        CREATE INDEX IF NOT EXISTS idx_idms_ip ON idms_signons_account(login_machine_ip_addr_txt);

        CREATE TABLE IF NOT EXISTS my_appleid_account (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            source_file TEXT NOT NULL,
            source_model TEXT NOT NULL,
            activity_ts TEXT,
            ac_name TEXT,
            error_cd_desc TEXT,
            app_id TEXT,
            app_name TEXT,
            person_id TEXT,
            client_ip_nr TEXT,
            apple_credential_id TEXT,
            device_info_desc TEXT,
            lang_id TEXT,
            timezone_cd TEXT
        );
        CREATE INDEX IF NOT EXISTS idx_appleid_person ON my_appleid_account(person_id);
        CREATE INDEX IF NOT EXISTS idx_appleid_activity_ts ON my_appleid_account(activity_ts);

        CREATE TABLE IF NOT EXISTS game_center_account (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            source_file TEXT NOT NULL,
            source_model TEXT NOT NULL,
            unique_device_id TEXT,
            create_ts TEXT,
            session_length_secs TEXT,
            email_addr_txt TEXT,
            first_name TEXT,
            last_name TEXT,
            street_1_name TEXT,
            street_2_name TEXT,
            street_3_name TEXT,
            city_name TEXT,
            state_name TEXT,
            postal_cd TEXT,
            country_cd TEXT,
            area_cd TEXT,
            phone_nr TEXT,
            ip_address_txt TEXT,
            person_id TEXT,
            adam_id TEXT,
            content_name TEXT,
            device_type_name TEXT,
            device_os_version_nr TEXT
        );
        CREATE INDEX IF NOT EXISTS idx_gc_person ON game_center_account(person_id);
        CREATE INDEX IF NOT EXISTS idx_gc_create_ts ON game_center_account(create_ts);

        CREATE TABLE IF NOT EXISTS account_key (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            source_file TEXT NOT NULL,
            source_model TEXT NOT NULL,
            person_id TEXT,
            dsid TEXT
        );
        CREATE INDEX IF NOT EXISTS idx_account_key_dsid ON account_key(dsid);

        -- Cadastro (por dispositivo)
        CREATE TABLE IF NOT EXISTS gcrm_device (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            source_file TEXT NOT NULL,
            source_model TEXT NOT NULL,
            description TEXT,
            serial_number TEXT,
            purchase_date TEXT,
            product_description TEXT,
            marketing_part_number TEXT,
            imei_number TEXT,
            imei_number2 TEXT,
            meid TEXT,
            mac_address TEXT,
            bluetooth_macaddress TEXT,
            company_name TEXT,
            customer_name TEXT,
            contact_name TEXT,
            dsid TEXT,
            apple_logon_id TEXT,
            email_address TEXT,
            phone_number TEXT,
            street_address TEXT,
            city TEXT,
            state TEXT,
            country TEXT,
            postal_code TEXT,
            role TEXT
        );
        CREATE INDEX IF NOT EXISTS idx_gcrm_device_serial ON gcrm_device(serial_number);
        CREATE INDEX IF NOT EXISTS idx_gcrm_device_dsid ON gcrm_device(dsid);
        CREATE INDEX IF NOT EXISTS idx_gcrm_device_imei ON gcrm_device(imei_number);

        CREATE TABLE IF NOT EXISTS registrations_device (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            source_file TEXT NOT NULL,
            source_model TEXT NOT NULL,
            serial_number TEXT,
            ethernet_address TEXT,
            imei_number TEXT,
            imei_number2 TEXT,
            date_activation_unbrick TEXT,
            date_reg_received TEXT,
            registration_source TEXT,
            product_description TEXT,
            part_number TEXT,
            purchase_date TEXT,
            ds_id TEXT,
            purchase_location TEXT,
            first_name TEXT,
            last_name TEXT,
            email_address TEXT,
            name_prefix TEXT,
            middle_name TEXT,
            company_name TEXT,
            business_title TEXT,
            mail_address1 TEXT,
            mail_address2 TEXT,
            mail_address3 TEXT,
            mail_city TEXT,
            mail_state_province TEXT,
            mail_region TEXT,
            mail_postal TEXT,
            mail_postal_zip4 TEXT,
            phone_country_code TEXT,
            home_phone_country_cd TEXT,
            home_phone_area_cd TEXT,
            home_phone_nr TEXT,
            business_phone_country_cd TEXT,
            business_phone_area_cd TEXT,
            business_phone_nr TEXT,
            business_phone_extension_nr TEXT,
            mobile_phone_country_cd TEXT,
            mobile_phone_area_cd TEXT,
            mobile_phone_nr TEXT,
            fax_phone_country_cd TEXT,
            fax_phone_area_cd TEXT,
            fax_phone_nr TEXT
        );
        CREATE INDEX IF NOT EXISTS idx_reg_device_serial ON registrations_device(serial_number);
        CREATE INDEX IF NOT EXISTS idx_reg_device_ds_id ON registrations_device(ds_id);

        CREATE TABLE IF NOT EXISTS ams_subscriber_device (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            source_file TEXT NOT NULL,
            source_model TEXT NOT NULL,
            guid_name TEXT,
            person_id TEXT,
            signup_ts TEXT,
            email_addr_txt TEXT,
            first_name TEXT,
            last_name TEXT,
            street_1_name TEXT,
            street_2_name TEXT,
            street_3_name TEXT,
            city_name TEXT,
            state_name TEXT,
            postal_cd TEXT,
            country_cd TEXT,
            area_cd TEXT,
            phone_nr TEXT,
            credit_card_name TEXT,
            billing_profile_create_ts TEXT
        );
        CREATE INDEX IF NOT EXISTS idx_ams_sub_device_guid ON ams_subscriber_device(guid_name);
        CREATE INDEX IF NOT EXISTS idx_ams_sub_device_person ON ams_subscriber_device(person_id);

        CREATE TABLE IF NOT EXISTS device_key (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            source_file TEXT NOT NULL,
            source_model TEXT NOT NULL,
            serial_nr TEXT,
            imei TEXT,
            guid TEXT
        );
        CREATE INDEX IF NOT EXISTS idx_device_key_serial ON device_key(serial_nr);
        CREATE INDEX IF NOT EXISTS idx_device_key_imei ON device_key(imei);
        CREATE INDEX IF NOT EXISTS idx_device_key_guid ON device_key(guid);

        -- Geolocalização de IPs (GeoLite2) calculada na ingestão
        CREATE TABLE IF NOT EXISTS ip_geo (
            ip TEXT PRIMARY KEY,
            country TEXT,
            continent TEXT,
            timezone TEXT,
            lat REAL,
            lon REAL
        );
        """,
    )
