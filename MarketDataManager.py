import requests
import time
import json
import threading

class MarketDataManager:
    def __init__(self, api_url, update_interval=10, max_retries=3, retry_delay=2):
        """
        :param api_url: 取引所APIのエンドポイントURL
        :param update_interval: 市場データを更新する間隔（秒）
        :param max_retries: APIリクエストの最大リトライ回数
        :param retry_delay: リトライ間隔（秒）
        """
        self.api_url = api_url
        self.update_interval = update_interval
        self.max_retries = max_retries
        self.retry_delay = retry_delay

        self.market_data = None  # 最新の市場データ
        self.last_updated = 0  # 最終更新時刻（Unixタイム）

        self.lock = threading.Lock()
        self.running = False

    def fetch_market_data(self):
        """
        取引所APIから市場データを取得する。
        :return: 成功時は取得したデータ（辞書型）、失敗時は None
        """
        for attempt in range(self.max_retries):
            try:
                response = requests.get(self.api_url, timeout=5)
                if response.status_code == 200:
                    return response.json()  # JSONデータをパースして返す
                else:
                    print(f"[WARNING] APIリクエスト失敗 (ステータスコード: {response.status_code})")
            except requests.RequestException as e:
                print(f"[ERROR] APIリクエストエラー: {e}")

            if attempt < self.max_retries - 1:
                time.sleep(self.retry_delay)  # リトライ前に待機

        print("[ERROR] 市場データの取得に失敗しました。")
        return None

    def update_market_data(self):
        """
        市場データを更新し、キャッシュする。
        """
        new_data = self.fetch_market_data()
        if new_data:
            with self.lock:
                self.market_data = new_data
                self.last_updated = time.time()
                print(f"[INFO] 市場データ更新: {self.market_data}")

    def get_market_data(self):
        """
        最新の市場データを提供する。
        :return: 最新の市場データ（辞書型）
        """
        with self.lock:
            return self.market_data

    def start_auto_update(self):
        """
        市場データの自動更新を開始する。
        """
        if self.running:
            return

        self.running = True
        thread = threading.Thread(target=self._auto_update_loop, daemon=True)
        thread.start()

    def _auto_update_loop(self):
        """
        自動更新ループ（バックグラウンドスレッドで動作）。
        """
        while self.running:
            self.update_market_data()
            time.sleep(self.update_interval)

    def stop_auto_update(self):
        """
        市場データの自動更新を停止する。
        """
        self.running = False

# 動作確認用
if __name__ == "__main__":
    api_endpoint = "https://api.exchange.com/market_data"  # 仮のAPIエンドポイント
    market_manager = MarketDataManager(api_endpoint, update_interval=10)
    
    # 自動更新を開始
    market_manager.start_auto_update()
    
    # 30秒間データを取得し続ける
    for _ in range(3):
        time.sleep(10)
        print("取得した市場データ:", market_manager.get_market_data())

    # 自動更新を停止
    market_manager.stop_auto_update()
