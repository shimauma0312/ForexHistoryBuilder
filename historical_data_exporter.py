"""
ヒストリカルデータエクスポートモジュール
MT5から過去のチャートデータを取得してCSV形式で出力します
"""

import logging
import csv
import gzip
from datetime import datetime, timedelta
from pathlib import Path
from typing import List, Dict, Optional

from mt5_connector import MT5Connector, mt5

logger = logging.getLogger(__name__)

# 時間枠の定義マップ
TIMEFRAME_MAP = {
    'M1': mt5.TIMEFRAME_M1,
    'M5': mt5.TIMEFRAME_M5,
    'M15': mt5.TIMEFRAME_M15,
    'M30': mt5.TIMEFRAME_M30,
    'H1': mt5.TIMEFRAME_H1,
    'H4': mt5.TIMEFRAME_H4,
    'D1': mt5.TIMEFRAME_D1,
    'W1': mt5.TIMEFRAME_W1,
    'MN1': mt5.TIMEFRAME_MN1,
}

class HistoricalDataExporter:
    """ヒストリカルデータエクスポート機能を提供するクラス"""
    
    def __init__(self, output_dir: str, compression_enabled: bool = False):
        """
        初期化
        
        Args:
            output_dir: 出力ディレクトリ
            compression_enabled: 圧縮を有効にするかどうか
        """
        self.output_dir = Path(output_dir)
        self.compression_enabled = compression_enabled
        self.connector = MT5Connector()
        
        # 出力ディレクトリを作成
        if not self.output_dir.exists():
            self.output_dir.mkdir(parents=True, exist_ok=True)
            logger.info("出力ディレクトリを作成: %s", self.output_dir)
    
    def connect_mt5(self, login: int, password: str, server: str) -> bool:
        """MT5に接続"""
        return self.connector.connect(login, password, server)
    
    def disconnect_mt5(self):
        """MT5から切断"""
        self.connector.disconnect()
    
    def export_backtest_data(self, symbols: List[str], timeframes: List[str], weeks: int) -> Dict[str, Dict[str, List[str]]]:
        """
        バックテスト用データをエクスポート
        
        Args:
            symbols: 通貨ペアリスト
            timeframes: 時間枠リスト
            weeks: 取得する週数
            
        Returns:
            Dict[str, Dict[str, List[str]]]: 通貨ペア → 時間枠 → ファイルパスのリスト
        """
        if not self.connector.is_connected():
            logger.error("MT5に接続されていません")
            return {}
        
        end_date = datetime.now()
        start_date = end_date - timedelta(weeks=weeks)
        
        logger.info("バックテスト用データエクスポート開始")
        logger.info("対象通貨ペア: %s", ', '.join(symbols))
        logger.info("対象時間枠: %s", ', '.join(timeframes))
        logger.info("期間: %s から %s (%d週間)", 
                   start_date.strftime('%Y-%m-%d'), 
                   end_date.strftime('%Y-%m-%d'), 
                   weeks)
        
        results = {}
        
        for symbol in symbols:
            logger.info("=== %s のデータエクスポート開始 ===", symbol)
            symbol_results = {}
            
            for timeframe in timeframes:
                logger.info("--- %s %s のエクスポート ---", symbol, timeframe)
                
                files = self._export_weekly_data(symbol, timeframe, start_date, end_date)
                symbol_results[timeframe] = files
                
                if files:
                    logger.info("%s %s: %d個のファイルを生成", symbol, timeframe, len(files))
                else:
                    logger.warning("%s %s: ファイル生成に失敗", symbol, timeframe)
            
            results[symbol] = symbol_results
        
        # サマリー出力
        total_files = sum(
            len(files) 
            for symbol_data in results.values() 
            for files in symbol_data.values()
        )
        logger.info("バックテスト用データエクスポート完了: 合計 %d個のファイルを生成", total_files)
        
        return results
    
    def export_ml_data(self, symbols: List[str], timeframes: List[str], years: int) -> Dict[str, Dict[str, str]]:
        """
        機械学習用データをエクスポート（大量のrawデータ）
        
        Args:
            symbols: 通貨ペアリスト
            timeframes: 時間枠リスト
            years: 取得する年数
            
        Returns:
            Dict[str, Dict[str, str]]: 通貨ペア → 時間枠 → ファイルパス
        """
        if not self.connector.is_connected():
            logger.error("MT5に接続されていません")
            return {}
        
        end_date = datetime.now()
        start_date = end_date - timedelta(days=365 * years)
        
        logger.info("機械学習用データエクスポート開始")
        logger.info("対象通貨ペア: %s", ', '.join(symbols))
        logger.info("対象時間枠: %s", ', '.join(timeframes))
        logger.info("期間: %s から %s (%d年)", 
                   start_date.strftime('%Y-%m-%d'), 
                   end_date.strftime('%Y-%m-%d'), 
                   years)
        
        results = {}
        
        for symbol in symbols:
            logger.info("=== %s のデータエクスポート開始 ===", symbol)
            symbol_results = {}
            
            for timeframe in timeframes:
                logger.info("--- %s %s のエクスポート ---", symbol, timeframe)
                
                file_path = self._export_large_dataset(
                    symbol, timeframe, start_date, end_date
                )
                symbol_results[timeframe] = file_path
                
                if file_path:
                    logger.info("%s %s: ファイルを生成 - %s", symbol, timeframe, file_path)
                else:
                    logger.warning("%s %s: ファイル生成に失敗", symbol, timeframe)
            
            results[symbol] = symbol_results
        
        # サマリー出力
        total_files = sum(1 for symbol_data in results.values() for path in symbol_data.values() if path)
        logger.info("機械学習用データエクスポート完了: 合計 %d個のファイルを生成", total_files)
        
        return results
    
    def _export_weekly_data(self, symbol: str, timeframe: str, start_date: datetime, end_date: datetime) -> List[str]:
        """週ごとに分割してデータをエクスポート"""
        if timeframe not in TIMEFRAME_MAP:
            logger.error("サポートされていない時間枠: %s", timeframe)
            return []
        
        # 時間枠別のサブディレクトリを作成
        timeframe_dir = self.output_dir / timeframe
        if not timeframe_dir.exists():
            timeframe_dir.mkdir(parents=True, exist_ok=True)
        
        current_week_start = start_date
        generated_files = []
        
        while current_week_start < end_date:
            # 週の終わりを計算
            current_week_end = min(current_week_start + timedelta(days=7), end_date)
            
            # ファイル名を生成
            extension = '.csv.gz' if self.compression_enabled else '.csv'
            filename = f"{symbol}_{timeframe}_{current_week_start.strftime('%Y%m%d%H%M')}_{current_week_end.strftime('%Y%m%d%H%M')}{extension}"
            file_path = timeframe_dir / filename
            
            # データを取得して保存
            success = self._fetch_and_save_basic_data(
                symbol, timeframe, current_week_start, current_week_end, file_path
            )
            
            if success:
                generated_files.append(str(file_path))
                logger.debug("CSVファイルを作成: %s", file_path)
            
            # 次の週の開始日を設定
            current_week_start = current_week_end
        
        return generated_files
    
    def _export_large_dataset(self, symbol: str, timeframe: str, start_date: datetime, 
                             end_date: datetime) -> Optional[str]:
        """大きなデータセット（機械学習用）をエクスポート - rawデータのみ"""
        if timeframe not in TIMEFRAME_MAP:
            logger.error("サポートされていない時間枠: %s", timeframe)
            return None
        
        # ファイル名を生成
        extension = '.csv.gz' if self.compression_enabled else '.csv'
        filename = f"{symbol}_{timeframe}_ML_{start_date.strftime('%Y%m%d')}_{end_date.strftime('%Y%m%d')}{extension}"
        file_path = self.output_dir / filename
        
        # データを取得
        rates = self.connector.get_rates(
            symbol, TIMEFRAME_MAP[timeframe], start_date, end_date
        )
        
        if rates is None or len(rates) == 0:
            logger.error("データ取得に失敗: %s %s", symbol, timeframe)
            return None
        
        try:
            # CSVヘッダー（rawデータのみ）
            headers = ['time', 'open', 'high', 'low', 'close', 'tick_volume', 'spread', 'real_volume']
            
            # ファイルに保存
            if self.compression_enabled:
                with gzip.open(file_path, 'wt', newline='', encoding='utf-8') as csvfile:
                    writer = csv.writer(csvfile)
                    writer.writerow(headers)
                    
                    for rate in rates:
                        # UNIXタイムスタンプを日時文字列に変換
                        time_str = datetime.fromtimestamp(rate['time']).strftime('%Y-%m-%d %H:%M:%S')
                        row = [
                            time_str,
                            rate['open'],
                            rate['high'],
                            rate['low'],
                            rate['close'],
                            rate['tick_volume'],
                            rate['spread'],
                            rate['real_volume']
                        ]
                        writer.writerow(row)
            else:
                with open(file_path, 'w', newline='', encoding='utf-8') as csvfile:
                    writer = csv.writer(csvfile)
                    writer.writerow(headers)
                    
                    for rate in rates:
                        # UNIXタイムスタンプを日時文字列に変換
                        time_str = datetime.fromtimestamp(rate['time']).strftime('%Y-%m-%d %H:%M:%S')
                        row = [
                            time_str,
                            rate['open'],
                            rate['high'],
                            rate['low'],
                            rate['close'],
                            rate['tick_volume'],
                            rate['spread'],
                            rate['real_volume']
                        ]
                        writer.writerow(row)
            
            logger.info("機械学習用データファイルを作成: %s (%d件)", file_path, len(rates))
            return str(file_path)
            
        except Exception as e:
            logger.error("機械学習用データファイル作成中にエラー: %s", str(e))
            return None
    
    def _fetch_and_save_basic_data(self, symbol: str, timeframe: str, start_date: datetime,
                                  end_date: datetime, file_path: Path) -> bool:
        """基本的なデータを取得してCSVに保存"""
        try:
            # データを取得
            rates = self.connector.get_rates(
                symbol, TIMEFRAME_MAP[timeframe], start_date, end_date
            )
            
            if rates is None or len(rates) == 0:
                logger.warning("データが取得できませんでした: %s %s", symbol, timeframe)
                return False
            
            # CSVヘッダー
            headers = ['time', 'open', 'high', 'low', 'close', 'tick_volume', 'spread', 'real_volume']
            
            # ファイルに保存
            if self.compression_enabled:
                with gzip.open(file_path, 'wt', newline='', encoding='utf-8') as csvfile:
                    writer = csv.writer(csvfile)
                    writer.writerow(headers)
                    
                    for rate in rates:
                        # UNIXタイムスタンプを日時文字列に変換
                        time_str = datetime.fromtimestamp(rate['time']).strftime('%Y-%m-%d %H:%M:%S')
                        row = [
                            time_str,
                            rate['open'],
                            rate['high'],
                            rate['low'],
                            rate['close'],
                            rate['tick_volume'],
                            rate['spread'],
                            rate['real_volume']
                        ]
                        writer.writerow(row)
            else:
                with open(file_path, 'w', newline='', encoding='utf-8') as csvfile:
                    writer = csv.writer(csvfile)
                    writer.writerow(headers)
                    
                    for rate in rates:
                        # UNIXタイムスタンプを日時文字列に変換
                        time_str = datetime.fromtimestamp(rate['time']).strftime('%Y-%m-%d %H:%M:%S')
                        row = [
                            time_str,
                            rate['open'],
                            rate['high'],
                            rate['low'],
                            rate['close'],
                            rate['tick_volume'],
                            rate['spread'],
                            rate['real_volume']
                        ]
                        writer.writerow(row)
            
            logger.debug("データファイルを作成: %s (%d件)", file_path, len(rates))
            return True
            
        except Exception as e:
            logger.error("データファイル作成中にエラー: %s", str(e))
            return False
