//+------------------------------------------------------------------+
//| Madar AI Speed Scalper EA                                        |
//| Chart-symbol scalper with ATR risk sizing and one-way trailing    |
//+------------------------------------------------------------------+
#property strict
#property version   "1.00"
#property description "Madar AI Speed Scalper: chart-symbol trading, EMA/RSI/ATR signals, risk sizing, daily guard and one-way ATR trailing."


enum ENUM_MADAR_MODE
{
   MADAR_FAST_SCALPING = 0,
   MADAR_SMART_TRADING = 1
};

input ENUM_MADAR_MODE InpMode = MADAR_FAST_SCALPING;
input ENUM_TIMEFRAMES InpSignalTimeframe = PERIOD_M5;
input double InpRiskPercent = 0.50;
input int InpFastEMA = 9;
input int InpTrendEMA = 21;
input int InpSlowEMA = 50;
input int InpRSIPeriod = 14;
input double InpFastBuyRSI = 52.0;
input double InpFastSellRSI = 48.0;
input int InpATRPeriod = 14;
input double InpStopATR = 1.8;
input double InpTargetATR = 2.4;
input double InpTrailStartATR = 1.0;
input double InpTrailDistanceATR = 0.8;
input double InpTrailStepATR = 0.15;
input int InpMaxSpreadPoints = 80;
input double InpMaxDailyLossPercent = 3.0;
input int InpMaxTradesPerDay = 8;
input ulong InpMagic = 27010101;
input int InpDeviationPoints = 20;
input bool InpAllowBuy = true;
input bool InpAllowSell = true;

int hFast = INVALID_HANDLE;
int hTrend = INVALID_HANDLE;
int hSlow = INVALID_HANDLE;
int hRSI = INVALID_HANDLE;
int hATR = INVALID_HANDLE;
datetime g_last_bar = 0;
int g_day_key = -1;
int g_trades_today = 0;
double g_day_start_equity = 0.0;
datetime g_last_trail_attempt = 0;
ulong g_last_trail_ticket = 0;
string g_panel = "MADAR_SPEED_SCALPER_PANEL";

bool IsAcceptedTradeRetcode(const uint retcode)
{
   return (retcode == TRADE_RETCODE_DONE ||
           retcode == TRADE_RETCODE_DONE_PARTIAL ||
           retcode == TRADE_RETCODE_PLACED ||
           retcode == TRADE_RETCODE_NO_CHANGES);
}

ENUM_ORDER_TYPE_FILLING GetSymbolFillingMode()
{
   long flags = SymbolInfoInteger(_Symbol, SYMBOL_FILLING_MODE);
   if((flags & SYMBOL_FILLING_FOK) == SYMBOL_FILLING_FOK)
      return ORDER_FILLING_FOK;
   if((flags & SYMBOL_FILLING_IOC) == SYMBOL_FILLING_IOC)
      return ORDER_FILLING_IOC;
   return ORDER_FILLING_RETURN;
}

bool ModifyPositionStops(const ulong ticket, const double sl, const double tp)
{
   MqlTradeRequest request;
   MqlTradeResult result;
   ZeroMemory(request);
   ZeroMemory(result);
   request.action   = TRADE_ACTION_SLTP;
   request.position = ticket;
   request.symbol   = _Symbol;
   request.magic    = InpMagic;
   request.sl       = sl;
   request.tp       = tp;
   if(!OrderSend(request, result))
   {
      PrintFormat("Madar SLTP request failed. ticket=%I64u error=%d retcode=%u",
                  ticket, GetLastError(), result.retcode);
      return false;
   }
   if(!IsAcceptedTradeRetcode(result.retcode))
   {
      PrintFormat("Madar SLTP rejected. ticket=%I64u retcode=%u comment=%s",
                  ticket, result.retcode, result.comment);
      return false;
   }
   return true;
}

bool SendMarketOrder(const ENUM_ORDER_TYPE order_type,
                     const double volume,
                     const double sl,
                     const double tp,
                     const string comment,
                     uint &retcode)
{
   MqlTick tick;
   if(!SymbolInfoTick(_Symbol, tick))
      return false;

   MqlTradeRequest request;
   MqlTradeResult result;
   ZeroMemory(request);
   ZeroMemory(result);
   request.action       = TRADE_ACTION_DEAL;
   request.symbol       = _Symbol;
   request.magic        = InpMagic;
   request.volume       = volume;
   request.type         = order_type;
   request.price        = (order_type == ORDER_TYPE_BUY ? tick.ask : tick.bid);
   request.sl           = sl;
   request.tp           = tp;
   request.deviation    = (ulong)InpDeviationPoints;
   request.type_filling = GetSymbolFillingMode();
   request.comment      = comment;

   if(!OrderSend(request, result))
   {
      retcode = result.retcode;
      PrintFormat("Madar OrderSend failed. error=%d retcode=%u comment=%s",
                  GetLastError(), result.retcode, result.comment);
      return false;
   }
   retcode = result.retcode;
   return IsAcceptedTradeRetcode(result.retcode);
}

int DayKey()
{
   MqlDateTime dt;
   TimeToStruct(TimeCurrent(), dt);
   return dt.year * 1000 + dt.day_of_year;
}

void ResetDailyState()
{
   int key = DayKey();
   if(key != g_day_key)
   {
      g_day_key = key;
      g_day_start_equity = AccountInfoDouble(ACCOUNT_EQUITY);
      g_trades_today = 0;
   }
}

bool DailyRiskAllowed()
{
   ResetDailyState();
   if(g_day_start_equity <= 0.0 || InpMaxDailyLossPercent <= 0.0)
      return false;
   double loss_pct = (g_day_start_equity - AccountInfoDouble(ACCOUNT_EQUITY))
                     / g_day_start_equity * 100.0;
   return (loss_pct < InpMaxDailyLossPercent &&
           g_trades_today < InpMaxTradesPerDay);
}

bool IsNewBar()
{
   datetime bar_time = iTime(_Symbol, InpSignalTimeframe, 0);
   if(bar_time <= 0 || bar_time == g_last_bar)
      return false;
   g_last_bar = bar_time;
   return true;
}

bool CreateIndicators()
{
   if(hFast == INVALID_HANDLE)
      hFast = iMA(_Symbol, InpSignalTimeframe, InpFastEMA, 0, MODE_EMA, PRICE_CLOSE);
   if(hTrend == INVALID_HANDLE)
      hTrend = iMA(_Symbol, InpSignalTimeframe, InpTrendEMA, 0, MODE_EMA, PRICE_CLOSE);
   if(hSlow == INVALID_HANDLE)
      hSlow = iMA(_Symbol, InpSignalTimeframe, InpSlowEMA, 0, MODE_EMA, PRICE_CLOSE);
   if(hRSI == INVALID_HANDLE)
      hRSI = iRSI(_Symbol, InpSignalTimeframe, InpRSIPeriod, PRICE_CLOSE);
   if(hATR == INVALID_HANDLE)
      hATR = iATR(_Symbol, InpSignalTimeframe, InpATRPeriod);

   return (hFast != INVALID_HANDLE && hTrend != INVALID_HANDLE &&
           hSlow != INVALID_HANDLE && hRSI != INVALID_HANDLE &&
           hATR != INVALID_HANDLE);
}

bool ReadValue(const int handle, const int shift, double &value)
{
   double buffer[];
   ArraySetAsSeries(buffer, true);
   if(CopyBuffer(handle, 0, shift, 1, buffer) != 1)
      return false;
   value = buffer[0];
   return (value != EMPTY_VALUE);
}

int VolumeDigits(const double step)
{
   for(int d = 0; d <= 8; d++)
      if(MathAbs(step - NormalizeDouble(step, d)) < 1e-10)
         return d;
   return 8;
}

double NormalizeVolume(const double raw_volume)
{
   double vmin = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MIN);
   double vmax = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MAX);
   double step = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_STEP);
   if(vmin <= 0.0 || vmax < vmin || step <= 0.0 || raw_volume < vmin)
      return 0.0;

   double volume = MathMin(raw_volume, vmax);
   volume = MathFloor((volume + 1e-12) / step) * step;
   volume = NormalizeDouble(volume, VolumeDigits(step));
   if(volume < vmin || volume > vmax)
      return 0.0;
   return volume;
}

double CalculateVolume(const double stop_distance, const ENUM_ORDER_TYPE order_type)
{
   if(InpRiskPercent <= 0.0 || InpRiskPercent > 5.0 || stop_distance <= 0.0)
      return 0.0;

   double equity = AccountInfoDouble(ACCOUNT_EQUITY);
   double risk_money = equity * InpRiskPercent / 100.0;
   double tick_value = SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_VALUE_LOSS);
   if(tick_value <= 0.0)
      tick_value = SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_VALUE);
   double tick_size = SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_SIZE);
   if(equity <= 0.0 || risk_money <= 0.0 || tick_value <= 0.0 || tick_size <= 0.0)
      return 0.0;

   double loss_per_lot = (stop_distance / tick_size) * tick_value;
   if(loss_per_lot <= 0.0)
      return 0.0;

   double volume = NormalizeVolume(risk_money / loss_per_lot);
   if(volume <= 0.0)
      return 0.0;

   double margin = 0.0;
   MqlTick tick;
   if(!SymbolInfoTick(_Symbol, tick))
      return 0.0;
   double price = (order_type == ORDER_TYPE_BUY ? tick.ask : tick.bid);
   if(!OrderCalcMargin(order_type, _Symbol, volume, price, margin))
      return 0.0;

   double free_margin = AccountInfoDouble(ACCOUNT_MARGIN_FREE);
   double allowed_margin = free_margin * 0.80;
   if(margin > allowed_margin && margin > 0.0)
   {
      volume = NormalizeVolume(volume * allowed_margin / margin);
      if(volume <= 0.0)
         return 0.0;
      if(!OrderCalcMargin(order_type, _Symbol, volume, price, margin) ||
         margin > allowed_margin)
         return 0.0;
   }
   return volume;
}

bool HasOurPosition()
{
   for(int i = PositionsTotal() - 1; i >= 0; --i)
   {
      ulong ticket = PositionGetTicket(i);
      if(ticket == 0 || !PositionSelectByTicket(ticket))
         continue;
      if(PositionGetString(POSITION_SYMBOL) == _Symbol &&
         (ulong)PositionGetInteger(POSITION_MAGIC) == InpMagic)
         return true;
   }
   return false;
}

double PriceDownToTick(const double price)
{
   double tick_size = SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_SIZE);
   if(tick_size <= 0.0)
      return 0.0;
   double rounded = MathFloor(price / tick_size + 1e-10) * tick_size;
   return NormalizeDouble(rounded, (int)SymbolInfoInteger(_Symbol, SYMBOL_DIGITS));
}

double PriceUpToTick(const double price)
{
   double tick_size = SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_SIZE);
   if(tick_size <= 0.0)
      return 0.0;
   double rounded = MathCeil(price / tick_size - 1e-10) * tick_size;
   return NormalizeDouble(rounded, (int)SymbolInfoInteger(_Symbol, SYMBOL_DIGITS));
}

void ManageTrailing()
{
   double atr = 0.0;
   if(!ReadValue(hATR, 1, atr) || atr <= 0.0)
      return;

   MqlTick tick;
   if(!SymbolInfoTick(_Symbol, tick))
      return;

   double point = SymbolInfoDouble(_Symbol, SYMBOL_POINT);
   double tick_size = SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_SIZE);
   if(point <= 0.0 || tick_size <= 0.0)
      return;

   long stops_level = SymbolInfoInteger(_Symbol, SYMBOL_TRADE_STOPS_LEVEL);
   long freeze_level = SymbolInfoInteger(_Symbol, SYMBOL_TRADE_FREEZE_LEVEL);
   double spread = MathMax(0.0, tick.ask - tick.bid);

   // Keep the requested stop safely outside broker stop/freeze zones.
   // Extra spread and tick-size room reduces race-condition rejections
   // when the quote changes between calculation and server processing.
   double broker_distance = MathMax((double)stops_level, (double)freeze_level) * point;
   double safety_distance = broker_distance + spread + (3.0 * tick_size) + point;
   double start_distance = atr * InpTrailStartATR;
   double trail_distance = MathMax(atr * InpTrailDistanceATR, safety_distance);
   double step_distance = MathMax(atr * InpTrailStepATR, tick_size);

   for(int i = PositionsTotal() - 1; i >= 0; --i)
   {
      ulong ticket = PositionGetTicket(i);
      if(ticket == 0 || !PositionSelectByTicket(ticket))
         continue;
      if(PositionGetString(POSITION_SYMBOL) != _Symbol ||
         (ulong)PositionGetInteger(POSITION_MAGIC) != InpMagic)
         continue;

      // Avoid hammering the trade server after a rejected modification.
      if(ticket == g_last_trail_ticket &&
         (TimeCurrent() - g_last_trail_attempt) < 5)
         continue;

      ENUM_POSITION_TYPE type = (ENUM_POSITION_TYPE)PositionGetInteger(POSITION_TYPE);
      double open_price = PositionGetDouble(POSITION_PRICE_OPEN);
      double old_sl = PositionGetDouble(POSITION_SL);
      double tp = PositionGetDouble(POSITION_TP);
      double candidate = 0.0;

      if(type == POSITION_TYPE_BUY)
      {
         if(tick.bid - open_price < start_distance)
            continue;
         candidate = PriceDownToTick(tick.bid - trail_distance);
         if(candidate <= 0.0 || (tick.bid - candidate) < safety_distance)
            continue;
         if(old_sl > 0.0 && candidate <= old_sl + step_distance)
            continue;
         if(candidate <= open_price)
            continue; // Only trail after price has moved enough to lock a profit.
      }
      else if(type == POSITION_TYPE_SELL)
      {
         if(open_price - tick.ask < start_distance)
            continue;
         candidate = PriceUpToTick(tick.ask + trail_distance);
         if(candidate <= tick.ask || (candidate - tick.ask) < safety_distance)
            continue;
         if(old_sl > 0.0 && candidate >= old_sl - step_distance)
            continue;
         if(candidate >= open_price)
            continue;
      }
      else
         continue;

      if(ModifyPositionStops(ticket, candidate, tp))
      {
         g_last_trail_ticket = 0;
         g_last_trail_attempt = 0;
      }
      else
      {
         g_last_trail_ticket = ticket;
         g_last_trail_attempt = TimeCurrent();
         PrintFormat("Madar trailing modification deferred after broker rejection. ticket=%I64u",
                     ticket);
      }
   }
}

bool SendEntry(const ENUM_ORDER_TYPE order_type, const double atr)
{
   MqlTick tick;
   if(!SymbolInfoTick(_Symbol, tick))
      return false;

   double point = SymbolInfoDouble(_Symbol, SYMBOL_POINT);
   if(point <= 0.0)
      return false;
   double spread_points = (tick.ask - tick.bid) / point;
   if(spread_points > InpMaxSpreadPoints)
      return false;

   long trade_mode = SymbolInfoInteger(_Symbol, SYMBOL_TRADE_MODE);
   if(trade_mode == SYMBOL_TRADE_MODE_DISABLED ||
      trade_mode == SYMBOL_TRADE_MODE_CLOSEONLY)
      return false;
   if(order_type == ORDER_TYPE_BUY && trade_mode == SYMBOL_TRADE_MODE_SHORTONLY)
      return false;
   if(order_type == ORDER_TYPE_SELL && trade_mode == SYMBOL_TRADE_MODE_LONGONLY)
      return false;

   double stop_distance = atr * InpStopATR;
   double target_distance = atr * InpTargetATR;
   if(stop_distance <= 0.0 || target_distance <= 0.0)
      return false;

   double min_stop = (SymbolInfoInteger(_Symbol, SYMBOL_TRADE_STOPS_LEVEL) + 1) * point;
   bool is_buy = (order_type == ORDER_TYPE_BUY);
   double entry = (is_buy ? tick.ask : tick.bid);
   double sl = 0.0;
   double tp = 0.0;

   if(is_buy)
   {
      sl = PriceDownToTick(MathMin(entry - stop_distance, tick.bid - min_stop));
      tp = PriceUpToTick(MathMax(entry + target_distance, tick.bid + min_stop));
   }
   else
   {
      sl = PriceUpToTick(MathMax(entry + stop_distance, tick.ask + min_stop));
      tp = PriceDownToTick(MathMin(entry - target_distance, tick.ask - min_stop));
   }
   if(sl <= 0.0 || tp <= 0.0)
      return false;

   double actual_stop_distance = MathAbs(entry - sl);
   double volume = CalculateVolume(actual_stop_distance, order_type);
   if(volume <= 0.0)
      return false;

   uint retcode = 0;
   bool sent = SendMarketOrder(order_type, volume, sl, tp,
                               "Madar AI Speed Scalper", retcode);
   if(sent)
   {
      g_trades_today++;
      return true;
   }

   PrintFormat("Madar entry failed. retcode=%u", retcode);
   return false;
}

void UpdatePanel()
{
   if(MQLInfoInteger(MQL_TESTER) && !MQLInfoInteger(MQL_VISUAL_MODE))
      return;

   ResetDailyState();
   double loss_pct = 0.0;
   if(g_day_start_equity > 0.0)
      loss_pct = (g_day_start_equity - AccountInfoDouble(ACCOUNT_EQUITY))
                 / g_day_start_equity * 100.0;

   string mode = (InpMode == MADAR_FAST_SCALPING ? "FAST SCALPING" : "SMART TRADING");
   string status = (DailyRiskAllowed() ? "ACTIVE" : "DAILY GUARD");
   string panel_text = "MADAR AI SPEED SCALPER\n"
                       "Symbol: " + _Symbol + "\n"
                       "Mode: " + mode + "\n"
                       "Timeframe: " + EnumToString(InpSignalTimeframe) + "\n"
                       "Trades today: " + IntegerToString(g_trades_today) + "/" +
                       IntegerToString(InpMaxTradesPerDay) + "\n"
                       "Daily loss: " + DoubleToString(loss_pct, 2) + "%\n"
                       "Status: " + status;

   if(ObjectFind(0, g_panel) < 0)
   {
      ObjectCreate(0, g_panel, OBJ_LABEL, 0, 0, 0);
      ObjectSetInteger(0, g_panel, OBJPROP_CORNER, CORNER_LEFT_UPPER);
      ObjectSetInteger(0, g_panel, OBJPROP_XDISTANCE, 12);
      ObjectSetInteger(0, g_panel, OBJPROP_YDISTANCE, 18);
      ObjectSetInteger(0, g_panel, OBJPROP_FONTSIZE, 9);
      ObjectSetInteger(0, g_panel, OBJPROP_COLOR, clrWhite);
      ObjectSetString(0, g_panel, OBJPROP_FONT, "Arial");
   }
   ObjectSetString(0, g_panel, OBJPROP_TEXT, panel_text);
}

int OnInit()
{
   if(InpRiskPercent <= 0.0 || InpRiskPercent > 5.0 ||
      InpFastEMA < 2 || InpTrendEMA <= InpFastEMA || InpSlowEMA <= InpTrendEMA ||
      InpRSIPeriod < 2 || InpATRPeriod < 2 ||
      InpFastBuyRSI < 0.0 || InpFastBuyRSI > 100.0 ||
      InpFastSellRSI < 0.0 || InpFastSellRSI > 100.0 ||
      InpStopATR <= 0.0 || InpTargetATR <= 0.0 ||
      InpTrailStartATR <= 0.0 || InpTrailDistanceATR <= 0.0 ||
      InpTrailStepATR < 0.0 || InpMaxSpreadPoints < 0 ||
      InpMaxDailyLossPercent <= 0.0 || InpMaxDailyLossPercent > 100.0 ||
      InpMaxTradesPerDay < 1 || InpDeviationPoints < 0)
   {
      Print("Madar: invalid input parameters.");
      return INIT_PARAMETERS_INCORRECT;
   }

   CreateIndicators();
   ResetDailyState();
   UpdatePanel();
   return INIT_SUCCEEDED;
}

void OnDeinit(const int reason)
{
   if(hFast != INVALID_HANDLE) IndicatorRelease(hFast);
   if(hTrend != INVALID_HANDLE) IndicatorRelease(hTrend);
   if(hSlow != INVALID_HANDLE) IndicatorRelease(hSlow);
   if(hRSI != INVALID_HANDLE) IndicatorRelease(hRSI);
   if(hATR != INVALID_HANDLE) IndicatorRelease(hATR);
   ObjectDelete(0, g_panel);
}

void OnTick()
{
   if(!CreateIndicators())
      return;

   ManageTrailing();
   UpdatePanel();

   if(!IsNewBar() || !DailyRiskAllowed() || HasOurPosition())
      return;

   int bars_needed = InpSlowEMA + 10;
   if(Bars(_Symbol, InpSignalTimeframe) < bars_needed)
      return;

   double fast1, fast2, trend1, slow1, rsi1, atr1;
   if(!ReadValue(hFast, 1, fast1) || !ReadValue(hFast, 2, fast2) ||
      !ReadValue(hTrend, 1, trend1) || !ReadValue(hSlow, 1, slow1) ||
      !ReadValue(hRSI, 1, rsi1) || !ReadValue(hATR, 1, atr1) || atr1 <= 0.0)
      return;

   double close1 = iClose(_Symbol, InpSignalTimeframe, 1);
   double close2 = iClose(_Symbol, InpSignalTimeframe, 2);
   if(close1 <= 0.0 || close2 <= 0.0)
      return;

   bool up_trend = (close1 > trend1 && trend1 > slow1);
   bool down_trend = (close1 < trend1 && trend1 < slow1);
   bool bullish_pullback = (close2 <= fast2 && close1 > fast1);
   bool bearish_pullback = (close2 >= fast2 && close1 < fast1);

   double buy_rsi_min = (InpMode == MADAR_FAST_SCALPING ? InpFastBuyRSI : 50.0);
   double sell_rsi_max = (InpMode == MADAR_FAST_SCALPING ? InpFastSellRSI : 50.0);

   if(InpAllowBuy && up_trend && bullish_pullback && rsi1 >= buy_rsi_min)
      SendEntry(ORDER_TYPE_BUY, atr1);
   else if(InpAllowSell && down_trend && bearish_pullback && rsi1 <= sell_rsi_max)
      SendEntry(ORDER_TYPE_SELL, atr1);
}
//+------------------------------------------------------------------+
