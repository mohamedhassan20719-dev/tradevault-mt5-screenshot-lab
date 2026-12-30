#property strict
#property version "1.00"
#property description "Sample pause/resume bridge for MT5 Smart Control Center"
input bool StartPaused = true;
bool paused = true;
int OnInit(){ paused=StartPaused; if(!GlobalVariableCheck("MT5SCC_PAUSED")) GlobalVariableSet("MT5SCC_PAUSED",paused?1.0:0.0); EventSetTimer(1); Print("Bridge ready; sample intentionally places no trades."); return INIT_SUCCEEDED; }
void OnDeinit(const int reason){ EventKillTimer(); }
void OnTimer(){ if(GlobalVariableCheck("MT5SCC_PAUSED")) paused=(GlobalVariableGet("MT5SCC_PAUSED")>0.5); }
void OnTick(){ if(paused) return; /* Add strategy logic here; no orders are sent by this sample. */ }