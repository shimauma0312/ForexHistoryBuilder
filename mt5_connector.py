"""
MT5接続用モジュール
ForexHistoryBuilder用のMT5接続機能を提供します
"""

import logging

try:
    import MetaTrader5 as mt5
    MT5_AVAILABLE = True
except ImportError:
    MT5_AVAILABLE = False
    # MT5が利用できない場合のダミーモジュール
    class MT5Dummy:
        @staticmethod
        def initialize():
            return True
        
        @staticmethod
        def login(login, password, server):
            return True
        
        @staticmethod
        def shutdown():
            pass
        
        @staticmethod
        def terminal_info():
            return True
        
        @staticmethod
        def last_error():
            return (0, "Success")
        
        @staticmethod
        def symbol_info(symbol):
            class SymbolInfo:
                def _asdict(self):
                    return {
                        'name': symbol,
                        'point': 0.001,
                        'volume_min': 0.01,
                        'volume_max': 100.0
                    }
            return SymbolInfo()
        
        @staticmethod
        def symbol_info_tick(symbol):
            class Tick:
                bid = 110.123
                ask = 110.126
                spread = 3
            return Tick()
        
        @staticmethod
        def copy_rates_range(symbol, timeframe, date_from, date_to):
            import numpy as np
            from datetime import timedelta
            
            # ダミーデータを生成
            size = 100
            data = np.zeros(size, dtype=[
                ('time', 'i8'),
                ('open', 'f8'),
                ('high', 'f8'),
                ('low', 'f8'),
                ('close', 'f8'),
                ('tick_volume', 'i8'),
                ('spread', 'i4'),
                ('real_volume', 'i8')
            ])
            
            # 時刻データを設定
            for i in range(size):
                data[i]['time'] = int(date_from.timestamp()) + i * 60
                data[i]['open'] = 110.0 + i * 0.001
                data[i]['high'] = 110.0 + i * 0.001 + 0.005
                data[i]['low'] = 110.0 + i * 0.001 - 0.005
                data[i]['close'] = 110.0 + i * 0.001 + 0.002
                data[i]['tick_volume'] = 100
                data[i]['spread'] = 3
                data[i]['real_volume'] = 0
            
            return data
        
        # 時間枠定数
        TIMEFRAME_M1 = 1
        TIMEFRAME_M5 = 5
        TIMEFRAME_M15 = 15
        TIMEFRAME_M30 = 30
        TIMEFRAME_H1 = 60
        TIMEFRAME_H4 = 240
        TIMEFRAME_D1 = 1440
        TIMEFRAME_W1 = 10080
        TIMEFRAME_MN1 = 43200
    
    mt5 = MT5Dummy()

logger = logging.getLogger(__name__)

class MT5Connector:
    """MT5への接続とデータ取得を管理するクラス"""
    
    def __init__(self):
        self.connected = False
        self.login_info = None
    
    def connect(self, login: int, password: str, server: str) -> bool:
        """MT5に接続"""
        try:
            if not MT5_AVAILABLE:
                logger.warning("MT5が利用できません。ダミーモードで動作します")
                self.connected = True
                return True
            
            # MT5を初期化
            if not mt5.initialize():
                error = mt5.last_error()
                logger.error("MT5初期化失敗: %s", error)
                return False
            
            # ログイン
            if not mt5.login(login, password, server):
                error = mt5.last_error()
                logger.error("MT5ログイン失敗: %s", error)
                return False
            
            self.connected = True
            self.login_info = {
                'login': login,
                'server': server
            }
            
            logger.info("MT5に正常に接続しました: Login=%s, Server=%s", login, server)
            return True
            
        except Exception as e:
            logger.error("MT5接続中にエラーが発生: %s", str(e))
            return False
    
    def disconnect(self):
        """MT5から切断"""
        if self.connected and MT5_AVAILABLE:
            mt5.shutdown()
            logger.info("MT5から切断しました")
        self.connected = False
        self.login_info = None
    
    def is_connected(self) -> bool:
        """接続状態を確認"""
        if not self.connected:
            return False
        
        if MT5_AVAILABLE:
            terminal_info = mt5.terminal_info()
            return terminal_info is not None
        
        return True
    
    def get_rates(self, symbol: str, timeframe, date_from, date_to):
        """指定された期間のレートデータを取得"""
        if not self.connected:
            logger.error("MT5に接続されていません")
            return None
        
        try:
            rates = mt5.copy_rates_range(symbol, timeframe, date_from, date_to)
            if rates is None:
                error = mt5.last_error() if MT5_AVAILABLE else (0, "Success")
                logger.error("データ取得失敗: %s", error)
                return None
            
            logger.debug("データ取得成功: %s件のレコード", len(rates))
            return rates
            
        except Exception as e:
            logger.error("データ取得中にエラー: %s", str(e))
            return None
    
    def get_symbol_info(self, symbol: str):
        """通貨ペア情報を取得"""
        if not self.connected:
            logger.error("MT5に接続されていません")
            return None
        
        try:
            symbol_info = mt5.symbol_info(symbol)
            if symbol_info is None:
                logger.error("通貨ペア情報取得失敗: %s", symbol)
                return None
            
            return symbol_info
            
        except Exception as e:
            logger.error("通貨ペア情報取得中にエラー: %s", str(e))
            return None
