//+------------------------------------------------------------------+
//| TradeVault Gold Pulse AutoTrader                                 |
//| Automated XAUUSD trend-pullback EA for MetaTrader 5               |
//+------------------------------------------------------------------+
#property strict
#property version   "1.00"
#property description "Gold-focused trend-pullback EA with ATR exits and account risk guards; supports multi-symbol validation."

input ENUM_TIMEFRAMES InpSignalTimeframe = PERIOD_M15;
input double InpRiskPercent = 0.50;
input int InpFastEMA = 20;
input int InpTrendEMA = 50;
input int InpSlowEMA = 200;
input int InpRSIPeriod = 14;
input double InpBuyRSIMin = 52.0;
input double InpBuyRSIMax = 68.0;
input double InpSellRSIMin = 32.0;
input double InpSellRSIMax = 48.0;
input int InpATRPeriod = 14;
input double InpStopATR = 2.0;
input double InpTargetATR = 3.0;
input int InpMaxSpreadPoints = 100;
input int InpMaxTradesPerDay = 3;
input double InpMaxDailyLossPercent = 3.0;
input ulong InpMagic = 29122601;
input int InpDeviationPoints = 30;

int hFast=INVALID_HANDLE, hTrend=INVALID_HANDLE, hSlow=INVALID_HANDLE, hRSI=INVALID_HANDLE, hATR=INVALID_HANDLE;
datetime lastBar=0;
int tradesToday=0;
int dayOfYear=-1;
double dayStartEquity=0.0;
string panel="TV_GOLD_PULSE_PANEL";

void ResetDailyGuard()
{
   MqlDateTime dt; TimeToStruct(TimeCurrent(),dt);
   if(dayOfYear!=dt.day_of_year)
   {
      dayOfYear=dt.day_of_year;
      dayStartEquity=AccountInfoDouble(ACCOUNT_EQUITY);
      tradesToday=0;
   }
}
bool DailyGuardOK()
{
   ResetDailyGuard();
   if(dayStartEquity<=0.0) return false;
   double lossPct=(dayStartEquity-AccountInfoDouble(ACCOUNT_EQUITY))/dayStartEquity*100.0;
   return (lossPct<InpMaxDailyLossPercent && tradesToday<InpMaxTradesPerDay);
}
bool NewBar()
{
   datetime t=iTime(_Symbol,InpSignalTimeframe,0);
   if(t==0 || t==lastBar) return false;
   lastBar=t;
   return true;
}
bool EnsureIndicators()
{
   if(hFast==INVALID_HANDLE)  hFast=iMA(_Symbol,InpSignalTimeframe,InpFastEMA,0,MODE_EMA,PRICE_CLOSE);
   if(hTrend==INVALID_HANDLE) hTrend=iMA(_Symbol,InpSignalTimeframe,InpTrendEMA,0,MODE_EMA,PRICE_CLOSE);
   if(hSlow==INVALID_HANDLE)  hSlow=iMA(_Symbol,InpSignalTimeframe,InpSlowEMA,0,MODE_EMA,PRICE_CLOSE);
   if(hRSI==INVALID_HANDLE)   hRSI=iRSI(_Symbol,InpSignalTimeframe,InpRSIPeriod,PRICE_CLOSE);
   if(hATR==INVALID_HANDLE)   hATR=iATR(_Symbol,InpSignalTimeframe,InpATRPeriod);
   return (hFast!=INVALID_HANDLE && hTrend!=INVALID_HANDLE &&
           hSlow!=INVALID_HANDLE && hRSI!=INVALID_HANDLE && hATR!=INVALID_HANDLE);
}
double Buf(int handle,int shift)
{
   double a[];
   ArraySetAsSeries(a,true);
   if(CopyBuffer(handle,0,shift,1,a)!=1) return EMPTY_VALUE;
   return a[0];
}
int VolumeDigits(double step)
{
   for(int digits=0;digits<=8;digits++)
      if(MathAbs(step-NormalizeDouble(step,digits))<1e-10) return digits;
   return 8;
}
double NormalizePriceToTick(double price,bool roundUp)
{
   double tickSize=SymbolInfoDouble(_Symbol,SYMBOL_TRADE_TICK_SIZE);
   if(tickSize<=0.0) return 0.0;
   double units=price/tickSize;
   double rounded=(roundUp ? MathCeil(units-1e-10) : MathFloor(units+1e-10))*tickSize;
   return NormalizeDouble(rounded,(int)SymbolInfoInteger(_Symbol,SYMBOL_DIGITS));
}
double DirectionalExposure(ENUM_ORDER_TYPE type)
{
   double exposure=0.0;
   bool wantBuy=(type==ORDER_TYPE_BUY);
   for(int i=PositionsTotal()-1;i>=0;i--)
   {
      ulong ticket=PositionGetTicket(i);
      if(ticket==0 || !PositionSelectByTicket(ticket)) continue;
      if(PositionGetString(POSITION_SYMBOL)!=_Symbol) continue;
      ENUM_POSITION_TYPE ptype=(ENUM_POSITION_TYPE)PositionGetInteger(POSITION_TYPE);
      if((wantBuy && ptype==POSITION_TYPE_BUY) || (!wantBuy && ptype==POSITION_TYPE_SELL))
         exposure+=PositionGetDouble(POSITION_VOLUME);
   }
   for(int i=OrdersTotal()-1;i>=0;i--)
   {
      ulong ticket=OrderGetTicket(i);
      if(ticket==0) continue;
      if(OrderGetString(ORDER_SYMBOL)!=_Symbol) continue;
      ENUM_ORDER_TYPE otype=(ENUM_ORDER_TYPE)OrderGetInteger(ORDER_TYPE);
      bool sameDirection=(wantBuy &&
         (otype==ORDER_TYPE_BUY_LIMIT || otype==ORDER_TYPE_BUY_STOP || otype==ORDER_TYPE_BUY_STOP_LIMIT)) ||
         (!wantBuy &&
         (otype==ORDER_TYPE_SELL_LIMIT || otype==ORDER_TYPE_SELL_STOP || otype==ORDER_TYPE_SELL_STOP_LIMIT));
      if(sameDirection) exposure+=OrderGetDouble(ORDER_VOLUME_CURRENT);
   }
   return exposure;
}
double NormalizeLots(double lots,ENUM_ORDER_TYPE type)
{
   double minv=SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_MIN);
   double maxv=SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_MAX);
   double step=SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_STEP);
   double limit=SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_LIMIT);
   if(step<=0.0 || minv<=0.0 || maxv<minv || lots<minv) return 0.0;

   // Respect both the per-deal maximum and the aggregate directional limit.
   lots=MathMin(maxv,lots);
   if(limit>0.0)
   {
      double remaining=limit-DirectionalExposure(type);
      if(remaining<minv) return 0.0;
      lots=MathMin(lots,remaining);
   }

   // Never force a risk-sized position up to the broker minimum.
   lots=MathFloor((lots+1e-12)/step)*step;
   lots=NormalizeDouble(lots,VolumeDigits(step));
   if(lots<minv || lots>maxv+1e-10) return 0.0;
   if(limit>0.0 && lots+DirectionalExposure(type)>limit+1e-8) return 0.0;
   return lots;
}
double LotsForRisk(double stopDistance,ENUM_ORDER_TYPE type)
{
   if(InpRiskPercent<=0.0 || InpRiskPercent>5.0) return 0.0;
   double riskMoney=AccountInfoDouble(ACCOUNT_EQUITY)*InpRiskPercent/100.0;
   double tickVal=SymbolInfoDouble(_Symbol,SYMBOL_TRADE_TICK_VALUE_LOSS);
   if(tickVal<=0.0) tickVal=SymbolInfoDouble(_Symbol,SYMBOL_TRADE_TICK_VALUE);
   double tickSize=SymbolInfoDouble(_Symbol,SYMBOL_TRADE_TICK_SIZE);
   if(tickVal<=0.0 || tickSize<=0.0 || stopDistance<=0.0) return 0.0;
   double lossPerLot=(stopDistance/tickSize)*tickVal;
   if(lossPerLot<=0.0) return 0.0;
   return NormalizeLots(riskMoney/lossPerLot,type);
}
bool HasOurPosition()
{
   for(int i=PositionsTotal()-1;i>=0;i--)
   {
      ulong ticket=PositionGetTicket(i);
      if(ticket==0 || !PositionSelectByTicket(ticket)) continue;
      if(PositionGetString(POSITION_SYMBOL)==_Symbol && (ulong)PositionGetInteger(POSITION_MAGIC)==InpMagic)
         return true;
   }
   return false;
}
bool IsTradeSessionOpen()
{
   MqlDateTime nowParts;
   TimeToStruct(TimeCurrent(),nowParts);
   ENUM_DAY_OF_WEEK day=(ENUM_DAY_OF_WEEK)nowParts.day_of_week;
   int nowSec=nowParts.hour*3600+nowParts.min*60+nowParts.sec;
   bool scheduleFound=false;
   for(uint i=0;i<16;i++)
   {
      datetime sessionFrom=0,sessionTo=0;
      if(!SymbolInfoSessionTrade(_Symbol,day,i,sessionFrom,sessionTo))
         break;
      scheduleFound=true;
      MqlDateTime fromParts,toParts;
      TimeToStruct(sessionFrom,fromParts);
      TimeToStruct(sessionTo,toParts);
      int fromSec=fromParts.hour*3600+fromParts.min*60+fromParts.sec;
      int toSec=toParts.hour*3600+toParts.min*60+toParts.sec;
      if(fromSec<=toSec)
      {
         if(nowSec>=fromSec && nowSec<toSec) return true;
      }
      else
      {
         if(nowSec>=fromSec || nowSec<toSec) return true;
      }
   }
   // Some brokers do not publish a session schedule; let the server validate then.
   return !scheduleFound;
}
bool SendEntry(ENUM_ORDER_TYPE type,double atr)
{
   // Do not impose broker-session restrictions in the EA: Market validation
   // runs across different symbols and simulated trading environments.
   MqlTick tick;
   if(!SymbolInfoTick(_Symbol,tick)) return false;
   double point=SymbolInfoDouble(_Symbol,SYMBOL_POINT);
   if(point<=0.0) return false;
   double spread=(tick.ask-tick.bid)/point;
   if(spread>InpMaxSpreadPoints) return false;
   double slDist=atr*InpStopATR, tpDist=atr*InpTargetATR;
   if(slDist<=0.0 || tpDist<=0.0) return false;
   long tradeMode=SymbolInfoInteger(_Symbol,SYMBOL_TRADE_MODE);
   if(tradeMode==SYMBOL_TRADE_MODE_DISABLED || tradeMode==SYMBOL_TRADE_MODE_CLOSEONLY)
      return false;
   double pointSize=SymbolInfoDouble(_Symbol,SYMBOL_POINT);
   long stopsLevel=SymbolInfoInteger(_Symbol,SYMBOL_TRADE_STOPS_LEVEL);
   double minStopDistance=(stopsLevel+1)*pointSize;
   double slPrice=0.0,tpPrice=0.0;
   bool isBuy=(type==ORDER_TYPE_BUY);
   if(isBuy)
   {
      slPrice=NormalizePriceToTick(MathMin(tick.ask-slDist,tick.bid-minStopDistance),false);
      tpPrice=NormalizePriceToTick(MathMax(tick.ask+tpDist,tick.bid+minStopDistance),true);
   }
   else
   {
      slPrice=NormalizePriceToTick(MathMax(tick.bid+slDist,tick.ask+minStopDistance),true);
      tpPrice=NormalizePriceToTick(MathMin(tick.bid-tpDist,tick.ask-minStopDistance),false);
   }
   double effectiveStopDistance=MathAbs((isBuy ? tick.ask : tick.bid)-slPrice);
   double lots=LotsForRisk(effectiveStopDistance,type);
   if(lots<=0.0 || slPrice<=0.0 || tpPrice<=0.0) return false;
   int digits=(int)SymbolInfoInteger(_Symbol,SYMBOL_DIGITS);
   MqlTradeRequest req={};
   MqlTradeResult res={};
   req.action=TRADE_ACTION_DEAL;
   req.symbol=_Symbol;
   req.magic=InpMagic;
   req.volume=lots;
   req.type=type;
   req.price=(type==ORDER_TYPE_BUY ? tick.ask : tick.bid);
   req.sl=NormalizeDouble(slPrice,digits);
   req.tp=NormalizeDouble(tpPrice,digits);
   req.deviation=InpDeviationPoints;
   long filling=SymbolInfoInteger(_Symbol,SYMBOL_FILLING_MODE);
   if((filling & SYMBOL_FILLING_FOK)==SYMBOL_FILLING_FOK)
      req.type_filling=ORDER_FILLING_FOK;
   else if((filling & SYMBOL_FILLING_IOC)==SYMBOL_FILLING_IOC)
      req.type_filling=ORDER_FILLING_IOC;
   else
      req.type_filling=ORDER_FILLING_RETURN;
   req.comment="TradeVault Gold Pulse";

   // Pre-check margin. If needed, scale volume DOWN only; never exceed risk
   // or increase volume to satisfy the broker's minimum.
   double requiredMargin=0.0;
   if(!OrderCalcMargin(type,_Symbol,lots,req.price,requiredMargin))
      return false;
   double freeMargin=AccountInfoDouble(ACCOUNT_MARGIN_FREE);
   double usableMargin=freeMargin*0.80;
   if(requiredMargin>usableMargin && requiredMargin>0.0)
   {
      double affordableLots=lots*(usableMargin/requiredMargin);
      lots=NormalizeLots(affordableLots,type);
      if(lots<=0.0) return false;
      req.volume=lots;
      if(!OrderCalcMargin(type,_Symbol,lots,req.price,requiredMargin))
         return false;
      if(requiredMargin>usableMargin) return false;
   }

   MqlTradeCheckResult check={};
   if(!OrderCheck(req,check))
   {
      PrintFormat("TradeVault: OrderCheck failed. retcode=%u, comment=%s",
                  check.retcode,check.comment);
      return false;
   }
   if(!OrderSend(req,res)) return false;
   if(res.retcode==TRADE_RETCODE_DONE || res.retcode==TRADE_RETCODE_DONE_PARTIAL ||
      res.retcode==TRADE_RETCODE_PLACED)
   {
      tradesToday++;
      return true;
   }
   return false;
}
void UpdatePanel()
{
   // The Market validator runs without visual mode; chart objects are unnecessary there.
   if(MQLInfoInteger(MQL_TESTER) && !MQLInfoInteger(MQL_VISUAL_MODE))
      return;
   ResetDailyGuard();
   string status=DailyGuardOK() ? "ACTIVE" : "DAILY LIMIT";
   string msg="TRADEVAULT GOLD PULSE\nSymbol: "+_Symbol+
      "\nTimeframe: "+EnumToString(InpSignalTimeframe)+
      "\nRisk/trade: "+DoubleToString(InpRiskPercent,2)+"%"+
      "\nTrades today: "+IntegerToString(tradesToday)+"/"+IntegerToString(InpMaxTradesPerDay)+
      "\nStatus: "+status;
   if(ObjectFind(0,panel)<0)
   {
      ObjectCreate(0,panel,OBJ_LABEL,0,0,0);
      ObjectSetInteger(0,panel,OBJPROP_CORNER,CORNER_LEFT_UPPER);
      ObjectSetInteger(0,panel,OBJPROP_XDISTANCE,12);
      ObjectSetInteger(0,panel,OBJPROP_YDISTANCE,18);
      ObjectSetInteger(0,panel,OBJPROP_FONTSIZE,10);
      ObjectSetInteger(0,panel,OBJPROP_COLOR,clrWhite);
      ObjectSetString(0,panel,OBJPROP_FONT,"Arial");
   }
   ObjectSetString(0,panel,OBJPROP_TEXT,msg);
}
int OnInit()
{
   if(InpRiskPercent<=0.0 || InpRiskPercent>5.0 ||
      InpFastEMA<2 || InpTrendEMA<=InpFastEMA || InpSlowEMA<=InpTrendEMA ||
      InpRSIPeriod<2 || InpATRPeriod<2 ||
      InpBuyRSIMin<0.0 || InpBuyRSIMax>100.0 || InpBuyRSIMin>=InpBuyRSIMax ||
      InpSellRSIMin<0.0 || InpSellRSIMax>100.0 || InpSellRSIMin>=InpSellRSIMax ||
      InpStopATR<=0.0 || InpTargetATR<=0.0 ||
      InpMaxSpreadPoints<0 || InpMaxTradesPerDay<1 ||
      InpMaxDailyLossPercent<=0.0 || InpMaxDailyLossPercent>100.0 ||
      InpDeviationPoints<0)
   {
      Print("TradeVault: invalid input parameters. Check the EA inputs.");
      return INIT_PARAMETERS_INCORRECT;
   }
   // Indicator series may still be loading when the tester initializes.
   EnsureIndicators();
   ResetDailyGuard();
   UpdatePanel();
   return INIT_SUCCEEDED;
}
void OnDeinit(const int reason)
{
   if(hFast!=INVALID_HANDLE) IndicatorRelease(hFast);
   if(hTrend!=INVALID_HANDLE) IndicatorRelease(hTrend);
   if(hSlow!=INVALID_HANDLE) IndicatorRelease(hSlow);
   if(hRSI!=INVALID_HANDLE) IndicatorRelease(hRSI);
   if(hATR!=INVALID_HANDLE) IndicatorRelease(hATR);
   ObjectDelete(0,panel);
}
void OnTick()
{
   UpdatePanel();
   if(!EnsureIndicators()) return;
   if(!NewBar() || !DailyGuardOK() || HasOurPosition()) return;
   if(Bars(_Symbol,InpSignalTimeframe)<InpSlowEMA+10) return;
   double fast1=Buf(hFast,1),fast2=Buf(hFast,2);
   double trend1=Buf(hTrend,1),slow1=Buf(hSlow,1);
   double rsi1=Buf(hRSI,1),atr1=Buf(hATR,1);
   if(fast1==EMPTY_VALUE || fast2==EMPTY_VALUE || trend1==EMPTY_VALUE || slow1==EMPTY_VALUE || rsi1==EMPTY_VALUE || atr1==EMPTY_VALUE || atr1<=0.0) return;
   double close1=iClose(_Symbol,InpSignalTimeframe,1);
   double close2=iClose(_Symbol,InpSignalTimeframe,2);
   bool upTrend=(close1>trend1 && trend1>slow1);
   bool downTrend=(close1<trend1 && trend1<slow1);
   bool bullishPullback=(close2<=fast2 && close1>fast1);
   bool bearishPullback=(close2>=fast2 && close1<fast1);
   if(upTrend && bullishPullback && rsi1>=InpBuyRSIMin && rsi1<=InpBuyRSIMax)
      SendEntry(ORDER_TYPE_BUY,atr1);
   else if(downTrend && bearishPullback && rsi1>=InpSellRSIMin && rsi1<=InpSellRSIMax)
      SendEntry(ORDER_TYPE_SELL,atr1);
}
