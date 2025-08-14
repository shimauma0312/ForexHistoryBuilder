# ForexHistoryBuilder

MT5からデータ取得してCSV生成

## インストール

```bash
pip install -r requirements.txt
```

## 設定

`.env.example`を`.env`にコピーして編集:

```env
# MT5接続
MT5_LOGIN=ログイン番号
MT5_PASSWORD=パスワード
MT5_SERVER=サーバー名

# データ設定
SYMBOLS=USDJPY,EURJPY,GBPJPY
TIMEFRAMES=M1,M5,M15,H1,D1
OUTPUT_MODE=backtest  # または ml

# バックテスト用
WEEKS=4

# 機械学習用  
ML_YEARS=1
```

## 使用方法

```bash
python main.py
```

## 出力

### バックテストモード
```
output/M1/USDJPY_M1_202408070000_202408140000.csv
```
週単位分割、軽量

### 機械学習モード
```
output/USDJPY_M1_ML_20230814_20240814.csv.gz
```
大容量rawデータ、圧縮あり

## データ形式

```csv
time,open,high,low,close,tick_volume,spread,real_volume
2024-08-07 00:00:00,110.123,110.156,110.098,110.145,150,3,0
```
OHLC+volume+spread

## 対応時間枠

M1, M5, M15, M30, H1, H4, D1, W1, MN1
