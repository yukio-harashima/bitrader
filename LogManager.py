import logging
import os
import json
import smtplib
from email.mime.text import MIMEText
from logging.handlers import RotatingFileHandler

class LogManager:
    """システムのログを管理するクラス"""

    def __init__(self, config_path="config.json"):
        """
        LogManagerの初期化
        :param config_path: 設定ファイルのパス
        """
        self.config = self._load_config(config_path)
        self.log_level = self._get_log_level(self.config.get("log_level", "INFO"))
        self.log_file = self.config.get("log_file", "logs/system.log")
        self.max_log_size = self.config.get("max_log_size", 5 * 1024 * 1024)  # 5MB
        self.backup_count = self.config.get("backup_count", 3)  # 最大3ファイル保持
        self.logger = self._setup_logger()
        self.email_settings = self.config.get("email_settings", {})

    def _load_config(self, config_path):
        """設定ファイルを読み込む"""
        if os.path.exists(config_path):
            with open(config_path, "r", encoding="utf-8") as f:
                return json.load(f)
        else:
            return {}

    def _get_log_level(self, level_str):
        """ログレベルを文字列から取得"""
        level_map = {
            "DEBUG": logging.DEBUG,
            "INFO": logging.INFO,
            "WARNING": logging.WARNING,
            "ERROR": logging.ERROR,
            "CRITICAL": logging.CRITICAL
        }
        return level_map.get(level_str.upper(), logging.INFO)

    def _setup_logger(self):
        """ロガーの設定"""
        logger = logging.getLogger("TradingSystem")
        logger.setLevel(self.log_level)
        logger.propagate = False  

        console_handler = logging.StreamHandler()
        console_handler.setLevel(self.log_level)
        console_formatter = logging.Formatter("[%(asctime)s] [%(levelname)s] [%(module)s] [%(funcName)s] %(message)s")
        console_handler.setFormatter(console_formatter)

        os.makedirs(os.path.dirname(self.log_file), exist_ok=True)
        file_handler = RotatingFileHandler(self.log_file, maxBytes=self.max_log_size, backupCount=self.backup_count)
        file_handler.setLevel(self.log_level)
        file_handler.setFormatter(console_formatter)

        logger.addHandler(console_handler)
        logger.addHandler(file_handler)

        logger.addHandler(self._setup_email_handler())  # メール通知ハンドラーを追加

        return logger

    def _setup_email_handler(self):
        """エラーログをメールで送信するハンドラー"""
        email_handler = logging.StreamHandler()
        email_handler.setLevel(logging.ERROR)
        email_handler.setFormatter(logging.Formatter("[%(asctime)s] [%(levelname)s] %(message)s"))
        email_handler.emit = self._send_email
        return email_handler

    def _send_email(self, record):
        """エラーメールを送信"""
        if not self.email_settings:
            return  

        subject = f"TradingSystem Error: {record.levelname}"
        body = f"Time: {record.asctime}\nLevel: {record.levelname}\nMessage: {record.msg}"
        msg = MIMEText(body)
        msg["Subject"] = subject
        msg["From"] = self.email_settings["from"]
        msg["To"] = self.email_settings["to"]

        try:
            with smtplib.SMTP(self.email_settings["smtp_server"], self.email_settings["smtp_port"]) as server:
                server.starttls()
                server.login(self.email_settings["username"], self.email_settings["password"])
                server.sendmail(self.email_settings["from"], [self.email_settings["to"]], msg.as_string())
        except Exception as e:
            print(f"Failed to send email: {e}")

    def get_logger(self):
        """ロガーを取得"""
        return self.logger
