"""
ForexHistoryBuilder メインエントリーポイント
.envファイルの設定に基づいてヒストリカルデータを生成します
"""

import sys
import logging
from datetime import datetime
from config import Config
from historical_data_exporter import HistoricalDataExporter

def main():
    """メイン処理"""
    print("=== ForexHistoryBuilder ===")
    print("FXヒストリカルデータ生成ツール")
    print("バージョン: 1.0.0")
    print("=" * 50)
    
    # 設定を読み込み
    if not Config.validate_config():
        print("設定に問題があります。.envファイルを確認してください。")
        sys.exit(1)
    
    # ログシステムを初期化
    logger = Config.setup_logging()
    
    try:
        # ヒストリカルデータエクスポーターを初期化
        exporter = HistoricalDataExporter(
            output_dir=Config.OUTPUT_DIR,
            compression_enabled=Config.COMPRESSION_ENABLED
        )
        
        # MT5に接続
        logger.info("MT5に接続中...")
        if not exporter.connect_mt5(Config.MT5_LOGIN, Config.MT5_PASSWORD, Config.MT5_SERVER):
            logger.error("MT5接続に失敗しました")
            sys.exit(1)
        
        logger.info("MT5接続成功")
        
        # 出力モードに応じて処理を分岐
        if Config.OUTPUT_MODE == 'backtest':
            # バックテスト用データ生成
            logger.info("バックテスト用データ生成を開始します")
            results = exporter.export_backtest_data(
                symbols=Config.SYMBOLS,
                timeframes=Config.TIMEFRAMES,
                weeks=Config.WEEKS
            )
            
            # 結果レポート
            print("\n=== バックテスト用データ生成結果 ===")
            total_files = 0
            for symbol, timeframe_data in results.items():
                print(f"\n{symbol}:")
                for timeframe, files in timeframe_data.items():
                    print(f"  {timeframe}: {len(files)}個のファイル")
                    total_files += len(files)
            
            print(f"\n合計: {total_files}個のファイルを生成しました")
            
        elif Config.OUTPUT_MODE == 'ml':
            # 機械学習用データ生成
            logger.info("機械学習用データ生成を開始します")
            results = exporter.export_ml_data(
                symbols=Config.SYMBOLS,
                timeframes=Config.TIMEFRAMES,
                years=Config.ML_YEARS
            )
            
            # 結果レポート
            print("\n=== 機械学習用データ生成結果 ===")
            total_files = 0
            for symbol, timeframe_data in results.items():
                print(f"\n{symbol}:")
                for timeframe, file_path in timeframe_data.items():
                    if file_path:
                        print(f"  {timeframe}: {file_path}")
                        total_files += 1
                    else:
                        print(f"  {timeframe}: 生成失敗")
            
            print(f"\n合計: {total_files}個のファイルを生成しました")
        
        else:
            logger.error("不明な出力モード: %s", Config.OUTPUT_MODE)
            sys.exit(1)
        
        # 完了メッセージ
        logger.info("データ生成が正常に完了しました")
        print("\n=== 処理完了 ===")
        print(f"出力ディレクトリ: {Config.OUTPUT_DIR}")
        print(f"ログファイル: {Config.LOG_FILE}")
        
        if Config.COMPRESSION_ENABLED:
            print("ファイルは圧縮されています (.csv.gz)")
        else:
            print("ファイルは非圧縮です (.csv)")
        
    except KeyboardInterrupt:
        logger.info("ユーザーによって処理が中断されました")
        print("\n処理を中断しました")
        
    except Exception as e:
        logger.error("予期しないエラーが発生しました: %s", str(e), exc_info=True)
        print(f"\nエラーが発生しました: {str(e)}")
        print("詳細はログファイルを確認してください")
        sys.exit(1)
        
    finally:
        # MT5から切断
        try:
            exporter.disconnect_mt5()
            logger.info("MT5から切断しました")
        except:
            pass

def show_help():
    """ヘルプメッセージを表示"""
    print("""
ForexHistoryBuilder - FXヒストリカルデータ生成

使用方法:
    python main.py

設定:
    .env.exampleを.envにコピーして編集

    MT5_LOGIN=ログイン番号
    MT5_PASSWORD=パスワード  
    MT5_SERVER=サーバー名
    SYMBOLS=USDJPY,EURJPY  # 通貨ペア
    TIMEFRAMES=M1,M15,H1,D1  # 時間枠
    OUTPUT_MODE=backtest  # または ml

出力:
    backtest: 週単位分割CSV (軽量)
    ml: 大容量rawデータCSV (特徴量加工なし)

対応時間枠:
    M1, M5, M15, M30, H1, H4, D1, W1, MN1
""")

if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] in ['-h', '--help', 'help']:
        show_help()
    else:
        main()
