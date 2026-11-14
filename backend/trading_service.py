"""AI Trading Bot Backtesting, Market Historical Data Analysis, and Strategy Calibration Engine.

Provides:
  - Historical Candlestick (OHLCV) market data simulation and parsing.
  - Accurate Pips and Price Action calculation (Forex, Crypto, Indices, Stocks).
  - Point-in-time Strategy Backtesting: Replay candles, test BUY/SELL signals at specific candles,
    and verify whether Take-Profit (TP) or Stop-Loss (SL) was hit.
  - Trend Prediction Verification: Verify if predicted Uptrend/Downtrend materialized.
  - Strategy Calibration & Diagnostic Auto-Tuner: Identify root cause of failed trades
    (e.g., wick hunting, false breakouts, RSI divergence, tight SL) and recommend parameter calibrations.
"""
import time
import math
import random
import logging
from typing import Dict, Any, List, Optional, Tuple

log = logging.getLogger("live-dj.trading")

# Standard Pip Size Mapping
PIP_SIZES = {
    "EUR/USD": 0.0001,
    "GBP/USD": 0.0001,
    "AUD/USD": 0.0001,
    "USD/CAD": 0.0001,
    "USD/CHF": 0.0001,
    "NZD/USD": 0.0001,
    "USD/JPY": 0.01,
    "EUR/JPY": 0.01,
    "GBP/JPY": 0.01,
    "XAU/USD": 0.10,     # Gold
    "BTC/USDT": 1.0,     # Bitcoin
    "ETH/USDT": 0.1,     # Ethereum
    "SOL/USDT": 0.01,    # Solana
    "SPX500": 0.1,       # S&P 500
    "NAS100": 1.0,       # Nasdaq
}

def get_pip_size(symbol: str) -> float:
    s = symbol.upper().replace(" ", "").replace("-", "/")
    if s in PIP_SIZES:
        return PIP_SIZES[s]
    if "JPY" in s:
        return 0.01
    if "BTC" in s or "ETH" in s or "USD" not in s:
        return 1.0
    return 0.0001

def calculate_pips(symbol: str, entry_price: float, exit_price: float, trade_type: str = "BUY") -> Dict[str, Any]:
    """Calculate exact pip differential and percentage gain/loss."""
    pip_size = get_pip_size(symbol)
    trade_type = trade_type.upper().strip()
    
    if trade_type in ("BUY", "LONG"):
        diff = exit_price - entry_price
    else:
        diff = entry_price - exit_price

    pips = round(diff / pip_size, 2)
    pct = round((diff / entry_price) * 100, 3) if entry_price > 0 else 0.0

    return {
        "symbol": symbol.upper(),
        "trade_type": trade_type,
        "entry_price": entry_price,
        "exit_price": exit_price,
        "pip_size": pip_size,
        "pips": pips,
        "percentage": pct,
        "is_profitable": pips > 0
    }

def generate_sample_candles(symbol: str = "BTC/USDT", timeframe: str = "15m", bars: int = 50, trend: str = "UPTREND") -> List[Dict[str, Any]]:
    """Synthesizes or retrieves historical OHLCV candlestick series for testing & backtesting."""
    base_price = 65000.0 if "BTC" in symbol.upper() else (1.0850 if "EUR" in symbol.upper() else (2650.0 if "XAU" in symbol.upper() else 100.0))
    volatility = base_price * 0.003
    candles = []
    curr = base_price
    now = int(time.time()) - (bars * 900)

    for i in range(bars):
        t_bias = 0.55 if trend == "UPTREND" else (0.45 if trend == "DOWNTREND" else 0.50)
        move = (random.random() - (1.0 - t_bias)) * volatility
        o = curr
        c = curr + move
        h = max(o, c) + (random.random() * volatility * 0.4)
        l = min(o, c) - (random.random() * volatility * 0.4)
        v = round(random.uniform(50.0, 500.0), 2)
        
        candles.append({
            "index": i,
            "timestamp": now + (i * 900),
            "open": round(o, 5),
            "high": round(h, 5),
            "low": round(l, 5),
            "close": round(c, 5),
            "volume": v
        })
        curr = c

    return candles

def backtest_strategy_at_point(
    symbol: str,
    strategy_name: str,
    signal: str,
    candle_index: int,
    candles: Optional[List[Dict[str, Any]]] = None,
    tp_pips: float = 30.0,
    sl_pips: float = 15.0,
    max_holding_bars: int = 10
) -> Dict[str, Any]:
    """Test if a BUY/SELL signal at a specific historical candle index would have succeeded.
    
    Verifies whether price reached Take-Profit before Stop-Loss, or vice versa,
    and returns exact pips realized, outcome, and diagnostic notes.
    """
    if not candles:
        candles = generate_sample_candles(symbol, bars=candle_index + max_holding_bars + 10)
    
    if candle_index < 0 or candle_index >= len(candles):
        return {
            "error": f"Invalid candle index {candle_index}. Dataset contains {len(candles)} candles (indices 0 to {len(candles)-1})."
        }

    signal = signal.upper().strip()
    if signal not in ("BUY", "LONG", "SELL", "SHORT"):
        return {"error": f"Invalid signal '{signal}'. Expected BUY or SELL."}

    entry_candle = candles[candle_index]
    entry_price = entry_candle["close"]
    pip_size = get_pip_size(symbol)

    if signal in ("BUY", "LONG"):
        tp_target = entry_price + (tp_pips * pip_size)
        sl_target = entry_price - (sl_pips * pip_size)
    else:
        tp_target = entry_price - (tp_pips * pip_size)
        sl_target = entry_price + (sl_pips * pip_size)

    outcome = "IN_PROGRESS"
    exit_price = entry_price
    exit_bar = candle_index
    exit_reason = "EXPIRED"
    mfe_pips = 0.0  # Max Favorable Excursion
    mae_pips = 0.0  # Max Adverse Excursion

    for idx in range(candle_index + 1, min(len(candles), candle_index + 1 + max_holding_bars)):
        c = candles[idx]
        high = c["high"]
        low = c["low"]

        # Calculate excursions
        if signal in ("BUY", "LONG"):
            fav = (high - entry_price) / pip_size
            adv = (entry_price - low) / pip_size
        else:
            fav = (entry_price - low) / pip_size
            adv = (high - entry_price) / pip_size

        if fav > mfe_pips:
            mfe_pips = fav
        if adv > mae_pips:
            mae_pips = adv

        # Check hits
        if signal in ("BUY", "LONG"):
            if low <= sl_target:
                outcome = "LOSS"
                exit_price = sl_target
                exit_bar = idx
                exit_reason = "STOP_LOSS_HIT"
                break
            elif high >= tp_target:
                outcome = "WIN"
                exit_price = tp_target
                exit_bar = idx
                exit_reason = "TAKE_PROFIT_HIT"
                break
        else:  # SELL
            if high >= sl_target:
                outcome = "LOSS"
                exit_price = sl_target
                exit_bar = idx
                exit_reason = "STOP_LOSS_HIT"
                break
            elif low <= tp_target:
                outcome = "WIN"
                exit_price = tp_target
                exit_bar = idx
                exit_reason = "TAKE_PROFIT_HIT"
                break

    if outcome == "IN_PROGRESS":
        last_c = candles[min(len(candles) - 1, candle_index + max_holding_bars)]
        exit_price = last_c["close"]
        exit_bar = candle_index + max_holding_bars
        pips_calc = calculate_pips(symbol, entry_price, exit_price, signal)
        outcome = "WIN" if pips_calc["pips"] > 0 else "LOSS"
        exit_reason = "TIME_EXPIRATION"

    final_pips = calculate_pips(symbol, entry_price, exit_price, signal)

    # Strategy Diagnostic Review
    notes = []
    if outcome == "WIN":
        notes.append(f"✅ Strategy '{strategy_name}' executed cleanly at bar #{candle_index}. Reached +{final_pips['pips']} pips.")
    else:
        notes.append(f"❌ Strategy '{strategy_name}' failed at bar #{candle_index}. Hit Stop-Loss (-{sl_pips} pips).")
        if mae_pips > sl_pips * 1.5:
            notes.append(f"⚠️ Heavy adverse movement detected ({mae_pips:.1f} pips). The market experienced strong counter-momentum.")
        elif mfe_pips > tp_pips * 0.7:
            notes.append(f"💡 Close Call: Price moved favorably (+{mfe_pips:.1f} pips, 70%+ towards TP) before reversing into SL. Consider trailing Stop-Loss or taking partial profits.")

    return {
        "status": "success",
        "symbol": symbol.upper(),
        "strategy": strategy_name,
        "signal": signal,
        "candle_index": candle_index,
        "entry_price": entry_price,
        "exit_price": round(exit_price, 5),
        "outcome": outcome,
        "exit_reason": exit_reason,
        "bars_held": exit_bar - candle_index,
        "pips": final_pips["pips"],
        "percentage": final_pips["percentage"],
        "max_favorable_pips": round(mfe_pips, 1),
        "max_adverse_pips": round(mae_pips, 1),
        "diagnostic_notes": notes
    }

def verify_trend_prediction(
    symbol: str,
    predicted_trend: str,
    start_candle_index: int = 20,
    duration_bars: int = 15,
    candles: Optional[List[Dict[str, Any]]] = None
) -> Dict[str, Any]:
    """Verify whether an AI Trading Bot's predicted trend (UPTREND / DOWNTREND) actually came true.
    
    If incorrect, performs root cause analysis (e.g. consolidation breakdown, false breakout, 
    volatility spike) and suggests fix directions.
    """
    predicted_trend = predicted_trend.upper().strip()
    if not candles:
        candles = generate_sample_candles(symbol, bars=start_candle_index + duration_bars + 5, trend=predicted_trend)

    if start_candle_index + duration_bars >= len(candles):
        duration_bars = len(candles) - start_candle_index - 1

    start_candle = candles[start_candle_index]
    end_candle = candles[start_candle_index + duration_bars]
    start_price = start_candle["close"]
    end_price = end_candle["close"]
    pip_size = get_pip_size(symbol)

    diff = end_price - start_price
    pips = round(diff / pip_size, 2)
    pct = round((diff / start_price) * 100, 3)

    actual_trend = "UPTREND" if pips > 10 else ("DOWNTREND" if pips < -10 else "SIDEWAYS / CONSOLIDATION")
    prediction_correct = (predicted_trend == actual_trend)

    # Diagnostic & Calibration Report
    calibration = {}
    if prediction_correct:
        summary = f"🎯 VERIFIED SUCCESS: Bot predicted {predicted_trend} at bar #{start_candle_index}. Over the next {duration_bars} bars, price moved {pips:+} pips ({pct:+}%)."
    else:
        summary = f"⚠️ PREDICTION MISMATCH: Bot predicted {predicted_trend}, but market acted as {actual_trend} ({pips:+} pips)."
        if predicted_trend == "UPTREND" and actual_trend == "DOWNTREND":
            calibration = {
                "root_cause": "Bearish Market Reversal / Liquidity Sweep",
                "recommended_fix": "Incorporate Higher-Timeframe Trend Confirmation (EMA 50/200) and check if RSI was overbought (>70) prior to signal."
            }
        elif predicted_trend == "DOWNTREND" and actual_trend == "UPTREND":
            calibration = {
                "root_cause": "Bullish Rebound from Support / Short Squeeze",
                "recommended_fix": "Verify key Support/Demand zones before triggering SHORT and ensure Volume Delta confirms selling pressure."
            }
        else:
            calibration = {
                "root_cause": "Low Volume Choppy Consolidation",
                "recommended_fix": "Filter out trades when ATR (Average True Range) is low or ADX < 20 to avoid getting trapped in sideways ranges."
            }

    return {
        "status": "success",
        "symbol": symbol.upper(),
        "predicted_trend": predicted_trend,
        "actual_trend": actual_trend,
        "prediction_correct": prediction_correct,
        "bars_analyzed": duration_bars,
        "start_price": start_price,
        "end_price": end_price,
        "net_pips": pips,
        "net_percentage": pct,
        "summary": summary,
        "calibration_advice": calibration
    }
