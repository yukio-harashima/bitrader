import time
import threading
import logging
from datetime import datetime
from ConfigManager import ConfigManager
from MarketDataManager import MarketDataManager
from TradeLogic import TradeLogic

class TradeScheduler:
    def __init__(self):
        self.config = ConfigManager.get_config()
        self.trade_interval = self.config["trade_settings"]["trade_interval_minutes"] * 60  # 秒単位に変換
        self.is_running = False
        self.lock = threading.Lock()
        self.logger = logging.getLogger("TradeScheduler")
        self.market_data_manager = MarketDataManager()
        self.trade_logic = TradeLogic()

    def start(self):
        """ 取引スケジュールを開始 """
        with self.lock:
            if self.is_running:
                self.logger.warning("TradeScheduler はすでに実行中です。")
                return
            self.is_running = True
            self.logger.info("TradeScheduler を開始します。")
            self._schedule_trade()

    def stop(self):
        """ 取引スケジュールを停止 """
        with self.lock:
            if not self.is_running:
                self.logger.warning("TradeScheduler はすでに停止しています。")
                return
            self.is_running = False
            self.logger.info("TradeScheduler を停止しました。")

    def restart(self):
        """ 取引スケジュールを再起動 """
        self.stop()
        time.sleep(2)  # 少し待機してから再開
        self.start()

    def _schedule_trade(self):
        """ 取引をスケジュールする内部メソッド """
        while self.is_running:
            start_time = datetime.now()
            self.execute_trade()
            end_time = datetime.now()

            elapsed_time = (end_time - start_time).total_seconds()
            remaining_time = max(0, self.trade_interval - elapsed_time)

            if remaining_time > 0:
                self.logger.info(f"次の取引まで {remaining_time:.2f} 秒待機します。")
                time.sleep(remaining_time)

    def execute_trade(self):
        """ 取引を実行する """
        self.logger.info("市場データを取得します...")
        market_data = self.market_data_manager.get_market_data()

        if not market_data:
            self.logger.error("市場データの取得に失敗しました。")
            return

        self.logger.info("取引ロジックを実行します...")
        trade_result = self.trade_logic.execute_trade(market_data)

        if trade_result:
            self.logger.info("取引が成功しました。")
        else:
            self.logger.info("取引の実行条件が満たされませんでした。")

if __name__ == "__main__":
    scheduler = TradeScheduler()
    scheduler.start()
