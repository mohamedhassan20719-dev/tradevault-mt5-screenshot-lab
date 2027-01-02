//+------------------------------------------------------------------+
//| TradeVault Smart Manager Pro - MT5                               |
//| Position manager: risk-based lot estimate + automatic break-even |
//| This EA manages existing positions; it does not open trades.      |
//+------------------------------------------------------------------+
#property strict
#property version   "1.01"
#property description "TradeVault Smart Manager Pro: break-even manager and risk lot calculator."

input double InpRiskPercent          = 1.0;   // Risk % used by the lot-size calculator
input int    InpStopLossPoints       = 300;   // Assumed stop distance for lot calculation (points)
input int    InpBreakEvenTrigger     = 300;   // Move SL to break-even after this profit (points)
input int    InpBreakEvenOffset      = 5;     // Lock-in offset beyond entry (points)
input long   InpMagicNumber          = 0;     // 0 = manage all magic numbers
input bool   InpManageManualTrades   = true;  // Include manual trades (magic 0)
input bool   InpManageCurrentSymbol  = true;  // Only manage chart symbol
input bool   InpShowPanel            = true;  // Show information panel
input int    InpSlippagePoints       = 20;    // Retained for configuration compatibility

string PANEL_NAME = "TVSM_PANEL";

double NormalizeVolumeToStep(const string symbol, double volume)
{
   double vmin = SymbolInfoDouble(symbol, SYMBOL_VOLUME_MIN);
   double vmax = SymbolInfoDouble(symbol, SYMBOL_VOLUME_MAX);
   double step = SymbolInfoDouble(symbol, SYMBOL_VOLUME_STEP);
   if(step <= 0.0 || vmin <= 0.0 || vmax < vmin) return 0.0;
   if(volume < vmin) return 0.0;

   volume = MathMin(vmax, volume);
   volume = MathFloor((volume + 1e-12) / step) * step;
   if(volume < vmin) return 0.0;

   int digits = 0;
   double scaled = step;
   while(digits < 8 && MathAbs(scaled - MathRound(scaled)) > 1e-8)
   {
      scaled *= 10.0;
      digits++;
   }
   return NormalizeDouble(volume, digits);
}

double CalculateSuggestedLot(const string symbol)
{
   if(InpRiskPercent <= 0.0 || InpStopLossPoints <= 0) return 0.0;

   double equity = AccountInfoDouble(ACCOUNT_EQUITY);
   double risk_money = equity * InpRiskPercent / 100.0;

   double tick_value = SymbolInfoDouble(symbol, SYMBOL_TRADE_TICK_VALUE_LOSS);
   if(tick_value <= 0.0)
      tick_value = SymbolInfoDouble(symbol, SYMBOL_TRADE_TICK_VALUE);

   double tick_size = SymbolInfoDouble(symbol, SYMBOL_TRADE_TICK_SIZE);
   double point = SymbolInfoDouble(symbol, SYMBOL_POINT);
   if(tick_value <= 0.0 || tick_size <= 0.0 || point <= 0.0) return 0.0;

   double loss_per_lot = ((double)InpStopLossPoints * point / tick_size) * tick_value;
   if(loss_per_lot <= 0.0) return 0.0;

   return NormalizeVolumeToStep(symbol, risk_money / loss_per_lot);
}

bool IsPositionInScope(const string symbol, const long magic)
{
   if(InpManageCurrentSymbol && symbol != _Symbol) return false;
   if(InpMagicNumber != 0) return (magic == InpMagicNumber);
   if(!InpManageManualTrades && magic == 0) return false;
   return true;
}

bool ModifyPositionSLTP(const ulong ticket, const string symbol, const double sl, const double tp)
{
   MqlTradeRequest request = {};
   MqlTradeCheckResult check = {};
   MqlTradeResult result = {};

   request.action = TRADE_ACTION_SLTP;
   request.position = ticket;
   request.symbol = symbol;
   request.sl = sl;
   request.tp = tp;
   request.deviation = (ulong)MathMax(0, InpSlippagePoints);

   // Respect broker stop/freeze levels before submitting a modification.
   double point = SymbolInfoDouble(symbol, SYMBOL_POINT);
   double bid = SymbolInfoDouble(symbol, SYMBOL_BID);
   double ask = SymbolInfoDouble(symbol, SYMBOL_ASK);
   long stops = SymbolInfoInteger(symbol, SYMBOL_TRADE_STOPS_LEVEL);
   long freeze = SymbolInfoInteger(symbol, SYMBOL_TRADE_FREEZE_LEVEL);
   double min_distance = (double)MathMax(stops, freeze) * point;
   ENUM_POSITION_TYPE type = (ENUM_POSITION_TYPE)PositionGetInteger(POSITION_TYPE);
   if(point <= 0.0) return false;
   if(type == POSITION_TYPE_BUY && sl > 0.0 && sl > bid - min_distance) return false;
   if(type == POSITION_TYPE_SELL && sl > 0.0 && sl < ask + min_distance) return false;

   if(!OrderCheck(request, check))
   {
      PrintFormat("TradeVault: OrderCheck failed for position %I64u, retcode=%u, comment=%s",
                  ticket, check.retcode, check.comment);
      return false;
   }
   if(!OrderSend(request, result))
   {
      PrintFormat("TradeVault: OrderSend failed for position %I64u, error=%d",
                  ticket, GetLastError());
      return false;
   }
   if(result.retcode != TRADE_RETCODE_DONE && result.retcode != TRADE_RETCODE_NO_CHANGES)
   {
      PrintFormat("TradeVault: position modification rejected for %I64u, retcode=%u, comment=%s",
                  ticket, result.retcode, result.comment);
      return false;
   }
   return true;
}

void ManageBreakEven()
{
   for(int i = PositionsTotal() - 1; i >= 0; --i)
   {
      ulong ticket = PositionGetTicket(i);
      if(ticket == 0 || !PositionSelectByTicket(ticket)) continue;

      string symbol = PositionGetString(POSITION_SYMBOL);
      long magic = PositionGetInteger(POSITION_MAGIC);
      if(!IsPositionInScope(symbol, magic)) continue;

      ENUM_POSITION_TYPE type = (ENUM_POSITION_TYPE)PositionGetInteger(POSITION_TYPE);
      double open_price = PositionGetDouble(POSITION_PRICE_OPEN);
      double current_sl = PositionGetDouble(POSITION_SL);
      double current_tp = PositionGetDouble(POSITION_TP);

      double point = SymbolInfoDouble(symbol, SYMBOL_POINT);
      int digits = (int)SymbolInfoInteger(symbol, SYMBOL_DIGITS);
      if(point <= 0.0) continue;

      double bid = SymbolInfoDouble(symbol, SYMBOL_BID);
      double ask = SymbolInfoDouble(symbol, SYMBOL_ASK);
      double trigger = InpBreakEvenTrigger * point;
      double offset = InpBreakEvenOffset * point;

      if(type == POSITION_TYPE_BUY)
      {
         if(bid - open_price < trigger) continue;
         double new_sl = NormalizeDouble(open_price + offset, digits);
         if(current_sl == 0.0 || current_sl < new_sl)
            ModifyPositionSLTP(ticket, symbol, new_sl, current_tp);
      }
      else if(type == POSITION_TYPE_SELL)
      {
         if(open_price - ask < trigger) continue;
         double new_sl = NormalizeDouble(open_price - offset, digits);
         if(current_sl == 0.0 || current_sl > new_sl)
            ModifyPositionSLTP(ticket, symbol, new_sl, current_tp);
      }
   }
}

void UpdatePanel()
{
   if(!InpShowPanel) return;

   double lot = CalculateSuggestedLot(_Symbol);
   string text =
      "TradeVault Smart Manager Pro\n" +
      "Symbol: " + _Symbol + "\n" +
      "Risk setting: " + DoubleToString(InpRiskPercent, 2) + "%\n" +
      "SL assumption: " + IntegerToString(InpStopLossPoints) + " points\n" +
      "Suggested lot: " + DoubleToString(lot, 2) + "\n" +
      "Break-even trigger: " + IntegerToString(InpBreakEvenTrigger) + " points\n" +
      "Status: managing existing positions";

   if(ObjectFind(0, PANEL_NAME) < 0)
   {
      ObjectCreate(0, PANEL_NAME, OBJ_LABEL, 0, 0, 0);
      ObjectSetInteger(0, PANEL_NAME, OBJPROP_CORNER, CORNER_LEFT_UPPER);
      ObjectSetInteger(0, PANEL_NAME, OBJPROP_XDISTANCE, 12);
      ObjectSetInteger(0, PANEL_NAME, OBJPROP_YDISTANCE, 18);
      ObjectSetInteger(0, PANEL_NAME, OBJPROP_FONTSIZE, 10);
      ObjectSetString(0, PANEL_NAME, OBJPROP_FONT, "Arial");
      ObjectSetInteger(0, PANEL_NAME, OBJPROP_COLOR, clrWhite);
   }
   ObjectSetString(0, PANEL_NAME, OBJPROP_TEXT, text);
}

int OnInit()
{
   UpdatePanel();
   return(INIT_SUCCEEDED);
}

void OnDeinit(const int reason)
{
   ObjectDelete(0, PANEL_NAME);
}

void OnTick()
{
   ManageBreakEven();
   UpdatePanel();
}
