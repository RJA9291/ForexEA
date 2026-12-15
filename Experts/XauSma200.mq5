//+------------------------------------------------------------------+
//| XauSma200.mq5                                                    |
//| XAUUSD long-only trend filter on D1: hold while the last closed  |
//| daily bar is above its 200-day average, stay flat otherwise.     |
//| Size targets a fixed annual volatility; notional never exceeds   |
//| InpMaxLeverage x equity. DEMO accounts only unless overridden.   |
//+------------------------------------------------------------------+
#property copyright "RJA9291"
#property link      "https://github.com/RJA9291/ForexEA"
#property version   "1.00"

#include <Trade/Trade.mqh>
#include <XauStats.mqh>

input group "Signal (D1)"
input int    InpSmaPeriod       = 200;
input int    InpTradeHour       = 2;     // Server hour for the daily decision (avoids the rollover spread)

input group "Size"
input double InpTargetVolPct    = 10.0;  // Target annual volatility (% of equity)
input int    InpVolDays         = 60;    // Days used to measure volatility
input double InpMaxLeverage     = 1.0;   // Cap: position notional / equity
input bool   InpForceMinLot     = false; // Trade the minimum lot even when it exceeds the size above

input group "Protection"
input double InpDisasterSLPct   = 0.0;   // Emergency stop below entry (% of price, 0 = off)
input double InpKillSwitchDDPct = 20.0;  // Close and halt when equity falls this far below its peak
input int    InpMaxSpreadPoints = 150;   // Postpone entry while the spread is wider

input group "General"
input ulong  InpMagic           = 920301;
input bool   InpAllowRealAccount = false; // Not validated for real money
input bool   InpShowStatus      = true;

CTrade   trade;
int      hSma = INVALID_HANDLE;
datetime doneDay = 0;
string   peakVar;
bool     halted = false;
string   note = "";
double   statPeak = 0, statMaxDD = 0;   // floating equity, for the tester report
int      skippedMinLot = 0, daysLong = 0, daysTotal = 0;

//+------------------------------------------------------------------+
int OnInit()
  {
   if(StringFind(_Symbol, "XAU") < 0 && StringFind(_Symbol, "GOLD") < 0)
     {
      Print("XauSma200: attach to XAUUSD/GOLD only (symbol is ", _Symbol, ")");
      return INIT_PARAMETERS_INCORRECT;
     }
   if(InpSmaPeriod < 2 || InpVolDays < 10 || InpTargetVolPct <= 0 || InpMaxLeverage <= 0 ||
      InpTradeHour < 0 || InpTradeHour > 23 || InpKillSwitchDDPct <= 0 ||
      InpDisasterSLPct < 0 || InpDisasterSLPct >= 100)
      return INIT_PARAMETERS_INCORRECT;
   if(AccountInfoInteger(ACCOUNT_TRADE_MODE) == ACCOUNT_TRADE_MODE_REAL && !InpAllowRealAccount)
     {
      Print("XauSma200: real account detected, EA refuses to run (demo only).");
      return INIT_FAILED;
     }

   hSma = iMA(_Symbol, PERIOD_D1, InpSmaPeriod, 0, MODE_SMA, PRICE_CLOSE);
   if(hSma == INVALID_HANDLE)
      return INIT_FAILED;

   trade.SetExpertMagicNumber(InpMagic);
   trade.SetTypeFillingBySymbol(_Symbol);
   trade.SetDeviationInPoints(50);

   // Equity peak survives restarts; delete this global variable (F3) to reset the kill switch.
   peakVar = StringFormat("XS2_peak_%I64u", InpMagic);
   if(!GlobalVariableCheck(peakVar))
      GlobalVariableSet(peakVar, AccountInfoDouble(ACCOUNT_EQUITY));

   PrintFormat("XauSma200 spec: contract %g minLot %g step %g spread %d | swap long %g short %g mode %d, triple day %d",
               SymbolInfoDouble(_Symbol, SYMBOL_TRADE_CONTRACT_SIZE), SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MIN),
               SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_STEP), (int)SymbolInfoInteger(_Symbol, SYMBOL_SPREAD),
               SymbolInfoDouble(_Symbol, SYMBOL_SWAP_LONG), SymbolInfoDouble(_Symbol, SYMBOL_SWAP_SHORT),
               (int)SymbolInfoInteger(_Symbol, SYMBOL_SWAP_MODE), (int)SymbolInfoInteger(_Symbol, SYMBOL_SWAP_ROLLOVER3DAYS));
   return INIT_SUCCEEDED;
  }

//+------------------------------------------------------------------+
void OnDeinit(const int reason)
  {
   if(MQLInfoInteger(MQL_TESTER))
     {
      XauPrintStats(InpMagic, "XS2");
      double swap = 0;
      if(HistorySelect(0, TimeCurrent() + 60))
         for(int i = HistoryDealsTotal() - 1; i >= 0; i--)
           {
            ulong d = HistoryDealGetTicket(i);
            if(d != 0 && (ulong)HistoryDealGetInteger(d, DEAL_MAGIC) == InpMagic)
               swap += HistoryDealGetDouble(d, DEAL_SWAP);
           }
      ulong t = FindPosition();
      if(t != 0) swap += PositionGetDouble(POSITION_SWAP);
      PrintFormat("XS2 equity: final %.2f, max floating drawdown %.1f%%, total swap %.2f, days long %d of %d, entries skipped (min lot) %d, halted %s",
                  AccountInfoDouble(ACCOUNT_EQUITY), 100.0 * statMaxDD, swap, daysLong, daysTotal, skippedMinLot,
                  halted ? "yes" : "no");
     }
   IndicatorRelease(hSma);
   Comment("");
  }

//+------------------------------------------------------------------+
//| Selects this EA's position; 0 when flat.                         |
//+------------------------------------------------------------------+
ulong FindPosition()
  {
   for(int i = PositionsTotal() - 1; i >= 0; i--)
     {
      ulong t = PositionGetTicket(i);
      if(t != 0 && PositionGetString(POSITION_SYMBOL) == _Symbol && (ulong)PositionGetInteger(POSITION_MAGIC) == InpMagic)
         return t;
     }
   return 0;
  }

//+------------------------------------------------------------------+
bool KillSwitchHit()
  {
   double eq = AccountInfoDouble(ACCOUNT_EQUITY);
   statPeak = MathMax(statPeak, eq);
   if(statPeak > 0) statMaxDD = MathMax(statMaxDD, (statPeak - eq) / statPeak);

   double peak = GlobalVariableGet(peakVar);
   if(eq > peak) { GlobalVariableSet(peakVar, eq); peak = eq; }
   bool hit = peak > 0 && eq <= peak * (1.0 - InpKillSwitchDDPct / 100.0);
   if(hit && !halted)
      PrintFormat("XauSma200 KILL SWITCH: equity %.2f is %.1f%% below peak %.2f. Halted; delete global variable %s to reset.",
                  eq, InpKillSwitchDDPct, peak, peakVar);
   halted = halted || hit;
   return halted;
  }

//+------------------------------------------------------------------+
//| Annualised volatility of closed daily bars, as a fraction.       |
//+------------------------------------------------------------------+
double AnnualVol()
  {
   double c[];
   if(CopyClose(_Symbol, PERIOD_D1, 1, InpVolDays + 1, c) != InpVolDays + 1)
      return 0;
   double sum = 0, sq = 0;
   for(int i = 1; i <= InpVolDays; i++)
     {
      double r = c[i] / c[i - 1] - 1.0;
      sum += r;
      sq  += r * r;
     }
   double mean = sum / InpVolDays;
   return MathSqrt(MathMax(0.0, sq / InpVolDays - mean * mean) * 252.0);
  }

//+------------------------------------------------------------------+
double TargetLots(const double price)
  {
   double vol = AnnualVol();
   double contract = SymbolInfoDouble(_Symbol, SYMBOL_TRADE_CONTRACT_SIZE);
   double step = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_STEP);
   double minLot = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MIN);
   if(vol <= 0 || contract <= 0 || step <= 0 || price <= 0)
      return 0;
   double leverage = MathMin(InpTargetVolPct / 100.0 / vol, InpMaxLeverage);
   double lots = MathFloor(AccountInfoDouble(ACCOUNT_EQUITY) * leverage / (price * contract) / step) * step;
   if(lots < minLot)
     {
      if(!InpForceMinLot)
        {
         skippedMinLot++;
         note = StringFormat("Skipped: %.2f lot notional %.0f exceeds target size", minLot, minLot * contract * price);
         return 0;
        }
      lots = minLot;
     }
   lots = MathMin(lots, SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MAX));
   double margin;
   if(!OrderCalcMargin(ORDER_TYPE_BUY, _Symbol, lots, price, margin) || margin > AccountInfoDouble(ACCOUNT_MARGIN_FREE))
     {
      note = "Skipped: not enough free margin";
      return 0;
     }
   return NormalizeDouble(lots, 2);
  }

//+------------------------------------------------------------------+
//| One decision per day. Returns false when it must be retried.     |
//+------------------------------------------------------------------+
bool DailyDecision()
  {
   double sma[];
   double close = iClose(_Symbol, PERIOD_D1, 1);
   if(Bars(_Symbol, PERIOD_D1) < InpSmaPeriod + 2 || close <= 0 || CopyBuffer(hSma, 0, 1, 1, sma) != 1 || sma[0] <= 0)
     {
      note = "Waiting for D1 history";
      return false;
     }
   bool up = close > sma[0];
   ulong ticket = FindPosition();
   note = StringFormat("D1 close %.2f vs SMA%d %.2f -> %s", close, InpSmaPeriod, sma[0], up ? "LONG" : "FLAT");

   if(!up)
      return ticket == 0 || trade.PositionClose(ticket);
   if(ticket != 0)
      return true;
   if(SymbolInfoInteger(_Symbol, SYMBOL_SPREAD) > InpMaxSpreadPoints)
     {
      note += " | waiting for spread";
      return false;
     }
   double ask = SymbolInfoDouble(_Symbol, SYMBOL_ASK);
   double lots = TargetLots(ask);
   if(lots <= 0)
      return true;
   double sl = InpDisasterSLPct > 0 ? NormalizeDouble(ask * (1.0 - InpDisasterSLPct / 100.0), _Digits) : 0;
   return trade.Buy(lots, _Symbol, 0, sl, 0, "XS2 LONG");
  }

//+------------------------------------------------------------------+
void OnTick()
  {
   if(KillSwitchHit())
     {
      ulong t = FindPosition();
      static datetime lastTry = 0;
      if(t != 0 && TimeCurrent() - lastTry >= 60) { lastTry = TimeCurrent(); trade.PositionClose(t); }
      note = "KILL SWITCH - halted";
     }
   else
     {
      MqlDateTime dt;
      TimeToStruct(TimeCurrent(), dt);
      datetime day = iTime(_Symbol, PERIOD_D1, 0);
      static datetime nextTry = 0;
      if(day != doneDay && dt.hour >= InpTradeHour && TimeCurrent() >= nextTry)
        {
         nextTry = TimeCurrent() + 60;
         if(DailyDecision())
           {
            doneDay = day;
            daysTotal++;
            if(FindPosition() != 0) daysLong++;
           }
        }
     }
   if(InpShowStatus && !MQLInfoInteger(MQL_TESTER))
      Comment("XauSma200 | ", note);
  }
//+------------------------------------------------------------------+
