"""
ForexHistoryBuilder クイック検証スクリプト
基本的な動作確認を行います
"""

import sys
import os
from pathlib import Path

def check_imports():
    """必要なモジュールのインポートテスト"""
    print("=== インポートテスト ===")
    
    try:
        import config
        print("✓ config.py インポート成功")
    except ImportError as e:
        print(f"✗ config.py インポート失敗: {e}")
        return False
    
    try:
        import mt5_connector
        print("✓ mt5_connector.py インポート成功")
    except ImportError as e:
        print(f"✗ mt5_connector.py インポート失敗: {e}")
        return False
    
    try:
        import historical_data_exporter
        print("✓ historical_data_exporter.py インポート成功")
    except ImportError as e:
        print(f"✗ historical_data_exporter.py インポート失敗: {e}")
        return False
    
    # 外部依存関係のチェック
    try:
        import pandas
        print("✓ pandas インポート成功")
    except ImportError:
        print("⚠ pandas がインストールされていません")
        print("  pip install pandas でインストールしてください")
    
    try:
        import numpy
        print("✓ numpy インポート成功")
    except ImportError:
        print("⚠ numpy がインストールされていません")
        print("  pip install numpy でインストールしてください")
    
    try:
        import dotenv
        print("✓ python-dotenv インポート成功")
    except ImportError:
        print("⚠ python-dotenv がインストールされていません")
        print("  pip install python-dotenv でインストールしてください")
    
    try:
        import MetaTrader5
        print("✓ MetaTrader5 インポート成功")
    except ImportError:
        print("⚠ MetaTrader5 がインストールされていません")
        print("  pip install MetaTrader5 でインストールしてください")
    
    return True

def check_config():
    """設定ファイルのテスト"""
    print("\n=== 設定ファイルテスト ===")
    
    # .envファイルの存在確認
    env_file = Path(".env")
    if not env_file.exists():
        print("✗ .envファイルが見つかりません")
        print("  サンプル.envファイルを作成してください")
        return False
    else:
        print("✓ .envファイルが見つかりました")
    
    try:
        from config import Config
        
        # 基本設定の確認
        print(f"  MT5_LOGIN: {Config.MT5_LOGIN}")
        print(f"  MT5_SERVER: {Config.MT5_SERVER}")
        print(f"  SYMBOLS: {Config.SYMBOLS}")
        print(f"  TIMEFRAMES: {Config.TIMEFRAMES}")
        print(f"  OUTPUT_MODE: {Config.OUTPUT_MODE}")
        
        if Config.OUTPUT_MODE == 'backtest':
            print(f"  WEEKS: {Config.WEEKS}")
        elif Config.OUTPUT_MODE == 'ml':
            print(f"  ML_YEARS: {Config.ML_YEARS}")
            print(f"  ML_ENHANCED_FEATURES: {Config.ML_ENHANCED_FEATURES}")
        
        # 設定の妥当性チェック
        if Config.validate_config():
            print("✓ 設定は有効です")
            return True
        else:
            print("✗ 設定に問題があります")
            return False
            
    except Exception as e:
        print(f"✗ 設定読み込み中にエラー: {e}")
        return False

def check_output_directory():
    """出力ディレクトリのテスト"""
    print("\n=== 出力ディレクトリテスト ===")
    
    try:
        from config import Config
        
        output_dir = Path(Config.OUTPUT_DIR)
        
        # ディレクトリ作成テスト
        if not output_dir.exists():
            output_dir.mkdir(parents=True, exist_ok=True)
            print(f"✓ 出力ディレクトリを作成: {output_dir}")
        else:
            print(f"✓ 出力ディレクトリが存在: {output_dir}")
        
        # 書き込み権限テスト
        test_file = output_dir / "test.txt"
        try:
            with open(test_file, 'w') as f:
                f.write("test")
            test_file.unlink()  # ファイルを削除
            print("✓ 出力ディレクトリへの書き込み権限OK")
            return True
        except Exception as e:
            print(f"✗ 出力ディレクトリへの書き込み権限エラー: {e}")
            return False
            
    except Exception as e:
        print(f"✗ 出力ディレクトリテスト中にエラー: {e}")
        return False

def check_mt5_dummy():
    """MT5ダミーモードのテスト"""
    print("\n=== MT5ダミーモードテスト ===")
    
    try:
        from mt5_connector import MT5Connector
        
        connector = MT5Connector()
        
        # ダミー接続テスト
        if connector.connect(0, "", ""):
            print("✓ MT5ダミー接続成功")
            
            # ダミーデータ取得テスト
            from datetime import datetime, timedelta
            end_date = datetime.now()
            start_date = end_date - timedelta(days=1)
            
            rates = connector.get_rates("USDJPY", 1, start_date, end_date)
            if rates is not None:
                print(f"✓ ダミーデータ取得成功: {len(rates)}件")
                return True
            else:
                print("✗ ダミーデータ取得失敗")
                return False
        else:
            print("✗ MT5ダミー接続失敗")
            return False
            
    except Exception as e:
        print(f"✗ MT5ダミーモードテスト中にエラー: {e}")
        return False

def main():
    """メイン処理"""
    print("ForexHistoryBuilder クイック検証")
    print("=" * 50)
    
    tests = [
        ("インポートテスト", check_imports),
        ("設定ファイルテスト", check_config),
        ("出力ディレクトリテスト", check_output_directory),
        ("MT5ダミーモードテスト", check_mt5_dummy),
    ]
    
    results = []
    
    for test_name, test_func in tests:
        try:
            result = test_func()
            results.append((test_name, result))
        except Exception as e:
            print(f"✗ {test_name}で予期しないエラー: {e}")
            results.append((test_name, False))
    
    # 結果サマリー
    print("\n" + "=" * 50)
    print("=== 検証結果サマリー ===")
    
    passed = 0
    total = len(results)
    
    for test_name, result in results:
        status = "✓ 成功" if result else "✗ 失敗"
        print(f"{test_name}: {status}")
        if result:
            passed += 1
    
    print(f"\n合計: {passed}/{total} のテストが成功")
    
    if passed == total:
        print("✓ 全てのテストが成功しました。main.pyを実行できます。")
        return True
    else:
        print("✗ 一部のテストが失敗しました。問題を修正してください。")
        return False

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
