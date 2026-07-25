import numpy as np
import pandas as pd
from typing import Dict, Optional, Tuple

class TradeLogic:
    def __init__(self, risk_tolerance: float = 0.02, moving_avg_short: int = 5, moving_avg_long: int = 20):
        """
        :param risk_tolerance: 1回の取引で許容する最大リスク割合 (例: 0.02 → 2%)
        :param moving_avg_short: 短期移動平均線の期間
        :param moving_avg_long: 長期移動平均線の期間
        """
        self.risk_tolerance = risk_tolerance
        self.moving_avg_short = moving_avg_short
        self.moving_avg_long = moving_avg_long

    def analyze_market(self, market_data: pd.DataFrame) -> str:
        """
        市場データを分析し、取引シグナル（"buy", "sell", "hold"）を決定する。
        
        :param market_data: 過去の市場データ（DataFrame形式）
        :return: 取引シグナル（"buy", "sell", "hold"）
        """
        if len(market_data) < self.moving_avg_long:
            return "hold"  # データ不足の場合は取引しない

        market_data["SMA_short"] = market_data["close"].rolling(window=self.moving_avg_short).mean()
        market_data["SMA_long"] = market_data["close"].rolling(window=self.moving_avg_long).mean()
        market_data["RSI"] = self.calculate_rsi(market_data["close"])

        latest_data = market_data.iloc[-1]

        # ゴールデンクロス（買いシグナル）
        if latest_data["SMA_short"] > latest_data["SMA_long"] and latest_data["RSI"] < 70:
            return "buy"

        # デッドクロス（売りシグナル）
        if latest_data["SMA_short"] < latest_data["SMA_long"] and latest_data["RSI"] > 30:
            return "sell"

        return "hold"

    def calculate_rsi(self, close_prices: pd.Series, period: int = 14) -> pd.Series:
        """
        RSI（相対力指数）を計算する。

        :param close_prices: 終値データのシリーズ
        :param period: RSIの計算期間（デフォルトは14日）
        :return: RSIの値（pandas.Series）
        """
        delta = close_prices.diff()
        gain = np.where(delta > 0, delta, 0)
        loss = np.where(delta < 0, -delta, 0)

        avg_gain = pd.Series(gain).rolling(window=period, min_periods=1).mean()
        avg_loss = pd.Series(loss).rolling(window=period, min_periods=1).mean()

        rs = avg_gain / (avg_loss + 1e-10)  # 0除算防止
        rsi = 100 - (100 / (1 + rs))

        return rsi

    def determine_trade_amount(self, balance: float, current_price: float, volatility: float) -> float:
        """
        取引量を決定する。

        :param balance: 現在の利用可能資金
        :param current_price: 現在の市場価格
        :param volatility: 市場のボラティリティ
        :return: 取引量
        """
        risk_amount = balance * self.risk_tolerance
        max_trade_size = risk_amount / current_price

        # ボラティリティが高い場合は取引量を減らす
        adjusted_trade_size = max_trade_size * (1 - min(volatility, 1))

        return max(0.01, adjusted_trade_size)  # 最小取引単位を0.01に設定

    def generate_order(self, signal: str, balance: float, market_data: pd.DataFrame) -> Optional[Dict]:
        """
        取引シグナルを基に、実際の注文情報を生成する。

        :param signal: "buy" または "sell" の取引シグナル
        :param balance: 現在の利用可能資金
        :param market_data: 最新の市場データ（DataFrame）
        :return: 注文情報（辞書形式）または None（取引なし）
        """
        if signal == "hold":
            return None

        current_price = market_data["close"].iloc[-1]
        volatility = market_data["close"].pct_change().std()  # 価格変動の標準偏差をボラティリティとする
        trade_amount = self.determine_trade_amount(balance, current_price, volatility)

        return {
            "side": signal,  # "buy" または "sell"
            "price": current_price,
            "amount": trade_amount,
            "type": "limit" if volatility < 0.02 else "market"  # 変動が大きい場合は成行注文
        }
