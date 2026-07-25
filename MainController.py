import time
import traceback
from ConfigManager import ConfigManager
from TradeScheduler import TradeScheduler
from MarketDataManager import MarketDataManager
from TradeLogic import TradeLogic
from TradeExecutor import TradeExecutor
from LogManager import LogManager
from ErrorHandler import ErrorHandler
from NotificationManager import NotificationManager

class MainController:
    def __init__(self):
        """ システムの初期化処理 """
        self.config = ConfigManager("config.json")
        self.logger = LogManager()
        self.error_handler = ErrorHandler(self.logger)
        self.notifier = NotificationManager(self.config)

        # APIキーを取得
        self.api_key = self.config.get("api_key")
        self.api_secret = self.config.get("api_secret")

        # 各モジュールの初期化
        self.trade_scheduler = TradeScheduler(self.config)
        self.market_data_manager = MarketDataManager(self.api_key, self.api_secret)
        self.trade_logic = TradeLogic(self.config)
        self.trade_executor = TradeExecutor(self.api_key, self.api_secret, self.logger)

        self.logger.info("MainController initialized successfully.")

    def run(self):
        """ メインの取引実行ループ """
        self.logger.info("Trading system started.")
        try:
            while True:
                next_trade_time = self.trade_scheduler.get_next_trade_time()
                current_time = time.time()

                if current_time >= next_trade_time:
                    self.execute_trade()

                time.sleep(1)  # CPU負荷を軽減するための短いスリープ
        except KeyboardInterrupt:
            self.logger.warning("System interrupted manually.")
        except Exception as e:
            self.handle_error("Unexpected error in main loop", e)
        finally:
            self.shutdown()

    def execute_trade(self):
        """ 取引の実行 """
        try:
            # 市場データの取得
            market_data = self.market_data_manager.get_market_data()
            if market_data is None:
                self.logger.warning("Market data retrieval failed. Skipping trade.")
                return

            # 取引ロジックの判定
            trade_decision = self.trade_logic.analyze_market(market_data)
            if trade_decision is None:
                self.logger.info("No trade decision made. Waiting for next cycle.")
                return

            # 注文の実行
            order_id = self.trade_executor.execute_trade(trade_decision)
            if order_id:
                self.logger.info(f"Trade executed successfully. Order ID: {order_id}")
                self.trade_scheduler.record_trade_success()
            else:
                self.logger.warning("Trade execution failed.")
                self.trade_scheduler.record_trade_failure()

        except Exception as e:
            self.handle_error("Error during trade execution", e)

    def handle_error(self, context, exception):
        """ エラーハンドリングと通知 """
        error_message = f"{context}: {str(exception)}"
        self.logger.error(error_message)
        self.error_handler.log_error(error_message)

        # 重大なエラーの場合、管理者に通知
        if isinstance(exception, ConnectionError):
            self.notifier.send_alert(f"Critical: {error_message}")

        # トレードスケジューラに取引失敗を通知
        self.trade_scheduler.record_trade_failure()

    def shutdown(self):
        """ システム終了処理 """
        self.logger.info("Shutting down trading system...")
        
        # 未約定注文のキャンセル
        try:
            self.trade_executor.cancel_all_orders()
        except Exception as e:
            self.handle_error("Error during order cancellation", e)

        self.logger.info("System shutdown complete.")

if __name__ == "__main__":
    controller = MainController()
    controller.run()
