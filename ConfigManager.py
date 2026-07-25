import json
import os

class ConfigValidator:
    REQUIRED_KEYS = {
        "trade_settings.trade_interval_minutes": (int, 1, 1440),  # 1分〜24時間（1440分）
        "trade_settings.min_trade_amount_btc": (float, 0.001, 10.0),  # 最小取引量
        "trade_settings.max_trade_amount_btc": (float, 0.001, 10.0),  # 最大取引量
        "trade_settings.min_profit_margin": (float, 0.001, 0.05),  # 最小利益幅（0.1%〜5%）
        "trade_settings.order_distribution.buy": (list, 4),  # 買い注文の割合（4要素）
        "trade_settings.order_distribution.sell": (list, 4),  # 売り注文の割合（4要素）
        
        "risk_management.max_funds_ratio": (float, 0, 1),  # 総資金の最大使用割合（0〜100%）
        "risk_management.short_term_funds_ratio": (float, 0, 1),  # 短期取引の資金割合
        "risk_management.supplement_funds_ratio": (float, 0, 1),  # 補足資金割合
        "risk_management.supplement_fund_strategy.emergency_buy_ratio": (float, 0, 1),  # 急落時の補足資金
        "risk_management.supplement_fund_strategy.long_term_reserve_ratio": (float, 0, 1),  # 長期保有割合
        "risk_management.price_drop_trigger": (float, 0, 0.2),  # 急落判断トリガー（0%〜20%）

        "system_settings.background_execution": (bool,),  # バックグラウンド実行設定
        "system_settings.log_level": (str, ["DEBUG", "INFO", "WARNING", "ERROR"]),  # ログレベル
    }

    @staticmethod
    def get_nested_value(config, key):
        """ ネストされたキーを `config` から取得 """
        keys = key.split(".")
        value = config
        for k in keys:
            if isinstance(value, dict) and k in value:
                value = value[k]
            else:
                return None
        return value

    @staticmethod
    def validate(config_path="config.json"):
        if not os.path.exists(config_path):
            print("[ERROR] config.json が見つかりません。")
            return False

        with open(config_path, "r", encoding="utf-8") as f:
            try:
                config = json.load(f)
            except json.JSONDecodeError:
                print("[ERROR] JSON形式が不正です。")
                return False

        # 必須キーのチェック
        for key, (expected_type, *rules) in ConfigValidator.REQUIRED_KEYS.items():
            value = ConfigValidator.get_nested_value(config, key)
            if value is None:
                print(f"[ERROR] 必須キー '{key}' が欠落しています。")
                return False
            
            if isinstance(expected_type, tuple):  # 文字列のリストチェック
                if value not in expected_type[1]:
                    print(f"[ERROR] '{key}' の値 '{value}' が無効です。候補: {expected_type[1]}")
                    return False
            elif expected_type == list:
                if not isinstance(value, list) or len(value) != rules[0]:
                    print(f"[ERROR] '{key}' は {rules[0]} 要素のリストである必要があります。")
                    return False
            else:
                if not isinstance(value, expected_type):
                    print(f"[ERROR] '{key}' は {expected_type.__name__} 型である必要があります。")
                    return False
                if len(rules) == 2 and not (rules[0] <= value <= rules[1]):
                    print(f"[ERROR] '{key}' の値 {value} は範囲外です（{rules[0]} 〜 {rules[1]}）。")
                    return False

        # 整合性チェック
        short_term_funds = ConfigValidator.get_nested_value(config, "risk_management.short_term_funds_ratio")
        supplement_funds = ConfigValidator.get_nested_value(config, "risk_management.supplement_funds_ratio")
        max_funds = ConfigValidator.get_nested_value(config, "risk_management.max_funds_ratio")
        if short_term_funds + supplement_funds > max_funds:
            print(f"[ERROR] 短期取引資金割合 ({short_term_funds}) + 補足資金割合 ({supplement_funds}) が最大使用割合 ({max_funds}) を超えています。")
            return False

        emergency_ratio = ConfigValidator.get_nested_value(config, "risk_management.supplement_fund_strategy.emergency_buy_ratio")
        long_term_ratio = ConfigValidator.get_nested_value(config, "risk_management.supplement_fund_strategy.long_term_reserve_ratio")
        if emergency_ratio + long_term_ratio > 1.0:
            print(f"[ERROR] 補足資金戦略の割合が100%（1.0）を超えています（{emergency_ratio + long_term_ratio}）。")
            return False

        buy_distribution = ConfigValidator.get_nested_value(config, "trade_settings.order_distribution.buy")
        sell_distribution = ConfigValidator.get_nested_value(config, "trade_settings.order_distribution.sell")
        if sum(buy_distribution) != 1.0:
            print(f"[ERROR] 買い注文の割合の合計が 1.0 ではありません（{sum(buy_distribution)}）。")
            return False
        if sum(sell_distribution) != 1.0:
            print(f"[ERROR] 売り注文の割合の合計が 1.0 ではありません（{sum(sell_distribution)}）。")
            return False

        print("[INFO] 設定ファイルの整合性チェックが完了しました。問題ありません。")
        return True

if __name__ == "__main__":
    ConfigValidator.validate()
