//+------------------------------------------------------------------+
//| XauStrategyLab.mq5                                               |
//| Backtest harness for candidate XAUUSD strategies. One strategy   |
//| per run (InpStrategy); all share the same risk, exits, regime    |
//| tagging and statistics, so results are directly comparable.     |
//|                                                                  |
//| BBMA (Oma Ally style, community rules - there is no official     |
//| written spec): Bollinger Bands 20/2, LWMA 5/10 of highs and      |
//| lows, EMA50, on H1.                                              |
//|   Reentry: after a CSA (close outside the band in the trend      |
//|   direction) within the last 20 bars, price pulls back into the  |
//|   MA5/MA10 band and the bar closes back in the trend direction   |
//|   on the correct side of the middle band -> trade with trend.    |
//|   Extreme: MA5 pokes outside the band, then a bar closes back    |
//|   inside against the move -> counter-trend trade.                |
//| S/R bounce (M15): previous-day high/low and $50 round numbers;   |
//| a rejection candle that touches a level and closes back on the  |
//| near side -> trade away from the level.                          |
//| Tokmat Shadow Entry (user's course notes, 2026-11-23): SnR zones |
//| are the shadows (wicks) of D1/H4 swing candles. When price       |
//| reaches a support zone, drop to M5: price must break two         |
//| resistances (close above the two latest M5 swing highs), then    |
//| buy on the pullback to the broken level. Mirror for sell. SL     |
//| beyond the lowest point since the zone touch, 20-80 pips (notes: |
//| SL 30-50 pips, RR 1:2-1:3). No martingale, no full margin.       |
//| VWAP set (Drysdale Trading Group reels, 2026-12-16), M5, session |
//| VWAP from the server day open, weighted by tick volume (spot     |
//| gold has no real volume):                                        |
//|   Fade: a bar pokes above the previous hour's high and closes    |
//|   back below it while above VWAP -> sell, target VWAP.           |
//|   AVWAP: anchor VWAP at today's latest impulse bar (range >=     |
//|   2.5 M5 ATR, body >= 70%); buy the first pullback that touches  |
//|   it and closes back above it in the impulse direction, TP 2R.   |
//|   Band: in a flat session (VWAP moved < 0.25 sigma in an hour) a |
//|   bar wicks through the 2-sigma band and closes back inside      |
//|   with a wick >= half its range -> trade back to VWAP.           |
//|   VWAP-target trades need at least InpMinRR reward.              |
//| Multi-timeframe (user's idea, 2026-12-16): trend on D1, H4 and   |
//| H1 = last closed bar above EMA50 above EMA200 (mirror for down); |
//| all InpMtfLevels timeframes must agree. M5 entry: a bar dips to  |
//| the M5 EMA20 and closes back above it as a bullish bar. SL below |
//| the lowest low of the last 6 M5 bars, TP InpTPR.                 |
//| SMC order block (2026-12-16), M15: a close above the latest      |
//| confirmed swing high (fractal 2) is a bullish break of structure.|
//| Its order block is the last bearish candle at or before the      |
//| lowest low of the 20 bars leading into the break; zone = that    |
//| candle's high-low. Buy limit at the zone high, SL below the zone |
//| low, TP InpTPR. Optional: the leg must leave a fair value gap,   |
//| and/or H4 trend (close > EMA50 > EMA200) must agree. The order   |
//| expires after 12 hours or at InpEndHour. Mirror for sells.       |
//+------------------------------------------------------------------+
#property copyright "RJA9291"
#property link      "https://github.com/RJA9291/ForexEA"
#property version   "1.30"

#include <Trade/Trade.mqh>
#include <XauRegime.mqh>
#include <XauStats.mqh>

enum LabStrategy
  {
   LAB_BBMA_REENTRY = 1,   // BBMA Reentry (H1, with trend)
   LAB_BBMA_EXTREME = 2,   // BBMA Extreme (H1, counter-trend)
   LAB_SR_BOUNCE    = 3,   // Support/Resistance bounce (M15)
   LAB_TOKMAT       = 4,   // Tokmat Shadow Entry (D1/H4 shadow zones, M5 break-2 + pullback)
   LAB_VWAP_FADE    = 5,   // Failed breakout back to VWAP (M5)
   LAB_AVWAP_PULL   = 6,   // Anchored VWAP pullback (M5)
   LAB_VWAP_BAND    = 7,   // VWAP 2-sigma band rejection in a flat session (M5)
   LAB_MTF_PULLBACK = 8,   // D1/H4/H1 trend agreement, M5 EMA20 pullback entry
   LAB_SMC_OB       = 9    // SMC order block after a break of structure (M15, limit entry)
  };

input LabStrategy InpStrategy   = LAB_BBMA_REENTRY;
input double InpRiskPercent     = 1.0;
input double InpTPR             = 2.0;   // take profit in R
input double InpBreakevenR      = 1.0;   // SL to entry at this R (0 = off)
input double InpSLBufferATR     = 0.2;   // extra SL distance beyond the structure (H1 ATR)
input double InpMinSLATR        = 0.3;
input double InpMaxSLATR        = 2.0;
input int    InpMaxTradesPerDay = 2;
input int    InpStartHour       = 8;     // server time; no new entries outside these hours
input int    InpEndHour         = 21;
input int    InpMaxSpreadPoints = 150;
input double InpSRTouchATR      = 0.15;  // how close a candle must come to a level (H1 ATR)
input double InpTkMinSLPips     = 20;    // Tokmat: SL distance floor (1 pip = 0.10)
input double InpTkMaxSLPips     = 80;    // Tokmat: skip the setup if the SL would be wider
input int    InpTkTouchHours    = 12;    // Tokmat: how long a zone touch stays valid
input ENUM_TIMEFRAMES InpTkTF  = PERIOD_M5; // Tokmat: entry timeframe (notes allow M1 or M5)
input double InpMinRR           = 1.0;   // VWAP target trades: skip if reward < this many R
input bool   InpObNeedFvg       = false; // SMC: the impulse leg must leave a fair value gap
input bool   InpObNeedH4Trend   = false; // SMC: H4 trend must agree with the break
input int    InpMtfLevels       = 3;     // MTF: 3 = D1+H4+H1 must agree, 1 = H1 only (control)
input ulong  InpMagic           = 920300;

CTrade     trade;
CXauRegime regime;
int hBB, hMa5H, hMa5L, hMa10H, hMa10L, hEma50, hAtrH1, hAtrM5, hEmaM5;
int hTf50[3], hTf200[3];
const ENUM_TIMEFRAMES MTF_TFS[3] = {PERIOD_H1, PERIOD_H4, PERIOD_D1};
datetime lastBar = 0;
string   tallyNames[];
int      tallyCounts[];

//+------------------------------------------------------------------+
ENUM_TIMEFRAMES SignalTF()
  {
   if(InpStrategy == LAB_TOKMAT) return InpTkTF;
   if(InpStrategy == LAB_SMC_OB) return PERIOD_M15;
   if(InpStrategy >= LAB_VWAP_FADE) return PERIOD_M5;   // VWAP set and MTF
   return InpStrategy == LAB_SR_BOUNCE ? PERIOD_M15 : PERIOD_H1;
  }
string StrategyName()
  {
   if(InpStrategy == LAB_BBMA_REENTRY) return "BBMA_REENTRY";
   if(InpStrategy == LAB_BBMA_EXTREME) return "BBMA_EXTREME";
   if(InpStrategy == LAB_TOKMAT) return "TOKMAT_SHADOW";
   if(InpStrategy == LAB_VWAP_FADE) return "VWAP_FADE";
   if(InpStrategy == LAB_AVWAP_PULL) return "AVWAP_PULL";
   if(InpStrategy == LAB_VWAP_BAND) return "VWAP_BAND";
   if(InpStrategy == LAB_SMC_OB) return StringFormat("SMC_OB%s%s", InpObNeedFvg ? "_FVG" : "", InpObNeedH4Trend ? "_H4" : "");
   if(InpStrategy == LAB_MTF_PULLBACK) return InpMtfLevels >= 3 ? "MTF_PULLBACK" : "MTF_H1ONLY";
   return "SR_BOUNCE";
  }

int OnInit()
  {
   hBB    = iBands(_Symbol, PERIOD_H1, 20, 0, 2.0, PRICE_CLOSE);
   hMa5H  = iMA(_Symbol, PERIOD_H1, 5, 0, MODE_LWMA, PRICE_HIGH);
   hMa5L  = iMA(_Symbol, PERIOD_H1, 5, 0, MODE_LWMA, PRICE_LOW);
   hMa10H = iMA(_Symbol, PERIOD_H1, 10, 0, MODE_LWMA, PRICE_HIGH);
   hMa10L = iMA(_Symbol, PERIOD_H1, 10, 0, MODE_LWMA, PRICE_LOW);
   hEma50 = iMA(_Symbol, PERIOD_H1, 50, 0, MODE_EMA, PRICE_CLOSE);
   hAtrH1 = iATR(_Symbol, PERIOD_H1, 14);
   hAtrM5 = iATR(_Symbol, PERIOD_M5, 14);
   hEmaM5 = iMA(_Symbol, PERIOD_M5, 20, 0, MODE_EMA, PRICE_CLOSE);
   for(int k = 0; k < 3; k++)
     {
      hTf50[k] = iMA(_Symbol, MTF_TFS[k], 50, 0, MODE_EMA, PRICE_CLOSE);
      hTf200[k] = iMA(_Symbol, MTF_TFS[k], 200, 0, MODE_EMA, PRICE_CLOSE);
      if(hTf50[k] == INVALID_HANDLE || hTf200[k] == INVALID_HANDLE) return INIT_FAILED;
     }
   if(InpMtfLevels < 1 || InpMtfLevels > 3 || hEmaM5 == INVALID_HANDLE) return INIT_FAILED;
   if(hBB == INVALID_HANDLE || hMa5H == INVALID_HANDLE || hMa5L == INVALID_HANDLE || hMa10H == INVALID_HANDLE ||
      hMa10L == INVALID_HANDLE || hEma50 == INVALID_HANDLE || hAtrH1 == INVALID_HANDLE || hAtrM5 == INVALID_HANDLE || !regime.Init(_Symbol))
      return INIT_FAILED;
   trade.SetExpertMagicNumber(InpMagic);
   trade.SetTypeFillingBySymbol(_Symbol);
   trade.SetDeviationInPoints(30);
   PrintFormat("XauStrategyLab spec: strategy %s, digits %d, contract %g", StrategyName(),
               (int)SymbolInfoInteger(_Symbol, SYMBOL_DIGITS), SymbolInfoDouble(_Symbol, SYMBOL_TRADE_CONTRACT_SIZE));
   return INIT_SUCCEEDED;
  }

void OnDeinit(const int reason)
  {
   XauPrintStats(InpMagic, "LAB " + StrategyName());
   for(int i = 0; i < ArraySize(tallyNames); i++)
      PrintFormat("LAB outcome: %-40s %d", tallyNames[i], tallyCounts[i]);
   regime.Release();
  }

void Tally(const string reason)
  {
   int n = ArraySize(tallyNames);
   for(int i = 0; i < n; i++) if(tallyNames[i] == reason) { tallyCounts[i]++; return; }
   ArrayResize(tallyNames, n + 1); ArrayResize(tallyCounts, n + 1);
   tallyNames[n] = reason; tallyCounts[n] = 1;
  }

double Buf(const int h, const int buffer, const int shift)
  {
   double b[1];
   if(CopyBuffer(h, buffer, shift, 1, b) != 1) return EMPTY_VALUE;
   return b[0];
  }

//+------------------------------------------------------------------+
bool HasPosition()
  {
   for(int i = PositionsTotal() - 1; i >= 0; i--)
     {
      ulong t = PositionGetTicket(i);
      if(t != 0 && PositionGetString(POSITION_SYMBOL) == _Symbol && (ulong)PositionGetInteger(POSITION_MAGIC) == InpMagic) return true;
     }
   return false;
  }

int TradesToday()
  {
   if(!HistorySelect(iTime(_Symbol, PERIOD_D1, 0), TimeCurrent() + 60)) return 0;
   int n = 0;
   for(int i = 0; i < HistoryDealsTotal(); i++)
     {
      ulong d = HistoryDealGetTicket(i);
      if(d != 0 && (ulong)HistoryDealGetInteger(d, DEAL_MAGIC) == InpMagic && HistoryDealGetInteger(d, DEAL_ENTRY) == DEAL_ENTRY_IN) n++;
     }
   return n;
  }

double LotsForRisk(const double riskDistance)
  {
   double tickValue = SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_VALUE_LOSS);
   if(tickValue <= 0) tickValue = SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_VALUE);
   double tickSize = SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_SIZE);
   double step = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_STEP);
   double minLot = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MIN);
   if(tickValue <= 0 || tickSize <= 0 || step <= 0 || riskDistance <= 0) return 0;
   double lots = MathFloor(AccountInfoDouble(ACCOUNT_EQUITY) * InpRiskPercent / 100.0 / (riskDistance / tickSize * tickValue) / step) * step;
   if(lots < minLot) return 0;
   return NormalizeDouble(MathMin(lots, SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MAX)), 2);
  }

// Market entry with the SL placed beyond `structure`; R is the entry-to-SL distance.
// minRisk/maxRisk override the ATR-based bounds when positive (price units).
// tpPrice > 0 replaces the R-multiple target and must be at least InpMinRR away.
void Enter(const int dir, const double structure, const string setup, const double minRisk = 0, const double maxRisk = 0,
           const double tpPrice = 0)
  {
   double atr = Buf(hAtrH1, 0, 1);
   if(atr == EMPTY_VALUE || atr <= 0) return;
   double lo = minRisk > 0 ? minRisk : InpMinSLATR * atr, hi = maxRisk > 0 ? maxRisk : InpMaxSLATR * atr;
   double entry = dir > 0 ? SymbolInfoDouble(_Symbol, SYMBOL_ASK) : SymbolInfoDouble(_Symbol, SYMBOL_BID);
   double sl = structure - dir * InpSLBufferATR * atr * (minRisk > 0 ? 0.25 : 1.0);
   double risk = (entry - sl) * dir;
   if(risk < lo) { risk = lo; sl = entry - dir * risk; }
   if(risk > hi) { Tally(setup + ": SL too wide"); return; }
   double lots = LotsForRisk(risk);
   if(lots <= 0) { Tally(setup + ": lot below minimum"); return; }
   int digits = (int)SymbolInfoInteger(_Symbol, SYMBOL_DIGITS);
   if(tpPrice > 0 && (tpPrice - entry) * dir < InpMinRR * risk) { Tally(setup + ": reward too small"); return; }
   double tp = NormalizeDouble(tpPrice > 0 ? tpPrice : entry + dir * risk * InpTPR, digits);
   sl = NormalizeDouble(sl, digits);
   string comment = StringFormat("LAB %s %s", setup, regime.Classify());
   bool ok = dir > 0 ? trade.Buy(lots, _Symbol, 0, sl, tp, comment) : trade.Sell(lots, _Symbol, 0, sl, tp, comment);
   Tally(ok ? setup + ": entered" : setup + ": order failed");
  }

//+------------------------------------------------------------------+
//| BBMA on closed H1 bars                                           |
//+------------------------------------------------------------------+
void BbmaReentry()
  {
   double mid = Buf(hBB, 0, 1), up = Buf(hBB, 1, 1), lo = Buf(hBB, 2, 1);
   double m5h = Buf(hMa5H, 0, 1), m5l = Buf(hMa5L, 0, 1), m10h = Buf(hMa10H, 0, 1), m10l = Buf(hMa10L, 0, 1);
   double ema = Buf(hEma50, 0, 1);
   if(mid == EMPTY_VALUE || ema == EMPTY_VALUE) return;
   double o = iOpen(_Symbol, PERIOD_H1, 1), h = iHigh(_Symbol, PERIOD_H1, 1), l = iLow(_Symbol, PERIOD_H1, 1), c = iClose(_Symbol, PERIOD_H1, 1);

   // CSA: a close outside the band in the trend direction within the last 20 closed bars (excluding bar 1).
   bool csaUp = false, csaDn = false;
   for(int i = 2; i <= 21; i++)
     {
      double ci = iClose(_Symbol, PERIOD_H1, i);
      if(ci > Buf(hBB, 1, i)) csaUp = true;
      if(ci < Buf(hBB, 2, i)) csaDn = true;
     }
   if(csaUp && !csaDn && c > ema && c > mid && c > o && l <= MathMax(m5l, m10l) && c > MathMax(m5l, m10l))
      Enter(1, MathMin(l, m10l), "BBMA reentry");
   else if(csaDn && !csaUp && c < ema && c < mid && c < o && h >= MathMin(m5h, m10h) && c < MathMin(m5h, m10h))
      Enter(-1, MathMax(h, m10h), "BBMA reentry");
  }

void BbmaExtreme()
  {
   double up2 = Buf(hBB, 1, 2), lo2 = Buf(hBB, 2, 2), up1 = Buf(hBB, 1, 1), lo1 = Buf(hBB, 2, 1);
   double m5h2 = Buf(hMa5H, 0, 2), m5l2 = Buf(hMa5L, 0, 2);
   if(up2 == EMPTY_VALUE || m5h2 == EMPTY_VALUE) return;
   double o = iOpen(_Symbol, PERIOD_H1, 1), c = iClose(_Symbol, PERIOD_H1, 1);
   double h2 = iHigh(_Symbol, PERIOD_H1, 2), l2 = iLow(_Symbol, PERIOD_H1, 2);
   if(m5h2 > up2 && c < up1 && c < o)
      Enter(-1, MathMax(h2, iHigh(_Symbol, PERIOD_H1, 1)), "BBMA extreme");
   else if(m5l2 < lo2 && c > lo1 && c > o)
      Enter(1, MathMin(l2, iLow(_Symbol, PERIOD_H1, 1)), "BBMA extreme");
  }

//+------------------------------------------------------------------+
//| Support/Resistance bounce on closed M15 bars                     |
//+------------------------------------------------------------------+
void SrBounce()
  {
   double atr = Buf(hAtrH1, 0, 1);
   if(atr == EMPTY_VALUE) return;
   double pdh = iHigh(_Symbol, PERIOD_D1, 1), pdl = iLow(_Symbol, PERIOD_D1, 1);
   double o = iOpen(_Symbol, PERIOD_M15, 1), h = iHigh(_Symbol, PERIOD_M15, 1), l = iLow(_Symbol, PERIOD_M15, 1), c = iClose(_Symbol, PERIOD_M15, 1);
   double body = MathAbs(c - o), tol = InpSRTouchATR * atr;
   double round50Below = MathFloor(c / 50.0) * 50.0, round50Above = round50Below + 50.0;

   double supports[3], resistances[3];
   supports[0] = pdl; supports[1] = round50Below; supports[2] = pdh;      // yesterday's high acts as support once broken
   resistances[0] = pdh; resistances[1] = round50Above; resistances[2] = pdl;

   for(int i = 0; i < 3; i++)
     {
      double s = supports[i];
      if(s < c && l <= s + tol && c > s && c > o && (MathMin(o, c) - l) >= body)
        { Enter(1, MathMin(l, s), "SR bounce"); return; }
     }
   for(int i = 0; i < 3; i++)
     {
      double r = resistances[i];
      if(r > c && h >= r - tol && c < r && c < o && (h - MathMax(o, c)) >= body)
        { Enter(-1, MathMax(h, r), "SR bounce"); return; }
     }
  }

//+------------------------------------------------------------------+
//| Tokmat Shadow Entry                                              |
//+------------------------------------------------------------------+
// Per direction (0 = buy, 1 = sell): 0 idle, 1 zone touched, 2 two structure levels broken.
int      tkState[2] = {0, 0};
double   tkZoneLo[2], tkZoneHi[2], tkExtreme[2], tkBreak[2];
datetime tkSince[2];

bool IsFractalHigh(const ENUM_TIMEFRAMES tf, const int i, const int s)
  {
   double h = iHigh(_Symbol, tf, i);
   for(int k = 1; k <= s; k++) if(h <= iHigh(_Symbol, tf, i - k) || h < iHigh(_Symbol, tf, i + k)) return false;
   return true;
  }
bool IsFractalLow(const ENUM_TIMEFRAMES tf, const int i, const int s)
  {
   double l = iLow(_Symbol, tf, i);
   for(int k = 1; k <= s; k++) if(l >= iLow(_Symbol, tf, i - k) || l > iLow(_Symbol, tf, i + k)) return false;
   return true;
  }

// Shadow zone of a D1/H4 swing candle that the last closed M5 bar is touching.
// Buy: swing low, zone = lower wick [low, body low]. Sell: swing high, zone = upper wick [body high, high].
bool TouchedShadowZone(const int dir, double &zlo, double &zhi)
  {
   double l1 = iLow(_Symbol, InpTkTF, 1), h1 = iHigh(_Symbol, InpTkTF, 1), c1 = iClose(_Symbol, InpTkTF, 1);
   ENUM_TIMEFRAMES tfs[2] = {PERIOD_D1, PERIOD_H4};
   int depth[2] = {60, 120};
   for(int t = 0; t < 2; t++)
      for(int i = 3; i < depth[t]; i++)
        {
         double o = iOpen(_Symbol, tfs[t], i), c = iClose(_Symbol, tfs[t], i);
         if(dir > 0 && IsFractalLow(tfs[t], i, 2))
           {
            zlo = iLow(_Symbol, tfs[t], i); zhi = MathMax(MathMin(o, c), zlo + 0.5);
            if(l1 <= zhi && c1 >= zlo) return true;
           }
         if(dir < 0 && IsFractalHigh(tfs[t], i, 2))
           {
            zhi = iHigh(_Symbol, tfs[t], i); zlo = MathMin(MathMax(o, c), zhi - 0.5);
            if(h1 >= zlo && c1 <= zhi) return true;
           }
        }
   return false;
  }

// The two most recent M5 swing highs (dir>0) or lows (dir<0) formed since `since`; returns the outer one.
bool TwoStructureLevels(const int dir, const datetime since, double &level)
  {
   int found = 0;
   level = 0;
   for(int i = 3; i < 150; i++)
     {
      if(iTime(_Symbol, InpTkTF, i) < since) break;
      bool sw = dir > 0 ? IsFractalHigh(InpTkTF, i, 2) : IsFractalLow(InpTkTF, i, 2);
      if(!sw) continue;
      double v = dir > 0 ? iHigh(_Symbol, InpTkTF, i) : iLow(_Symbol, InpTkTF, i);
      level = found == 0 ? v : (dir > 0 ? MathMax(level, v) : MathMin(level, v));
      if(++found == 2) return true;
     }
   return false;
  }

void TokmatStep(const bool mayEnter)
  {
   double pip = SymbolInfoDouble(_Symbol, SYMBOL_POINT) * 10;
   double o1 = iOpen(_Symbol, InpTkTF, 1), h1 = iHigh(_Symbol, InpTkTF, 1), l1 = iLow(_Symbol, InpTkTF, 1), c1 = iClose(_Symbol, InpTkTF, 1);
   datetime t1 = iTime(_Symbol, InpTkTF, 1);
   for(int k = 0; k < 2; k++)
     {
      int dir = k == 0 ? 1 : -1;
      if(tkState[k] > 0 && t1 - tkSince[k] > InpTkTouchHours * 3600) tkState[k] = 0;   // stale

      if(tkState[k] == 0)
        {
         double zlo, zhi;
         if(TouchedShadowZone(dir, zlo, zhi))
           { tkState[k] = 1; tkZoneLo[k] = zlo; tkZoneHi[k] = zhi; tkSince[k] = t1; tkExtreme[k] = dir > 0 ? l1 : h1; }
         continue;
        }
      tkExtreme[k] = dir > 0 ? MathMin(tkExtreme[k], l1) : MathMax(tkExtreme[k], h1);
      // A body close through the far side of the zone breaks it.
      if((dir > 0 && c1 < tkZoneLo[k] - 2 * pip) || (dir < 0 && c1 > tkZoneHi[k] + 2 * pip)) { tkState[k] = 0; continue; }

      if(tkState[k] == 1)
        {
         double lvl;
         // Swing levels counted from one hour before the touch, so the structure leading into the zone counts.
         if(TwoStructureLevels(dir, tkSince[k] - 3600, lvl) && (c1 - lvl) * dir > 0)
           { tkState[k] = 2; tkBreak[k] = lvl; Tally("Tokmat: broke 2 levels"); }
         continue;
        }

      // State 2: pullback to the broken level that holds -> entry.
      bool touched = dir > 0 ? l1 <= tkBreak[k] + 3 * pip : h1 >= tkBreak[k] - 3 * pip;
      bool holds = dir > 0 ? (c1 > tkBreak[k] && c1 > o1) : (c1 < tkBreak[k] && c1 < o1);
      if(touched && holds)
        {
         if(mayEnter) Enter(dir, tkExtreme[k], "Tokmat shadow", InpTkMinSLPips * pip, InpTkMaxSLPips * pip);
         else Tally("Tokmat: setup outside session/limits");
         tkState[k] = 0;
        }
      else if((dir > 0 && c1 < tkExtreme[k]) || (dir < 0 && c1 > tkExtreme[k]))
         tkState[k] = 0;
     }
  }

//+------------------------------------------------------------------+
//| VWAP strategies on closed M5 bars                                |
//+------------------------------------------------------------------+
double vwSum = 0, vwVol = 0, vwSq = 0;
datetime vwDay = 0;
double vwHist[];          // session VWAP after each closed bar, newest last
double vwSigma = 0;
int    avDir = 0;         // anchored VWAP: 0 none, 1 up impulse, -1 down impulse
double avSum = 0, avVol = 0, avExtreme = 0;
int    avBars = 0;

void UpdateVwap()
  {
   datetime t1 = iTime(_Symbol, PERIOD_M5, 1);
   datetime day = t1 - t1 % 86400;
   if(day != vwDay) { vwDay = day; vwSum = vwVol = vwSq = 0; ArrayResize(vwHist, 0); avDir = 0; }
   double tp = (iHigh(_Symbol, PERIOD_M5, 1) + iLow(_Symbol, PERIOD_M5, 1) + iClose(_Symbol, PERIOD_M5, 1)) / 3.0;
   double v = (double)MathMax(1, iVolume(_Symbol, PERIOD_M5, 1));
   vwSum += tp * v; vwVol += v; vwSq += tp * tp * v;
   double vw = vwSum / vwVol;
   vwSigma = MathSqrt(MathMax(0, vwSq / vwVol - vw * vw));
   int n = ArraySize(vwHist);
   ArrayResize(vwHist, n + 1);
   vwHist[n] = vw;
   if(avDir != 0) { avSum += tp * v; avVol += v; avBars++; }
  }

double Vwap(const int back) { int n = ArraySize(vwHist); return back < n ? vwHist[n - 1 - back] : EMPTY_VALUE; }

void VwapFade()
  {
   if(ArraySize(vwHist) < 14) return;
   double vw = Vwap(0);
   double h = iHigh(_Symbol, PERIOD_M5, 1), l = iLow(_Symbol, PERIOD_M5, 1), c = iClose(_Symbol, PERIOD_M5, 1);
   double hiPrev = iHigh(_Symbol, PERIOD_M5, iHighest(_Symbol, PERIOD_M5, MODE_HIGH, 12, 2));
   double loPrev = iLow(_Symbol, PERIOD_M5, iLowest(_Symbol, PERIOD_M5, MODE_LOW, 12, 2));
   if(h > hiPrev && c < hiPrev && c > vw)
      Enter(-1, h, "VWAP fade", 0, 0, vw);
   else if(l < loPrev && c > loPrev && c < vw)
      Enter(1, l, "VWAP fade", 0, 0, vw);
  }

void AvwapStep(const bool mayEnter)
  {
   double o = iOpen(_Symbol, PERIOD_M5, 1), h = iHigh(_Symbol, PERIOD_M5, 1), l = iLow(_Symbol, PERIOD_M5, 1), c = iClose(_Symbol, PERIOD_M5, 1);
   double atr = Buf(hAtrM5, 0, 2);
   if(atr == EMPTY_VALUE || atr <= 0) return;
   // A new impulse bar re-anchors; UpdateVwap has already added it to the session sums only.
   if(h - l >= 2.5 * atr && MathAbs(c - o) >= 0.7 * (h - l))
     {
      double tp = (h + l + c) / 3.0, v = (double)MathMax(1, iVolume(_Symbol, PERIOD_M5, 1));
      avDir = c > o ? 1 : -1; avSum = tp * v; avVol = v; avBars = 0; avExtreme = avDir > 0 ? l : h;
      Tally("AVWAP: anchored");
      return;
     }
   if(avDir == 0) return;
   if(avBars > 48) { avDir = 0; return; }
   double av = avSum / avVol;
   if(avBars < 3) return;
   bool touched = avDir > 0 ? l <= av : h >= av;
   bool holds = avDir > 0 ? (c > av && c > o) : (c < av && c < o);
   if(touched && holds)
     {
      if(mayEnter) Enter(avDir, avDir > 0 ? MathMin(l, av) : MathMax(h, av), "AVWAP pullback");
      else Tally("AVWAP: setup outside session/limits");
      avDir = 0;
     }
   else if((c - av) * avDir < 0)
      avDir = 0;   // closed through the anchored VWAP: the move failed
  }

void VwapBand()
  {
   if(ArraySize(vwHist) < 14 || vwSigma <= 0) return;
   double vw = Vwap(0);
   if(MathAbs(vw - Vwap(12)) >= 0.25 * vwSigma) return;
   double up = vw + 2 * vwSigma, dn = vw - 2 * vwSigma;
   double o = iOpen(_Symbol, PERIOD_M5, 1), h = iHigh(_Symbol, PERIOD_M5, 1), l = iLow(_Symbol, PERIOD_M5, 1), c = iClose(_Symbol, PERIOD_M5, 1);
   double range = h - l;
   if(range <= 0) return;
   if(h >= up && c < up && h - MathMax(o, c) >= 0.5 * range)
      Enter(-1, h, "VWAP band", 0, 0, vw);
   else if(l <= dn && c > dn && MathMin(o, c) - l >= 0.5 * range)
      Enter(1, l, "VWAP band", 0, 0, vw);
  }

//+------------------------------------------------------------------+
//| Multi-timeframe trend + M5 pullback                              |
//+------------------------------------------------------------------+
int TfTrend(const int k)
  {
   double e50 = Buf(hTf50[k], 0, 1), e200 = Buf(hTf200[k], 0, 1), c = iClose(_Symbol, MTF_TFS[k], 1);
   if(e50 == EMPTY_VALUE || e200 == EMPTY_VALUE) return 0;
   if(c > e50 && e50 > e200) return 1;
   if(c < e50 && e50 < e200) return -1;
   return 0;
  }

void MtfPullback()
  {
   int dir = TfTrend(0);
   for(int k = 1; k < InpMtfLevels && dir != 0; k++)
      if(TfTrend(k) != dir) dir = 0;
   if(dir == 0) return;
   double ema = Buf(hEmaM5, 0, 1);
   if(ema == EMPTY_VALUE) return;
   double o = iOpen(_Symbol, PERIOD_M5, 1), h = iHigh(_Symbol, PERIOD_M5, 1), l = iLow(_Symbol, PERIOD_M5, 1), c = iClose(_Symbol, PERIOD_M5, 1);
   if(dir > 0 && l <= ema && c > ema && c > o)
      Enter(1, iLow(_Symbol, PERIOD_M5, iLowest(_Symbol, PERIOD_M5, MODE_LOW, 6, 1)), "MTF pullback");
   else if(dir < 0 && h >= ema && c < ema && c < o)
      Enter(-1, iHigh(_Symbol, PERIOD_M5, iHighest(_Symbol, PERIOD_M5, MODE_HIGH, 6, 1)), "MTF pullback");
  }

//+------------------------------------------------------------------+
//| SMC order block                                                  |
//+------------------------------------------------------------------+
datetime obLastBreak[2] = {0, 0};   // swing that was last broken, per direction, so one break = one setup

bool HasPending()
  {
   for(int i = OrdersTotal() - 1; i >= 0; i--)
     {
      ulong t = OrderGetTicket(i);
      if(t != 0 && OrderGetString(ORDER_SYMBOL) == _Symbol && (ulong)OrderGetInteger(ORDER_MAGIC) == InpMagic) return true;
     }
   return false;
  }

void ExpirePendings(const bool force)
  {
   for(int i = OrdersTotal() - 1; i >= 0; i--)
     {
      ulong t = OrderGetTicket(i);
      if(t == 0 || OrderGetString(ORDER_SYMBOL) != _Symbol || (ulong)OrderGetInteger(ORDER_MAGIC) != InpMagic) continue;
      if(force || TimeCurrent() - (datetime)OrderGetInteger(ORDER_TIME_SETUP) >= 12 * 3600)
        { trade.OrderDelete(t); Tally("SMC OB: limit expired unfilled"); }
     }
  }

void SmcOrderBlock(const bool mayEnter)
  {
   ENUM_TIMEFRAMES tf = PERIOD_M15;
   double c1 = iClose(_Symbol, tf, 1);
   for(int k = 0; k < 2; k++)
     {
      int dir = k == 0 ? 1 : -1;
      // Latest confirmed swing (fractal 2 needs two later bars, so it starts at bar 3).
      int sw = -1;
      for(int i = 3; i < 100 && sw < 0; i++)
         if(dir > 0 ? IsFractalHigh(tf, i, 2) : IsFractalLow(tf, i, 2)) sw = i;
      if(sw < 0) continue;
      double level = dir > 0 ? iHigh(_Symbol, tf, sw) : iLow(_Symbol, tf, sw);
      double c2 = iClose(_Symbol, tf, 2);
      datetime swT = iTime(_Symbol, tf, sw);
      // Break = first close beyond the swing.
      if(!((c1 - level) * dir > 0 && (c2 - level) * dir <= 0) || obLastBreak[k] == swT) continue;
      obLastBreak[k] = swT;
      Tally("SMC OB: break of structure");

      int ext = dir > 0 ? iLowest(_Symbol, tf, MODE_LOW, 20, 1) : iHighest(_Symbol, tf, MODE_HIGH, 20, 1);
      int ob = -1;
      for(int i = ext; i < ext + 6 && ob < 0; i++)
        {
         double o = iOpen(_Symbol, tf, i), c = iClose(_Symbol, tf, i);
         if(dir > 0 ? c < o : c > o) ob = i;
        }
      if(ob < 0) { Tally("SMC OB: no opposite candle"); continue; }
      double zHi = iHigh(_Symbol, tf, ob), zLo = iLow(_Symbol, tf, ob);

      if(InpObNeedFvg)
        {
         bool fvg = false;
         for(int i = ob - 1; i >= 2 && !fvg; i--)   // three-bar gap inside the leg: bar i+1 and bar i-1 do not overlap
            fvg = dir > 0 ? iLow(_Symbol, tf, i - 1) > iHigh(_Symbol, tf, i + 1) : iHigh(_Symbol, tf, i - 1) < iLow(_Symbol, tf, i + 1);
         if(!fvg) { Tally("SMC OB: no fair value gap"); continue; }
        }
      if(InpObNeedH4Trend)
        {
         double e50 = Buf(hTf50[1], 0, 1), e200 = Buf(hTf200[1], 0, 1), h4c = iClose(_Symbol, PERIOD_H4, 1);
         bool agree = dir > 0 ? (h4c > e50 && e50 > e200) : (h4c < e50 && e50 < e200);
         if(!agree) { Tally("SMC OB: H4 trend disagrees"); continue; }
        }
      if(!mayEnter || HasPending()) { Tally("SMC OB: setup outside session/limits"); continue; }

      double atr = Buf(hAtrH1, 0, 1);
      if(atr == EMPTY_VALUE || atr <= 0) continue;
      int digits = (int)SymbolInfoInteger(_Symbol, SYMBOL_DIGITS);
      double entry = dir > 0 ? zHi : zLo;
      double sl = (dir > 0 ? zLo : zHi) - dir * InpSLBufferATR * atr * 0.25;
      double risk = (entry - sl) * dir;
      if(risk < InpMinSLATR * atr) { risk = InpMinSLATR * atr; sl = entry - dir * risk; }
      if(risk > InpMaxSLATR * atr) { Tally("SMC OB: SL too wide"); continue; }
      double price = dir > 0 ? SymbolInfoDouble(_Symbol, SYMBOL_ASK) : SymbolInfoDouble(_Symbol, SYMBOL_BID);
      double minGap = SymbolInfoInteger(_Symbol, SYMBOL_TRADE_STOPS_LEVEL) * SymbolInfoDouble(_Symbol, SYMBOL_POINT);
      if((price - entry) * dir <= minGap) { Tally("SMC OB: price already in the zone"); continue; }
      double lots = LotsForRisk(risk);
      if(lots <= 0) { Tally("SMC OB: lot below minimum"); continue; }
      entry = NormalizeDouble(entry, digits);
      sl = NormalizeDouble(sl, digits);
      double tp = NormalizeDouble(entry + dir * risk * InpTPR, digits);
      string comment = StringFormat("LAB SMC OB %s", regime.Classify());
      bool ok = dir > 0 ? trade.BuyLimit(lots, entry, _Symbol, sl, tp, ORDER_TIME_GTC, 0, comment)
                        : trade.SellLimit(lots, entry, _Symbol, sl, tp, ORDER_TIME_GTC, 0, comment);
      Tally(ok ? "SMC OB: limit placed" : "SMC OB: order failed");
     }
  }

//+------------------------------------------------------------------+
void ManageBreakeven()
  {
   if(InpBreakevenR <= 0) return;
   int digits = (int)SymbolInfoInteger(_Symbol, SYMBOL_DIGITS);
   double point = SymbolInfoDouble(_Symbol, SYMBOL_POINT);
   for(int i = PositionsTotal() - 1; i >= 0; i--)
     {
      ulong t = PositionGetTicket(i);
      if(t == 0 || (ulong)PositionGetInteger(POSITION_MAGIC) != InpMagic) continue;
      int dir = PositionGetInteger(POSITION_TYPE) == POSITION_TYPE_BUY ? 1 : -1;
      double open = PositionGetDouble(POSITION_PRICE_OPEN), sl = PositionGetDouble(POSITION_SL), tp = PositionGetDouble(POSITION_TP);
      if(sl == 0 || tp == 0 || (sl - open) * dir >= 0) continue;
      double risk = MathAbs(tp - open) / InpTPR;
      double price = dir > 0 ? SymbolInfoDouble(_Symbol, SYMBOL_BID) : SymbolInfoDouble(_Symbol, SYMBOL_ASK);
      if((price - open) * dir >= risk * InpBreakevenR)
         trade.PositionModify(t, NormalizeDouble(open + dir * 10 * point, digits), tp);
     }
  }

void OnTick()
  {
   ManageBreakeven();
   if(InpStrategy == LAB_SMC_OB)
     {
      MqlDateTime now;
      TimeToStruct(TimeCurrent(), now);
      if(HasPosition() || now.hour >= InpEndHour) ExpirePendings(true);   // a fill or the session end cancels the rest
      else ExpirePendings(false);
     }
   datetime bar = iTime(_Symbol, SignalTF(), 0);
   if(bar == 0 || bar == lastBar) return;
   lastBar = bar;

   MqlDateTime dt;
   TimeToStruct(TimeCurrent(), dt);
   bool mayEnter = dt.hour >= InpStartHour && dt.hour < InpEndHour && !HasPosition() &&
                   TradesToday() < InpMaxTradesPerDay && SymbolInfoInteger(_Symbol, SYMBOL_SPREAD) <= InpMaxSpreadPoints;
   if(InpStrategy == LAB_TOKMAT) { TokmatStep(mayEnter); return; }   // zone/structure tracking runs on every bar
   if(InpStrategy >= LAB_VWAP_FADE && InpStrategy <= LAB_VWAP_BAND) UpdateVwap();
   if(InpStrategy == LAB_AVWAP_PULL) { AvwapStep(mayEnter); return; }
   if(InpStrategy == LAB_SMC_OB) { SmcOrderBlock(mayEnter); return; }   // breaks are tracked on every bar
   if(!mayEnter) return;

   if(InpStrategy == LAB_BBMA_REENTRY) BbmaReentry();
   else if(InpStrategy == LAB_BBMA_EXTREME) BbmaExtreme();
   else if(InpStrategy == LAB_VWAP_FADE) VwapFade();
   else if(InpStrategy == LAB_VWAP_BAND) VwapBand();
   else if(InpStrategy == LAB_MTF_PULLBACK) MtfPullback();
   else SrBounce();
  }
//+------------------------------------------------------------------+
