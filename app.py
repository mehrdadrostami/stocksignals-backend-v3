from flask import Flask, jsonify, request
from flask_cors import CORS
import requests
import os

app = Flask(__name__)
CORS(app)  # Enable CORS for all routes

# Your Alpha Vantage API key
API_KEY = 'M5DQ3PBQTVN1SE42'
API_BASE = 'https://www.alphavantage.co/query'

@app.route('/')
def home():
    return jsonify({
        "status": "online",
        "message": "StockSignals Pro API is running",
        "endpoints": [
            "/api/quote/<symbol>",
            "/api/indicators/<symbol>",
            "/api/top-picks"
        ]
    })

@app.route('/api/quote/<symbol>')
def get_quote(symbol):
    """Get stock quote"""
    try:
        url = f"{API_BASE}?function=GLOBAL_QUOTE&symbol={symbol}&apikey={API_KEY}"
        response = requests.get(url)
        data = response.json()
        
        if 'Global Quote' in data:
            quote = data['Global Quote']
            return jsonify({
                "success": True,
                "symbol": quote.get('01. symbol', symbol),
                "price": float(quote.get('05. price', 0)),
                "change": float(quote.get('09. change', 0)),
                "changePercent": quote.get('10. change percent', '0%'),
                "volume": quote.get('06. volume', '0'),
                "high": float(quote.get('03. high', 0)),
                "low": float(quote.get('04. low', 0)),
                "open": float(quote.get('02. open', 0)),
                "previousClose": float(quote.get('08. previous close', 0))
            })
        else:
            return jsonify({
                "success": False,
                "error": "Invalid symbol or API limit reached",
                "note": data.get('Note', '')
            }), 400
            
    except Exception as e:
        return jsonify({
            "success": False,
            "error": str(e)
        }), 500

@app.route('/api/indicators/<symbol>')
def get_indicators(symbol):
    """Get technical indicators (RSI, MACD, SMA)"""
    try:
        indicators = {}
        
        # Get RSI
        rsi_url = f"{API_BASE}?function=RSI&symbol={symbol}&interval=daily&time_period=14&series_type=close&apikey={API_KEY}"
        rsi_response = requests.get(rsi_url)
        rsi_data = rsi_response.json()
        
        if 'Technical Analysis: RSI' in rsi_data:
            dates = list(rsi_data['Technical Analysis: RSI'].keys())
            if dates:
                indicators['rsi'] = float(rsi_data['Technical Analysis: RSI'][dates[0]]['RSI'])
        
        # Get MACD
        macd_url = f"{API_BASE}?function=MACD&symbol={symbol}&interval=daily&series_type=close&apikey={API_KEY}"
        macd_response = requests.get(macd_url)
        macd_data = macd_response.json()
        
        if 'Technical Analysis: MACD' in macd_data:
            dates = list(macd_data['Technical Analysis: MACD'].keys())
            if dates:
                macd_value = float(macd_data['Technical Analysis: MACD'][dates[0]]['MACD'])
                signal_value = float(macd_data['Technical Analysis: MACD'][dates[0]]['MACD_Signal'])
                indicators['macd'] = 'BULLISH' if macd_value > signal_value else 'BEARISH'
                indicators['macdValue'] = macd_value
                indicators['macdSignal'] = signal_value
        
        # Get SMA 50
        sma_url = f"{API_BASE}?function=SMA&symbol={symbol}&interval=daily&time_period=50&series_type=close&apikey={API_KEY}"
        sma_response = requests.get(sma_url)
        sma_data = sma_response.json()
        
        if 'Technical Analysis: SMA' in sma_data:
            dates = list(sma_data['Technical Analysis: SMA'].keys())
            if dates:
                indicators['ma50'] = float(sma_data['Technical Analysis: SMA'][dates[0]]['SMA'])
        
        # Calculate recommendation
        score = 0
        rsi = indicators.get('rsi', 50)
        if 30 < rsi < 70:
            score += 2
        elif rsi < 30:
            score += 1
        
        if indicators.get('macd') == 'BULLISH':
            score += 2
        
        # We'd need current price to compare with MA50
        # For now, simplified recommendation
        if score >= 4:
            recommendation = 'BUY'
        elif score <= 2:
            recommendation = 'SELL'
        else:
            recommendation = 'HOLD'
        
        indicators['recommendation'] = recommendation
        indicators['score'] = score
        
        return jsonify({
            "success": True,
            "symbol": symbol,
            "indicators": indicators
        })
        
    except Exception as e:
        return jsonify({
            "success": False,
            "error": str(e)
        }), 500

@app.route('/api/full-analysis/<symbol>')
def get_full_analysis(symbol):
    """Get complete analysis: quote + indicators"""
    try:
        # Get quote
        quote_url = f"{API_BASE}?function=GLOBAL_QUOTE&symbol={symbol}&apikey={API_KEY}"
        quote_response = requests.get(quote_url)
        quote_data = quote_response.json()
        
        if 'Global Quote' not in quote_data:
            return jsonify({
                "success": False,
                "error": "Invalid symbol or API limit reached"
            }), 400
        
        quote = quote_data['Global Quote']
        result = {
            "symbol": quote.get('01. symbol', symbol),
            "price": float(quote.get('05. price', 0)),
            "change": float(quote.get('09. change', 0)),
            "changePercent": quote.get('10. change percent', '0%'),
            "volume": quote.get('06. volume', '0'),
            "high": float(quote.get('03. high', 0)),
            "low": float(quote.get('04. low', 0))
        }
        
        # Get RSI
        rsi_url = f"{API_BASE}?function=RSI&symbol={symbol}&interval=daily&time_period=14&series_type=close&apikey={API_KEY}"
        rsi_response = requests.get(rsi_url)
        rsi_data = rsi_response.json()
        
        result['rsi'] = 50  # default
        if 'Technical Analysis: RSI' in rsi_data:
            dates = list(rsi_data['Technical Analysis: RSI'].keys())
            if dates:
                result['rsi'] = float(rsi_data['Technical Analysis: RSI'][dates[0]]['RSI'])
        
        # Get MACD
        macd_url = f"{API_BASE}?function=MACD&symbol={symbol}&interval=daily&series_type=close&apikey={API_KEY}"
        macd_response = requests.get(macd_url)
        macd_data = macd_response.json()
        
        result['macd'] = 'NEUTRAL'
        if 'Technical Analysis: MACD' in macd_data:
            dates = list(macd_data['Technical Analysis: MACD'].keys())
            if dates:
                macd_value = float(macd_data['Technical Analysis: MACD'][dates[0]]['MACD'])
                signal_value = float(macd_data['Technical Analysis: MACD'][dates[0]]['MACD_Signal'])
                result['macd'] = 'BULLISH' if macd_value > signal_value else 'BEARISH'
        
        # Get SMA 50
        sma_url = f"{API_BASE}?function=SMA&symbol={symbol}&interval=daily&time_period=50&series_type=close&apikey={API_KEY}"
        sma_response = requests.get(sma_url)
        sma_data = sma_response.json()
        
        result['ma50'] = 0
        if 'Technical Analysis: SMA' in sma_data:
            dates = list(sma_data['Technical Analysis: SMA'].keys())
            if dates:
                result['ma50'] = float(sma_data['Technical Analysis: SMA'][dates[0]]['SMA'])
        
        # Calculate recommendation
        score = 0
        if 30 < result['rsi'] < 70:
            score += 2
        elif result['rsi'] < 30:
            score += 1
        
        if result['macd'] == 'BULLISH':
            score += 2
        
        if result['price'] > result['ma50']:
            score += 2
        
        if result['change'] > 0:
            score += 1
        
        if score >= 6:
            result['recommendation'] = 'BUY'
        elif score <= 3:
            result['recommendation'] = 'SELL'
        else:
            result['recommendation'] = 'HOLD'
        
        result['score'] = score
        
        return jsonify({
            "success": True,
            "data": result
        })
        
    except Exception as e:
        return jsonify({
            "success": False,
            "error": str(e)
        }), 500

@app.route('/api/top-picks')
def get_top_picks():
    """Get top 3 stock picks from popular stocks"""
    popular_stocks = ['AAPL', 'MSFT', 'GOOGL']
    results = []
    
    for symbol in popular_stocks:
        try:
            # Get quote
            quote_url = f"{API_BASE}?function=GLOBAL_QUOTE&symbol={symbol}&apikey={API_KEY}"
            response = requests.get(quote_url)
            data = response.json()
            
            if 'Global Quote' in data:
                quote = data['Global Quote']
                results.append({
                    "symbol": quote.get('01. symbol', symbol),
                    "price": float(quote.get('05. price', 0)),
                    "change": float(quote.get('09. change', 0)),
                    "changePercent": quote.get('10. change percent', '0%')
                })
        except:
            continue
    
    return jsonify({
        "success": True,
        "picks": results
    })

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port, debug=False)
