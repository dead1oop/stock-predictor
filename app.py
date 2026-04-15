from pathlib import Path
import os
from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
import yfinance as yf
import pandas as pd
import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.preprocessing import StandardScaler
import warnings
warnings.filterwarnings('ignore')

app = Flask(__name__)
CORS(app)
BASE_DIR = Path(__file__).resolve().parent

class StockAnalyzer:
    def __init__(self, ticker):
        self.ticker = ticker.upper().strip()
        self.data = None
        self.model = RandomForestClassifier(n_estimators=200, random_state=42)
        self.scaler = StandardScaler()

    def fetch_data(self, period='1y'):
        try:
            candidates = [self.ticker]
            # Try common Indian exchange suffixes when user provides bare symbol.
            if "." not in self.ticker:
                candidates.extend([f"{self.ticker}.NS", f"{self.ticker}.BO"])

            last_error = None
            for symbol in candidates:
                try:
                    stock = yf.download(symbol, period=period, progress=False, auto_adjust=False)
                    if stock.empty:
                        continue

                    if isinstance(stock.columns, pd.MultiIndex):
                        stock.columns = stock.columns.get_level_values(0)

                    self.ticker = symbol
                    self.data = stock
                    return self.data
                except Exception as fetch_error:
                    last_error = fetch_error

            message = (
                f"No data found for ticker '{self.ticker}'. "
                "Try a valid Yahoo Finance symbol like 'AAPL', 'MSFT', or "
                "for Indian stocks use '.NS'/' .BO' (example: 'RELIANCE.NS')."
            )
            if last_error:
                message = f"{message} Details: {str(last_error)}"
            raise ValueError(message)
        except Exception as e:
            raise ValueError(f'Error fetching data for {self.ticker}: {str(e)}')

    def calculate_technical_indicators(self):
        df = self.data.copy()
        if 'Close' not in df.columns:
            raise ValueError('Invalid data format - missing Close column')
        df['SMA_20'] = df['Close'].rolling(20).mean()
        df['SMA_50'] = df['Close'].rolling(50).mean()
        df['EMA_12'] = df['Close'].ewm(span=12, adjust=False).mean()
        df['EMA_26'] = df['Close'].ewm(span=26, adjust=False).mean()
        df['MACD'] = df['EMA_12'] - df['EMA_26']
        df['Signal_Line'] = df['MACD'].ewm(span=9, adjust=False).mean()
        df['MACD_Histogram'] = df['MACD'] - df['Signal_Line']
        delta = df['Close'].diff()
        gain = delta.where(delta > 0, 0).rolling(14).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(14).mean()
        rs = gain / loss.replace(0, np.nan)
        df['RSI'] = 100 - (100 / (1 + rs))
        df['BB_Middle'] = df['Close'].rolling(20).mean()
        bb_std = df['Close'].rolling(20).std()
        df['BB_Upper'] = df['BB_Middle'] + (2 * bb_std)
        df['BB_Lower'] = df['BB_Middle'] - (2 * bb_std)
        df = df.dropna()
        self.data = df
        return df

    def generate_signal(self):
        if self.data is None or self.data.empty:
            raise ValueError('No data available. Fetch data first.')

        latest = self.data.iloc[-1]
        bullish_checks = [
            latest['Close'] > latest['SMA_20'],
            latest['SMA_20'] > latest['SMA_50'],
            latest['MACD'] > latest['Signal_Line'],
            latest['RSI'] < 70,
        ]
        score = sum(bool(v) for v in bullish_checks)

        if score >= 3:
            signal = 'BUY'
        elif score <= 1:
            signal = 'SELL'
        else:
            signal = 'HOLD'

        return {
            'signal': signal,
            'score': int(score),
            'latest_close': float(latest['Close']),
            'rsi': float(latest['RSI']),
            'macd': float(latest['MACD']),
            'signal_line': float(latest['Signal_Line']),
        }


@app.route('/', methods=['GET'])
def health():
    index_path = BASE_DIR / 'index.html'
    if index_path.exists():
        return send_from_directory(BASE_DIR, 'index.html')
    return jsonify({'status': 'ok', 'message': 'Stock predictor API is running'})


@app.route('/style.css', methods=['GET'])
def stylesheet():
    style_path = BASE_DIR / 'style.css'
    if style_path.exists():
        return send_from_directory(BASE_DIR, 'style.css')
    return jsonify({'error': 'style.css not found'}), 404


@app.route('/script.js', methods=['GET'])
def script_file():
    script_path = BASE_DIR / 'script.js'
    if script_path.exists():
        return send_from_directory(BASE_DIR, 'script.js')
    return jsonify({'error': 'script.js not found'}), 404


@app.route('/analyze', methods=['POST'])
def analyze_stock():
    try:
        payload = request.get_json(silent=True) or {}
        ticker = (payload.get('ticker') or '').strip()
        period = (payload.get('period') or '1y').strip()

        if not ticker:
            return jsonify({'error': 'ticker is required'}), 400

        analyzer = StockAnalyzer(ticker=ticker)
        analyzer.fetch_data(period=period)
        analyzer.calculate_technical_indicators()
        result = analyzer.generate_signal()

        return jsonify({
            'ticker': ticker.upper(),
            'period': period,
            'result': result,
        })
    except ValueError as exc:
        return jsonify({'error': str(exc)}), 400
    except Exception as exc:
        return jsonify({'error': f'Unexpected server error: {str(exc)}'}), 500


if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port, debug=False)

