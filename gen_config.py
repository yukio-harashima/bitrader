import json
import os

CONFIG_FILE_PATH = "config.json"

# デフォルトの設定値（Step2の基本設計 2.2 に準拠）
DEFAULT_CONFIG = {
    "api_settings": {
        "api_key": "your_api_key_here",
        "api_secret": "your_api_secret_here"
    },
    "trade_settings": {
        "trade_interval_minutes": 20,  # 市場の状況をチェックする間隔（分）
        "min_trade_amount_btc": 0.001,  # 最小取引量（BTC）
        "max_trade_amount_btc": 0.05,  # 1回の取引で使用する最大BTC量
        "min_profit_margin": 0.003,  # 最小利益幅（0.3% = 0.003）
        "order_distribution": {
            "buy": [0.4, 0.3, 0.2, 0.1],  # 買い注文の割合
            "sell": [0.1, 0.2, 0.3, 0.4]  # 売り注文の割合
        }
    },
    "risk_management": {
        "max_funds_ratio": 0.8,  # 総資金の最大使用割合（80%）
        "short_term_funds_ratio": 0.5,  # 超短期取引用の資金割合（50%）
        "supplement_funds_ratio": 0.3,  # 急変動対応用の補足資金割合（30%）
        "supplement_fund_strategy": {
            "emergency_buy_ratio": 0.5,  # 急落時の補足資金使用割合（50%）
            "long_term_reserve_ratio": 0.5  # 長期用の補足資金（50%）
        },
        "price_drop_trigger": 0.02  # 急落判断トリガー（2%）
    },
    "system_settings": {
        "background_execution": True,  # バックグラウンド実行の有無
        "log_level": "INFO"  # ログの詳細レベル（DEBUG, INFO, WARNING, ERROR）
    }
}

def create_or_update_config():
    """ 設定ファイルを作成または更新する """
    if os.path.exists(CONFIG_FILE_PATH):
        print(f"設定ファイル '{CONFIG_FILE_PATH}' はすでに存在します。")
        
        # 既存の設定を読み込む
        with open(CONFIG_FILE_PATH, "r", encoding="utf-8") as file:
            existing_config = json.load(file)
            print("現在の設定:")
            print(json.dumps(existing_config, indent=4, ensure_ascii=False))

        # 更新するか確認
        while True:
            user_input = input("設定を更新しますか？ (yes/no): ").strip().lower()
            if user_input in ["yes", "y"]:
                with open(CONFIG_FILE_PATH, "w", encoding="utf-8") as file:
                    json.dump(DEFAULT_CONFIG, file, indent=4, ensure_ascii=False)
                print(f"設定ファイル '{CONFIG_FILE_PATH}' を更新しました。")
                break
            elif user_input in ["no", "n"]:
                print("設定の更新をキャンセルしました。")
                break
            else:
                print("無効な入力です。'yes' または 'no' を入力してください。")
    else:
        with open(CONFIG_FILE_PATH, "w", encoding="utf-8") as file:
            json.dump(DEFAULT_CONFIG, file, indent=4, ensure_ascii=False)
        print(f"新しい設定ファイル '{CONFIG_FILE_PATH}' を作成しました。")

if __name__ == "__main__":
    create_or_update_config()
