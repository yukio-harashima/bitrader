import time
import logging
import requests
from typing import Dict, Any, Optional, List
from ConfigManager import ConfigManager
from TradeScheduler import TradeScheduler

class TradeExecutor:
    """
    TradeExecutor は、TradeLogic からの取引指示を受け取り、
    取引所APIを通じて注文を実行し、取引結果を管理するクラス。
    """

    def __init__(self, config: ConfigManager, scheduler: TradeScheduler):
        """
        :param config: 設定管理クラス（APIキー取得など）
        :param scheduler: 取引スケジューラー（成功/失敗を通知）
        """
        self.api_url = config.get("API_URL")
        self.api_key = config.get("API_KEY")
        self.api_secret = config.get("API_SECRET")
        self.scheduler = scheduler
        self.session = requests.Session()
        self.session.headers.update({
            "API-KEY": self.api_key,
            "API-SECRET": self.api_secret
        })
        logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

    def execute_trade(self, trade_data: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """
        取引所APIを通じて取引を実行する。
        
        :param trade_data: 取引情報（注文タイプ、数量、価格 など）
        :return: APIレスポンス（成功時）または None（失敗時）
        """
        endpoint = f"{self.api_url}/order"
        max_retries = 3
        retry_delay = 2  # 秒

        for attempt in range(max_retries):
            try:
                response = self.session.post(endpoint, json=trade_data)
                response_data = response.json()

                if response.status_code == 200 and response_data.get("success"):
                    order_id = response_data.get("order_id")
                    logging.info(f"注文成功: {response_data}")

                    # 注文が部分約定の場合の処理
                    if response_data.get("partial_fill"):
                        self.handle_partial_fill(order_id)

                    # 取引成功をスケジューラーに通知
                    self.scheduler.notify_trade_success(order_id)
                    return response_data
                
                else:
                    logging.warning(f"注文失敗 ({attempt + 1}/{max_retries}): {response_data}")
                    time.sleep(retry_delay)  # リトライ待機

            except requests.RequestException as e:
                logging.error(f"APIリクエストエラー ({attempt + 1}/{max_retries}): {e}")
                time.sleep(retry_delay)  # リトライ待機

        logging.error("最大リトライ回数を超過。取引失敗。")

        # 取引失敗をスケジューラーに通知
        self.scheduler.notify_trade_failure(trade_data)
        return None

    def handle_partial_fill(self, order_id: str):
        """
        部分約定時の対応
        :param order_id: 取引所からの注文ID
        """
        logging.info(f"部分約定のため、注文 {order_id} を監視")
        status = self.monitor_order_status(order_id)

        if status and status.get("remaining_size") > 0:
            elapsed_time = status.get("elapsed_time")
            
            # 一定時間経過後にキャンセル
            if elapsed_time > 600:  # 600秒（10分）を超えたらキャンセル
                self.cancel_order(order_id)
                logging.info(f"注文 {order_id} の未約定部分をキャンセル")

                # 約定した分のBTCを価格毎に傾斜配分して売り注文
                filled_amounts = status.get("filled_amounts", [])
                if filled_amounts:
                    self.execute_weighted_sell_orders(filled_amounts)

    def execute_weighted_sell_orders(self, filled_amounts: List[Dict[str, Any]]):
        """
        部分約定したBTCの売り注文を価格ごとに傾斜配分して実行
        
        :param filled_amounts: 約定したBTCのリスト（価格と数量）
        """
        total_btc = sum(item["amount"] for item in filled_amounts)
        if total_btc <= 0:
            logging.warning("約定BTCが0のため、売り注文は実行しない")
            return

        for item in filled_amounts:
            price = item["price"]
            amount = item["amount"]
            weight = amount / total_btc  # 価格ごとの割合を計算

            sell_order = {
                "order_type": "sell",
                "amount": amount * weight,
                "price": price * 1.02  # 2%の利益を考慮
            }
            self.execute_trade(sell_order)

    def monitor_order_status(self, order_id: str) -> Optional[Dict[str, Any]]:
        """
        指定された注文の状態を監視する。
        
        :param order_id: 監視する注文のID
        :return: 注文の最新ステータス（成功時）または None（失敗時）
        """
        endpoint = f"{self.api_url}/order/{order_id}/status"
        try:
            response = self.session.get(endpoint)
            response_data = response.json()
            
            if response.status_code == 200:
                logging.info(f"注文ステータス取得成功: {response_data}")
                return response_data

            else:
                logging.warning(f"注文ステータス取得失敗: {response_data}")
                return None

        except requests.RequestException as e:
            logging.error(f"APIリクエストエラー: {e}")
            return None

    def cancel_order(self, order_id: str) -> Optional[Dict[str, Any]]:
        """
        指定された注文をキャンセルする。

        :param order_id: キャンセルする注文のID
        :return: キャンセル結果のレスポンス（成功時）または None（失敗時）
        """
        endpoint = f"{self.api_url}/order/{order_id}/cancel"
        try:
            response = self.session.post(endpoint)
            response_data = response.json()

            if response.status_code == 200 and response_data.get("success"):
                logging.info(f"注文キャンセル成功: {response_data}")
                return response_data

            else:
                logging.warning(f"注文キャンセル失敗: {response_data}")
                return None

        except requests.RequestException as e:
            logging.error(f"APIリクエストエラー: {e}")
            return None
