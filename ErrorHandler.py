import time
import logging
from functools import wraps
from LogManager import LogManager

class ErrorHandler:
    """システム全体のエラーハンドリングを管理するクラス"""

    def __init__(self, log_manager: LogManager):
        """
        ErrorHandler の初期化
        :param log_manager: ログ管理クラスのインスタンス
        """
        self.logger = log_manager.get_logger()

    def handle_exception(self, error: Exception, critical=False):
        """
        エラーハンドリングを行い、必要に応じてログと通知を行う。
        :param error: 発生した例外
        :param critical: True の場合、致命的なエラーとして扱い通知を行う
        """
        error_message = f"{type(error).__name__}: {error}"
        
        if critical:
            self.logger.critical(error_message)
        else:
            self.logger.error(error_message)

    def retry_with_backoff(self, max_retries=5, base_delay=1, max_delay=60):
        """
        指数バックオフ方式のリトライデコレーター
        :param max_retries: 最大リトライ回数
        :param base_delay: 初回リトライの遅延時間（秒）
        :param max_delay: 最大遅延時間（秒）
        """
        def decorator(func):
            @wraps(func)
            def wrapper(*args, **kwargs):
                retries = 0
                delay = base_delay
                
                while retries < max_retries:
                    try:
                        return func(*args, **kwargs)  # 関数を実行
                    except Exception as e:
                        self.handle_exception(e, critical=(retries == max_retries - 1))

                        if retries == max_retries - 1:
                            self.logger.error(f"最大リトライ回数を超えました: {func.__name__}")
                            raise

                        time.sleep(delay)
                        delay = min(delay * 2, max_delay)  # 指数バックオフ
                        retries += 1

            return wrapper
        return decorator
