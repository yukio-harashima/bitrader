import smtplib
import ssl
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from ConfigManager import ConfigManager
from LogManager import LogManager

class NotificationManager:
    def __init__(self):
        """コンフィグ情報を取得し、メール送信用の設定を初期化"""
        self.config = ConfigManager().get_config("notification")
        self.smtp_server = self.config["smtp_server"]
        self.smtp_port = self.config["smtp_port"]
        self.sender_email = self.config["sender_email"]
        self.sender_password = self.config["sender_password"]
        self.recipient_email = self.config["recipient_email"]
        self.log_manager = LogManager()

    def send_email(self, subject, body):
        """メールを送信し、ログに記録"""
        try:
            msg = MIMEMultipart()
            msg["From"] = self.sender_email
            msg["To"] = self.recipient_email
            msg["Subject"] = subject
            msg.attach(MIMEText(body, "plain"))

            # SMTPサーバーへ接続し、メールを送信
            context = ssl.create_default_context()
            with smtplib.SMTP_SSL(self.smtp_server, self.smtp_port, context=context) as server:
                server.login(self.sender_email, self.sender_password)
                server.sendmail(self.sender_email, self.recipient_email, msg.as_string())

            self.log_manager.log("INFO", f"メール送信成功: {subject}")
        except Exception as e:
            self.log_manager.log("ERROR", f"メール送信失敗: {e}")

    def send_trade_notification(self, trade_data):
        """取引関連の通知を送信"""
        subject = "【取引通知】注文の状況"
        body = f"取引の詳細: \n{trade_data}"
        self.send_email(subject, body)

    def send_critical_alert(self, error_message):
        """重大エラーを通知"""
        subject = "【警告】重大エラー発生"
        body = f"エラーメッセージ: \n{error_message}"
        self.send_email(subject, body)

