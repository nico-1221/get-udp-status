#!/usr/bin/env python3
# visualize_udp_drops.py
# 目的: UDP監視ログ（CSV）を可視化
# 実行方法: python3 visualize_udp_drops.py ss_log.csv

import sys
import pandas as pd
import matplotlib.pyplot as plt
from datetime import datetime

def visualize_udp_drops(csv_file):
    """
    CSVファイルを読み込んでUDPドロップを可視化
    """
    # CSVファイル読み込み
    df = pd.read_csv(csv_file)
    
    # タイムスタンプを datetime 型に変換
    df['timestamp'] = pd.to_datetime(df['timestamp'])
    
    # ポートごとにグループ化
    ports = df['local_port'].unique()
    
    # グラフのサイズ設定
    plt.figure(figsize=(14, 8))
    
    # 各ポートのdrops推移をプロット
    for port in ports:
        port_data = df[df['local_port'] == port]
        
        # skmem_rbの値を取得（最新の値を使用）
        skmem_rb = port_data['skmem_rb'].iloc[-1]
        skmem_rb_kb = skmem_rb / 1024  # KB単位に変換
        
        # 凡例にポート番号とバッファサイズを表示
        label = f"Port {port} (rb: {skmem_rb_kb:.0f}KB)"
        
        plt.plot(port_data['timestamp'], port_data['drops'], 
                marker='o', linestyle='-', label=label, linewidth=2, markersize=4)
    
    # グラフの設定
    plt.xlabel('Timestamp', fontsize=12)
    plt.ylabel('Drops (packets)', fontsize=12)
    plt.title('UDP Packet Drops Over Time', fontsize=14, fontweight='bold')
    plt.legend(loc='upper left', bbox_to_anchor=(1.02, 1), fontsize=10)
    plt.grid(True, alpha=0.3)
    plt.xticks(rotation=45)
    plt.tight_layout()
    
    # グラフを保存
    output_file = csv_file.replace('.csv', '.png')
    plt.savefig(output_file, dpi=300, bbox_inches='tight')
    print(f"Graph saved to: {output_file}")
    
    # グラフを表示
    plt.show()

def main():
    if len(sys.argv) < 2:
        print("Usage: python3 visualize_udp_drops.py <csv_file>")
        print("Example: python3 visualize_udp_drops.py ss_log.csv")
        sys.exit(1)
    
    csv_file = sys.argv[1]
    visualize_udp_drops(csv_file)

if __name__ == "__main__":
    main()
