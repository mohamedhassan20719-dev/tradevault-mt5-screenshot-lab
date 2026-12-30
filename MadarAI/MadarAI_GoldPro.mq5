#property strict
#property version   "1.001"
#property tester_file "ai_gold_model.onnx"
#property description "Madar AI Gold Pro - supervised ONNX signal + technical and risk filters"

#include <Trade/Trade.mqh>
CTrade trade;

input group "AI model"
input string InpModelFile = "ai_gold_model.onnx";
input double InpMinProbability = 0.58;
input double InpMinProbabilityEdge = 0.10;

input group "Technical filters"
input int InpFastEMA = 20;
input int InpSlowEMA = 50;
input int InpRSIPeriod = 14;
input int InpATRPeriod = 14;
input double InpMinATRPercent = 0.00015;
input double InpMaxATRPercent = 0.015;
input int InpMaxSpreadPoints = 80;

input group "Risk controls"
input double InpRiskPercent = 0.25;
input double InpDailyLossLimitPercent = 2.0;
input double InpStopATR = 2.0;
input double InpTargetATR = 3.0;
input ulong InpMagic = 63012026;
input int InpSlippagePoints = 20;

long g_ai = INVALID_HANDLE;
int g_fast = INVALID_HANDLE, g_slow = INVALID_HANDLE;
int g_rsi = INVALID_HANDLE, g_atr = INVALID_HANDLE;
datetime g_bar_time = 0;
int g_day_key = -1;
double g_day_start_equity = 0.0;
bool g_daily_locked = false;

bool ReadOne(const int handle, double &value)
{
   double buf[1];
   if(CopyBuffer(handle, 0, 1, 1, buf) != 1) return false;
   value = buf[0];
   return MathIsValidNumber(value);
}

int DateKey(datetime when)
{
   MqlDateTime dt;
   TimeToStruct(when, dt);
   return dt.year * 1000 + dt.day_of_year;
}

string DailyStateKey(const int day_key)
{
   return StringFormat("MADAR_%I64d_%I64u_%s_%d",
                       AccountInfoInteger(ACCOUNT_LOGIN), InpMagic, _Symbol, day_key);
}

void RefreshDailyGuard()
{
   int key = DateKey(TimeCurrent());
   if(key != g_day_key)
   {
      g_day_key = key;
      string base_key = DailyStateKey(key);
      string equity_key = base_key + "_EQ";
      string lock_key = base_key + "_LOCK";
      if(GlobalVariableCheck(equity_key))
         g_day_start_equity = GlobalVariableGet(equity_key);
      else
      {
         g_day_start_equity = AccountInfoDouble(ACCOUNT_EQUITY);
         GlobalVariableSet(equity_key, g_day_start_equity);
      }
      g_daily_locked = GlobalVariableCheck(lock_key) && GlobalVariableGet(lock_key) > 0.5;
   }

   if(g_day_start_equity > 0.0)
   {
      double loss_pct = 100.0 * (g_day_start_equity - AccountInfoDouble(ACCOUNT_EQUITY)) / g_day_start_equity;
      if(loss_pct >= InpDailyLossLimitPercent)
      {
         g_daily_locked = true;
         GlobalVariableSet(DailyStateKey(key) + "_LOCK", 1.0);
      }
   }
}

double NormalizeVolume(double volume)
{
   double vmin = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MIN);
   double vmax = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MAX);
   double step = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_STEP);
   if(step <= 0.0) return 0.0;
   // Never round a risk-sized order UP to the broker minimum: that can exceed
   // the configured risk budget. Skip the trade when minimum volume is too large.
   volume = MathFloor(volume / step) * step;
   if(volume < vmin) return 0.0;
   volume = MathMin(vmax, volume);
   int digits = 2;
   if(step < 0.01) digits = 3;
   if(step < 0.001) digits = 4;
   return NormalizeDouble(volume, digits);
}

double CalculateLots(double stop_distance)
{
   double equity = AccountInfoDouble(ACCOUNT_EQUITY);
   double risk_money = equity * InpRiskPercent / 100.0;
   double tick_size = SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_SIZE);
   double tick_value = SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_VALUE_LOSS);
   if(tick_value <= 0.0) tick_value = SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_VALUE);
   if(tick_size <= 0.0 || tick_value <= 0.0 || stop_distance <= 0.0) return 0.0;
   double loss_per_lot = (stop_distance / tick_size) * tick_value;
   if(loss_per_lot <= 0.0) return 0.0;
   return NormalizeVolume(risk_money / loss_per_lot);
}

bool IsNewBar()
{
   datetime t = iTime(_Symbol, PERIOD_CURRENT, 0);
   if(t <= 0 || t == g_bar_time) return false;
   g_bar_time = t;
   return true;
}

int OnInit()
{
   if(InpRiskPercent <= 0.0 || InpRiskPercent > 1.0 ||
      InpDailyLossLimitPercent <= 0.0 || InpStopATR <= 0.0 || InpTargetATR <= 0.0 ||
      InpFastEMA != 20 || InpSlowEMA != 50 || InpRSIPeriod != 14 || InpATRPeriod != 14 ||
      InpMinProbability <= 0.0 || InpMinProbability > 1.0 ||
      InpMinProbabilityEdge < 0.0 || InpMinProbabilityEdge > 1.0 ||
      InpMinATRPercent <= 0.0 || InpMaxATRPercent <= InpMinATRPercent ||
      InpMaxSpreadPoints <= 0 || InpSlippagePoints < 0)
   {
      Print("Invalid inputs. Model feature contract requires EMA 20/50 and RSI/ATR 14; risk must be >0 and <=1%.");
      return INIT_PARAMETERS_INCORRECT;
   }

   g_fast = iMA(_Symbol, PERIOD_CURRENT, InpFastEMA, 0, MODE_EMA, PRICE_CLOSE);
   g_slow = iMA(_Symbol, PERIOD_CURRENT, InpSlowEMA, 0, MODE_EMA, PRICE_CLOSE);
   g_rsi  = iRSI(_Symbol, PERIOD_CURRENT, InpRSIPeriod, PRICE_CLOSE);
   g_atr  = iATR(_Symbol, PERIOD_CURRENT, InpATRPeriod);
   if(g_fast == INVALID_HANDLE || g_slow == INVALID_HANDLE ||
      g_rsi == INVALID_HANDLE || g_atr == INVALID_HANDLE)
   {
      Print("Could not create technical indicator handles.");
      return INIT_FAILED;
   }

   g_ai = OnnxCreate(InpModelFile, ONNX_DEFAULT);
   if(g_ai == INVALID_HANDLE)
   {
      Print("AI model not found or could not be loaded: ", InpModelFile,
            ". Place a trained model in MQL5/Files. Trading is disabled.");
      return INIT_FAILED;
   }
   ulong input_shape[2] = {1, 6};
   ulong output_shape[2] = {1, 3};
   if(!OnnxSetInputShape(g_ai, 0, input_shape) ||
      !OnnxSetOutputShape(g_ai, 0, output_shape))
   {
      Print("ONNX input/output shape mismatch. Expected [1,6] -> [1,3].");
      return INIT_FAILED;
   }

   trade.SetExpertMagicNumber(InpMagic);
   trade.SetDeviationInPoints(InpSlippagePoints);
   trade.SetTypeFillingBySymbol(_Symbol);
   RefreshDailyGuard();
   Print("Madar AI Gold Pro initialized. Verify model and broker settings in Strategy Tester.");
   return INIT_SUCCEEDED;
}

void OnDeinit(const int reason)
{
   if(g_ai != INVALID_HANDLE) OnnxRelease(g_ai);
   if(g_fast != INVALID_HANDLE) IndicatorRelease(g_fast);
   if(g_slow != INVALID_HANDLE) IndicatorRelease(g_slow);
   if(g_rsi != INVALID_HANDLE) IndicatorRelease(g_rsi);
   if(g_atr != INVALID_HANDLE) IndicatorRelease(g_atr);
   Comment("");
}

void OnTick()
{
   RefreshDailyGuard();
   if(!IsNewBar()) return;

   if(g_daily_locked)
   {
      Comment("MADAR AI GOLD PRO\nDAILY LOSS LOCK: trading paused");
      return;
   }
   if(PositionSelect(_Symbol))
   {
      Comment("MADAR AI GOLD PRO\nPosition active - no stacking");
      return;
   }

   long spread = SymbolInfoInteger(_Symbol, SYMBOL_SPREAD);
   if(spread > InpMaxSpreadPoints)
   {
      Comment("MADAR AI GOLD PRO\nSpread filter: ", spread, " points");
      return;
   }

   double fast, slow, rsi, atr;
   if(!ReadOne(g_fast, fast) || !ReadOne(g_slow, slow) ||
      !ReadOne(g_rsi, rsi) || !ReadOne(g_atr, atr) || atr <= 0.0) return;

   MqlRates bars[5];
   if(CopyRates(_Symbol, PERIOD_CURRENT, 1, 5, bars) != 5) return;
   MqlRates last = bars[4];
   double close = last.close;
   if(close <= 0.0) return;
   double atr_pct = atr / close;
   if(atr_pct < InpMinATRPercent || atr_pct > InpMaxATRPercent) return;
   double candle_range = last.high - last.low;
   if(candle_range <= 0.0) return;

   // Feature order must match scripts/train_model.py exactly.
   float features[1][6];
   features[0][0] = (float)((fast - slow) / atr);
   features[0][1] = (float)(rsi / 100.0);
   features[0][2] = (float)atr_pct;
   features[0][3] = (float)((bars[4].close - bars[3].close) / bars[3].close);
   features[0][4] = (float)((bars[4].close - bars[1].close) / bars[1].close);
   features[0][5] = (float)(MathAbs(last.close - last.open) / candle_range);

   float probabilities[1][3];
   if(!OnnxRun(g_ai, ONNX_NO_CONVERSION, features, probabilities))
   {
      Print("ONNX inference failed: ", GetLastError());
      return;
   }

   double p_sell = probabilities[0][0];
   double p_neutral = probabilities[0][1];
   double p_buy = probabilities[0][2];
   double edge_buy = p_buy - MathMax(p_sell, p_neutral);
   double edge_sell = p_sell - MathMax(p_buy, p_neutral);

   bool buy_signal = p_buy >= InpMinProbability && edge_buy >= InpMinProbabilityEdge && fast > slow && rsi > 50.0;
   bool sell_signal = p_sell >= InpMinProbability && edge_sell >= InpMinProbabilityEdge && fast < slow && rsi < 50.0;
   if(!buy_signal && !sell_signal)
   {
      Comment("MADAR AI GOLD PRO\nNo qualified signal",
              "\nSELL ", DoubleToString(p_sell,3),
              " | NEUTRAL ", DoubleToString(p_neutral,3),
              " | BUY ", DoubleToString(p_buy,3));
      return;
   }

   double stop_distance = atr * InpStopATR;
   double target_distance = atr * InpTargetATR;
   int stops_level = (int)SymbolInfoInteger(_Symbol, SYMBOL_TRADE_STOPS_LEVEL);
   double min_stop_distance = stops_level * _Point;
   if(stop_distance < min_stop_distance || target_distance < min_stop_distance)
   {
      Print("Trade skipped: ATR stop/target is below broker minimum stop distance.");
      return;
   }
   double lots = CalculateLots(stop_distance);
   if(lots <= 0.0) return;

   double ask = SymbolInfoDouble(_Symbol, SYMBOL_ASK);
   double bid = SymbolInfoDouble(_Symbol, SYMBOL_BID);
   int digits = (int)SymbolInfoInteger(_Symbol, SYMBOL_DIGITS);
   ENUM_ORDER_TYPE order_type = buy_signal ? ORDER_TYPE_BUY : ORDER_TYPE_SELL;
   double entry_price = buy_signal ? ask : bid;
   double required_margin = 0.0;
   if(!OrderCalcMargin(order_type, _Symbol, lots, entry_price, required_margin))
   {
      Print("Trade skipped: OrderCalcMargin failed. Error=", GetLastError());
      return;
   }
   if(required_margin > AccountInfoDouble(ACCOUNT_MARGIN_FREE))
   {
      Print("Trade skipped: insufficient free margin. Required=", required_margin,
            " free=", AccountInfoDouble(ACCOUNT_MARGIN_FREE));
      return;
   }

   bool sent = false;
   if(buy_signal)
   {
      double sl = NormalizeDouble(ask - stop_distance, digits);
      double tp = NormalizeDouble(ask + target_distance, digits);
      sent = trade.Buy(lots, _Symbol, 0.0, sl, tp, "Madar AI Gold Pro BUY");
   }
   else
   {
      double sl = NormalizeDouble(bid + stop_distance, digits);
      double tp = NormalizeDouble(bid - target_distance, digits);
      sent = trade.Sell(lots, _Symbol, 0.0, sl, tp, "Madar AI Gold Pro SELL");
   }

   uint retcode = trade.ResultRetcode();
   bool execution_accepted = sent &&
      (retcode == TRADE_RETCODE_DONE ||
       retcode == TRADE_RETCODE_DONE_PARTIAL ||
       retcode == TRADE_RETCODE_PLACED);
   if(!execution_accepted)
      Print("Order not confirmed. Retcode=", retcode, " ", trade.ResultRetcodeDescription(),
            " last_error=", GetLastError());
   else
      Print("Trade server response=", retcode, " ", trade.ResultRetcodeDescription(),
            ". AI S/N/B=", p_sell, "/", p_neutral, "/", p_buy, " lots=", lots,
            ". Check actual deal/fill in account history.");
}
