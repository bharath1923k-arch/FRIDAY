"""Test suite for AI Trading Backtester, Market Intelligence, and Spidey/Friday Persona."""
import pytest
from backend import trading_service
from backend.tools import dispatch_tool, TOOL_DECLARATIONS
from backend.persona import get_friday_instruction

def test_trading_pips_calculation():
    # Forex EUR/USD: 1 pip = 0.0001
    res_forex = trading_service.calculate_pips("EUR/USD", 1.0800, 1.0850, "BUY")
    assert res_forex["pips"] == 50.0
    assert res_forex["is_profitable"] is True

    # Forex USD/JPY: 1 pip = 0.01
    res_jpy = trading_service.calculate_pips("USD/JPY", 150.00, 149.20, "SELL")
    assert res_jpy["pips"] == 80.0
    assert res_jpy["is_profitable"] is True

    # Crypto BTC/USDT: 1 pip = 1.0
    res_btc = trading_service.calculate_pips("BTC/USDT", 65000.0, 64200.0, "BUY")
    assert res_btc["pips"] == -800.0
    assert res_btc["is_profitable"] is False

def test_backtest_strategy_at_point():
    candles = trading_service.generate_sample_candles("BTC/USDT", bars=40, trend="UPTREND")
    assert len(candles) == 40
    
    res = trading_service.backtest_strategy_at_point(
        symbol="BTC/USDT",
        strategy_name="EMA_Cross_Test",
        signal="BUY",
        candle_index=10,
        candles=candles,
        tp_pips=30.0,
        sl_pips=15.0,
        max_holding_bars=10
    )
    assert res["status"] == "success"
    assert res["symbol"] == "BTC/USDT"
    assert res["outcome"] in ("WIN", "LOSS")
    assert "diagnostic_notes" in res
    assert len(res["diagnostic_notes"]) > 0

def test_verify_trend_prediction():
    res = trading_service.verify_trend_prediction(
        symbol="ETH/USDT",
        predicted_trend="UPTREND",
        start_candle_index=10,
        duration_bars=12
    )
    assert res["status"] == "success"
    assert "summary" in res
    assert "actual_trend" in res
    assert isinstance(res["prediction_correct"], bool)

def test_trading_tool_dispatch():
    # 1. calculate_market_pips
    cmd, res = dispatch_tool("calculate_market_pips", {
        "symbol": "BTC/USDT",
        "entry_price": 60000.0,
        "exit_price": 61500.0,
        "trade_type": "BUY"
    })
    assert res["result"] == "ok"
    assert res["pips_calculation"]["pips"] == 1500.0

    # 2. backtest_trading_strategy
    cmd, res = dispatch_tool("backtest_trading_strategy", {
        "symbol": "EUR/USD",
        "strategy_name": "RSI_Breakout",
        "signal": "BUY",
        "candle_index": 5,
        "tp_pips": 20.0,
        "sl_pips": 10.0
    })
    assert res["result"] == "ok"
    assert "backtest_result" in res

    # 3. verify_market_trend
    cmd, res = dispatch_tool("verify_market_trend", {
        "symbol": "BTC/USDT",
        "predicted_trend": "UPTREND",
        "start_candle_index": 10,
        "duration_bars": 10
    })
    assert res["result"] == "ok"
    assert "trend_verification" in res

def test_persona_spidey_identity_and_friendship():
    instruction = get_friday_instruction("Auto-Detect")
    
    # 1. Verify unified identity registration: Spidey & Friday are the same AI
    assert "Spidey" in instruction
    assert "Friday" in instruction
    assert "EXACT SAME" in instruction
    
    # 2. Verify Best-friend & College Companion Protocol
    assert "BEST-FRIEND & COLLEGE COMPANION PROTOCOL" in instruction
    assert "college" in instruction.lower()
    assert "lonely" in instruction.lower()
    assert "மச்சி" in instruction or "Bro" in instruction
    
    # 3. Verify Trading Co-Pilot registration
    assert "AI Trading Bot" in instruction
    assert "backtest_trading_strategy" in instruction

def test_persona_strategic_sir_protocol():
    from backend.persona import get_language_directive, get_friday_instruction
    from backend.fast_command_lexer import FastCommandLexer
    
    instruction = get_friday_instruction("Auto-Detect")
    # 1. Verify strategic Sir rules in main instruction
    assert 'STRATEGIC "SIR" MANDATE' in instruction
    assert "UNWANTED AREAS" in instruction
    assert "NEVER SPAM" in instruction
    assert "Right away, Sir." in instruction

    # 2. Verify Tamil directive rules
    ta_directive = get_language_directive("tamil")
    assert "Sir" in ta_directive
    assert "UNWANTED AREAS" in ta_directive
    assert "மாஸ்டர்" in ta_directive  # Forbidding archaic servant words

    # 3. Verify FastCommandLexer confirms with Sir
    lexer = FastCommandLexer()
    res = lexer.match("open youtube")
    assert res is not None
    assert "Sir" in res[2]

