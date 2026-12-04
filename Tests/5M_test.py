import json
import backtrader as bt
from lightweight_charts import Chart
import pandas as pd
import yfinance as yf


class SmaCross(bt.Strategy):
    params = dict(pfast=10, pslow=30)

    def __init__(self):
        sma1 = bt.ind.SMA(period=self.p.pfast)
        sma2 = bt.ind.SMA(period=self.p.pslow)
        self.crossover = bt.ind.CrossOver(sma1, sma2)
        self.markers = []

    def next(self):
        # Full timestamp required on 5m charts so markers on the same day don't collide
        dt = self.data.datetime.datetime(0).strftime('%Y-%m-%d %H:%M:%S')

        if not self.position:
            if self.crossover > 0:
                self.buy()
                self.markers.append({
                    'time': dt,
                    'position': 'below',
                    'color': '#26a69a',
                    'shape': 'arrow_up',
                    'text': 'BUY'
                })
        elif self.crossover < 0:
            self.close()
            self.markers.append({
                'time': dt,
                'position': 'above',
                'color': '#ef5350',
                'shape': 'arrow_down',
                'text': 'SELL'
            })


def filter_peak_ct_hours(df: pd.DataFrame) -> pd.DataFrame:
    if df.empty:
        return df

    idx = pd.to_datetime(df.index)
    if idx.tz is None:
        idx = idx.tz_localize('UTC')
    idx = idx.tz_convert('America/Chicago')

    df = df.copy()
    df.index = idx

    # Monday (0) through Friday (4)
    df = df[df.index.day_of_week < 5]

    # Peak CT windows (5m bars are labeled by open time)
    morning = df.between_time('08:30', '10:55')
    afternoon = df.between_time('13:00', '14:55')
    df = pd.concat([morning, afternoon]).sort_index()

    # Strip timezone label so Backtrader and lightweight_charts handle timestamps cleanly
    df.index = df.index.tz_localize(None)
    return df


if __name__ == '__main__':
    # --- Configuration ---
    SYMBOL = 'ES=F'
    PERIOD = '30d'
    INTERVAL = '5m'
    START_CASH = 10000.0

    cerebro = bt.Cerebro()
    cerebro.addstrategy(SmaCross)

    # Download and filter market data
    raw_df = yf.download(SYMBOL, period=PERIOD, interval=INTERVAL, multi_level_index=False)
    df = filter_peak_ct_hours(raw_df)

    if df.empty:
        raise RuntimeError('No bars remained after filtering. Check Yahoo Finance response.')

    try:
        info = yf.Ticker(SYMBOL).info
        asset_name = info.get('shortName') or info.get('longName') or SYMBOL
    except Exception:
        asset_name = SYMBOL

    data = bt.feeds.PandasData(dataname=df)
    cerebro.adddata(data)

    # Broker & position sizing (95% of available cash per trade)
    cerebro.broker.setcash(START_CASH)
    cerebro.addsizer(bt.sizers.PercentSizer, percents=95)
    cerebro.broker.setcommission(commission=0.001)

    # Add performance analyzers
    cerebro.addanalyzer(bt.analyzers.TradeAnalyzer, _name='trades')
    cerebro.addanalyzer(bt.analyzers.DrawDown, _name='drawdown')
    cerebro.addanalyzer(bt.analyzers.SharpeRatio, _name='sharpe', riskfreerate=0.0)

    # Run backtest
    results = cerebro.run()
    strat = results[0]

    # --- Extract Metrics ---
    final_val = cerebro.broker.getvalue()
    net_pnl = final_val - START_CASH
    net_return_pct = (net_pnl / START_CASH) * 100
    buy_hold_pct = ((df['Close'].iloc[-1] - df['Close'].iloc[0]) / df['Close'].iloc[0]) * 100

    trade_analysis = strat.analyzers.trades.get_analysis()
    dd_analysis = strat.analyzers.drawdown.get_analysis()
    sharpe_analysis = strat.analyzers.sharpe.get_analysis()

    total_closed = trade_analysis.get('total', {}).get('closed', 0)
    total_open = trade_analysis.get('total', {}).get('open', 0)
    wins = trade_analysis.get('won', {}).get('total', 0)
    losses = trade_analysis.get('lost', {}).get('total', 0)
    win_rate = (wins / total_closed * 100) if total_closed > 0 else 0.0

    avg_win = trade_analysis.get('won', {}).get('pnl', {}).get('average', 0.0)
    avg_loss = trade_analysis.get('lost', {}).get('pnl', {}).get('average', 0.0)
    max_dd = dd_analysis.get('max', {}).get('drawdown', 0.0)
    sharpe_ratio = sharpe_analysis.get('sharperatio') or 0.0

    # --- Print Terminal Report ---
    print("\n" + "=" * 52)
    print(f"  BACKTEST SUMMARY: {SYMBOL} ({INTERVAL} | Peak CT)")
    print("=" * 52)
    print(f"  Asset / Symbol   : {asset_name} ({SYMBOL})")
    print(f"  Lookback Window  : {PERIOD} (Filtered Bars: {len(df)})")
    print(f"  Timeframe        : {INTERVAL}")
    print("-" * 52)
    print(f"  Starting Capital : ${START_CASH:,.2f}")
    print(f"  Ending Capital   : ${final_val:,.2f}")
    print(f"  Net P/L ($)      : ${net_pnl:+,.2f}")
    print(f"  Net Return (%)   : {net_return_pct:+.2f}%")
    print(f"  Buy & Hold (%)   : {buy_hold_pct:+.2f}%")
    print("-" * 52)
    print(f"  Closed Trades    : {total_closed} (Open: {total_open})")
    print(f"  Wins / Losses    : {wins} W / {losses} L")
    print(f"  Win Rate         : {win_rate:.2f}%")
    print(f"  Avg Win ($)      : ${avg_win:+,.2f}")
    print(f"  Avg Loss ($)     : ${avg_loss:+,.2f}")
    print(f"  Max Drawdown     : {max_dd:.2f}%")
    print(f"  Sharpe Ratio     : {sharpe_ratio:.2f}")
    print("=" * 52 + "\n")

    # --- Launch TradingView Chart ---
    index_col = df.index.name or 'index'
    tv_df = df.reset_index().rename(columns={
        index_col: 'time',
        'Open': 'open', 'High': 'high',
        'Low': 'low', 'Close': 'close', 'Volume': 'volume'
    })
    tv_df['time'] = pd.to_datetime(tv_df['time']).astype('datetime64[ns]')

    chart = Chart(toolbox=True)
    chart.set(tv_df)

    sma10 = pd.DataFrame({'time': tv_df['time'], 'SMA 10': tv_df['close'].rolling(10).mean()}).dropna()
    sma30 = pd.DataFrame({'time': tv_df['time'], 'SMA 30': tv_df['close'].rolling(30).mean()}).dropna()

    line1 = chart.create_line('SMA 10', color='#2962FF', width=2)
    line1.set(sma10)

    line2 = chart.create_line('SMA 30', color='#FF6D00', width=2)
    line2.set(sma30)

    chart.marker_list(strat.markers)

    chart.show(block=True)