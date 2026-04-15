import os, json, textwrap
from pathlib import Path
out = Path('output')
out.mkdir(exist_ok=True)
code = '''from flask import Flask, render_template, request, jsonify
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

class StockAnalyzer:
    def __init__(self, ticker):
        self.ticker = ticker.upper().strip()
        self.data = None
        self.model = RandomForestClassifier(n_estimators=200, random_state=42)
        self.scaler = StandardScaler()

    def fetch_data(self, period='1y'):
        try:
            stock = yf.download(self.ticker, period=period, progress=False, auto_adjust=False)
            if stock.empty:
                raise ValueError(f'No data found for ticker {self.ticker}')
            if isinstance(stock.columns, pd.MultiIndex):
                stock.columns = stock.columns.get_level_values(0)
            self.data = stock
            return self.data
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
        bb_middle = df['Close'].rolling(20).mean()
        bb_std = df['Close'].rolling(20).std()
        df['BB_Middle'] = bb_middle
        df['BB_Upper'] = bb_middle + (bb_std * 2)
        df['BB_Lower'] = bb_middle - (bb_std * 2)
        df['Volume_SMA'] = df['Volume'].rolling(20).mean()
        df['Momentum'] = df['Close'].pct_change(10)
        df = df.dropna()
        if len(df) < 60:
            raise ValueError('Not enough data to perform analysis')
        self.data = df
        return self.data

    def generate_technical_signals(self):
        latest = self.data.iloc[-1]
        signals = {}
        signals['MACD'] = 'BUY' if latest['MACD'] > latest['Signal_Line'] else 'SELL'
        if latest['RSI'] < 30:
            signals['RSI'] = 'BUY'
        elif latest['RSI'] > 70:
            signals['RSI'] = 'SELL'
        else:
            signals['RSI'] = 'NEUTRAL'
        signals['MA_Crossover'] = 'BUY' if latest['SMA_20'] > latest['SMA_50'] else 'SELL'
        if latest['Close'] < latest['BB_Lower']:
            signals['Bollinger'] = 'BUY'
        elif latest['Close'] > latest['BB_Upper']:
            signals['Bollinger'] = 'SELL'
        else:
            signals['Bollinger'] = 'NEUTRAL'
        return signals

    def prepare_ml_features(self):
        df = self.data.copy()
        features = pd.DataFrame(index=df.index)
        features['RSI'] = df['RSI']
        features['MACD'] = df['MACD']
        features['MACD_Histogram'] = df['MACD_Histogram']
        features['SMA_20_ratio'] = df['Close'] / df['SMA_20']
        features['SMA_50_ratio'] = df['Close'] / df['SMA_50']
        features['BB_position'] = (df['Close'] - df['BB_Lower']) / (df['BB_Upper'] - df['BB_Lower'])
        features['Volume_ratio'] = df['Volume'] / df['Volume_SMA']
        features['Momentum'] = df['Momentum']
        target = (df['Close'].shift(-1) > df['Close']).astype(int)
        return features, target

    def train_model(self):
        X, y = self.prepare_ml_features()
        X = X.iloc[:-1]
        y = y.iloc[:-1]
        split_idx = int(len(X) * 0.8)
        X_train, X_test = X.iloc[:split_idx], X.iloc[split_idx:]
        y_train, y_test = y.iloc[:split_idx], y.iloc[split_idx:]
        X_train_scaled = self.scaler.fit_transform(X_train)
        X_test_scaled = self.scaler.transform(X_test)
        self.model.fit(X_train_scaled, y_train)
        test_score = self.model.score(X_test_scaled, y_test)
        return test_score

    def predict_trend(self):
        X, _ = self.prepare_ml_features()
        latest_features = X.iloc[-1:].values
        latest_scaled = self.scaler.transform(latest_features)
        prediction = self.model.predict(latest_scaled)[0]
        probability = self.model.predict_proba(latest_scaled)[0]
        trend = 'UP' if prediction == 1 else 'DOWN'
        confidence = float(probability[prediction] * 100)
        return trend, confidence

    def analyze(self):
        self.fetch_data()
        self.calculate_technical_indicators()
        tech_signals = self.generate_technical_signals()
        test_acc = self.train_model()
        trend, confidence = self.predict_trend()
        latest = self.data.iloc[-1]
        buy_count = sum(1 for s in tech_signals.values() if s == 'BUY')
        sell_count = sum(1 for s in tech_signals.values() if s == 'SELL')
        if trend == 'UP' and buy_count >= sell_count:
            overall = 'STRONG BUY' if buy_count >= 2 else 'BUY'
        elif trend == 'DOWN' and sell_count >= buy_count:
            overall = 'STRONG SELL' if sell_count >= 2 else 'SELL'
        else:
            overall = 'BUY' if trend == 'UP' else 'SELL'
        is_indian = self.ticker.endswith('.NS') or self.ticker.endswith('.BO')
        currency = 'INR' if is_indian else 'USD'
        usd_to_inr = 83.5
        price_inr = None if is_indian else float(latest['Close']) * usd_to_inr
        return {
            'ticker': self.ticker,
            'current_price': float(latest['Close']),
            'currency': currency,
            'price_inr': price_inr,
            'usd_to_inr_rate': None if is_indian else usd_to_inr,
            'price_change': float((latest['Close'] - latest['Open']) / latest['Open'] * 100),
            'volume': int(latest['Volume']),
            'prediction': trend,
            'confidence': confidence,
            'technical_signals': tech_signals,
            'overall_signal': overall,
            'model_accuracy': float(test_acc * 100),
            'rsi': float(latest['RSI']),
            'macd': float(latest['MACD'])
        }

@app.route('/')
def home():
    return render_template('index.html')

@app.route('/analyze', methods=['POST'])
def analyze():
    try:
        data = request.get_json(force=True)
        ticker = str(data.get('ticker', 'AAPL')).upper().strip()
        if not ticker:
            return jsonify({'success': False, 'error': 'Please enter a stock ticker'})
        analyzer = StockAnalyzer(ticker)
        result = analyzer.analyze()
        return jsonify({'success': True, 'data': result})
    except ValueError as e:
        return jsonify({'success': False, 'error': str(e)})
    except Exception as e:
        return jsonify({'success': False, 'error': f'Analysis failed: {str(e)}'})

if __name__ == '__main__':
    app.run(debug=True, port=5000)
'''
with open(out/'app.py', 'w', encoding='utf-8') as f:
    f.write(code)
meta = {'caption': 'Updated app.py for stock trend predictor', 'description': 'Complete Flask backend with yfinance, technical indicators, machine learning prediction, and INR conversion for US stocks.'}
with open(out/'app.py.meta.json', 'w', encoding='utf-8') as f:
    json.dump(meta, f)
print('created', out/'app.py')