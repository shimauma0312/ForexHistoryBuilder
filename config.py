"""
設定管理モジュール
ForexHistoryBuilder用の設定を管理します
"""

import os
import logging
from pathlib import Path
from typing import List

# .envファイルの絶対パスを取得
env_path = Path(__file__).parent / '.env'

# 環境変数を読み込み
try:
    from dotenv import load_dotenv
    load_dotenv(dotenv_path=env_path)
    print(f"環境変数を読み込みました: {env_path}")
except ImportError:
    print("python-dotenvがインストールされていないため、環境変数から直接読み込みます")

class Config:
    """設定管理クラス"""
    
    # MT5接続設定
    MT5_LOGIN = int(os.getenv("MT5_LOGIN", "0"))
    MT5_PASSWORD = os.getenv("MT5_PASSWORD", "")
    MT5_SERVER = os.getenv("MT5_SERVER", "")
    
    # データ生成設定
    SYMBOLS = [s.strip() for s in os.getenv("SYMBOLS", "USDJPY").split(",") if s.strip()]
    TIMEFRAMES = [t.strip() for t in os.getenv("TIMEFRAMES", "M1,M15,H1,D1").split(",") if t.strip()]
    
    # 期間設定
    WEEKS = int(os.getenv("WEEKS", "4"))
    ML_YEARS = int(os.getenv("ML_YEARS", "1"))
    
    # 出力モード設定
    OUTPUT_MODE = os.getenv("OUTPUT_MODE", "backtest")  # 'backtest' または 'ml'
    OUTPUT_DIR = os.getenv("OUTPUT_DIR", "output")
    COMPRESSION_ENABLED = os.getenv("COMPRESSION_ENABLED", "true").lower() == "true"
    
    # ログ設定
    LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")
    LOG_FILE = os.getenv("LOG_FILE", "forex_history_builder.log")
    
    @classmethod
    def setup_logging(cls):
        """ログ設定を初期化"""
        log_level = getattr(logging, cls.LOG_LEVEL.upper(), logging.INFO)
        
        # ログフォーマット
        log_format = '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        
        # ログ設定
        logging.basicConfig(
            level=log_level,
            format=log_format,
            handlers=[
                logging.FileHandler(cls.LOG_FILE, encoding='utf-8'),
                logging.StreamHandler()
            ]
        )
        
        logger = logging.getLogger(__name__)
        logger.info("ログシステムを初期化しました")
        logger.info(f"出力モード: {cls.OUTPUT_MODE}")
        logger.info(f"対象通貨ペア: {', '.join(cls.SYMBOLS)}")
        logger.info(f"対象時間枠: {', '.join(cls.TIMEFRAMES)}")
        
        if cls.OUTPUT_MODE == 'backtest':
            logger.info(f"バックテスト用データ生成: {cls.WEEKS}週間分")
        else:
            logger.info(f"機械学習用データ生成: {cls.ML_YEARS}年分")
        
        return logger
    
    @classmethod
    def validate_config(cls) -> bool:
        """設定の妥当性をチェック"""
        errors = []
        
        # MT5接続設定チェック
        if cls.MT5_LOGIN == 0:
            errors.append("MT5_LOGINが設定されていません")
        
        if not cls.MT5_PASSWORD:
            errors.append("MT5_PASSWORDが設定されていません")
        
        if not cls.MT5_SERVER:
            errors.append("MT5_SERVERが設定されていません")
        
        # 通貨ペア設定チェック
        if not cls.SYMBOLS:
            errors.append("SYMBOLSが設定されていません")
        
        # 時間枠設定チェック
        valid_timeframes = ['M1', 'M5', 'M15', 'M30', 'H1', 'H4', 'D1', 'W1', 'MN1']
        for tf in cls.TIMEFRAMES:
            if tf not in valid_timeframes:
                errors.append(f"無効な時間枠: {tf}")
        
        # 出力モードチェック
        if cls.OUTPUT_MODE not in ['backtest', 'ml']:
            errors.append(f"無効な出力モード: {cls.OUTPUT_MODE}")
        
        if errors:
            print("設定エラー:")
            for error in errors:
                print(f"  - {error}")
            return False
        
        return True
